# copied from oi-build (master zip of 2026-12-11, no commit hash): code/build/modules/utilities.py
'''
utilities

Everything the modules and the metafile share, so that metafile.py can stay a plain list of module calls.
    databank     column names, SCHEMA, and readers used by every module (scan, year_span, grid,
                 read_frame, save)
    ACS          load_acs, which reads neighborhood characteristics from a folder of files, and
                 load_acs_metadata, the list of variables an ACS release offers (what acs_finder
                 searches)
    preview      preview_outputs, which turns on a card after each module saying what it wrote:
                 the shape, the fields and the first rows
    debug mode   debug_databank, which cuts the databank to a small sample, the demo printed
                 after each module in a debug run, and the .dta copies debug_dta turns on
    sample frame read_sample, which each module calls on the sample_frame= its line names, and
                 in_sample, which it then uses to apply that limit
    hand-off     parquet_to_dta, which writes build outputs as .dta for a Stata analysis; the pipeline
                 in code/analysis/pipeline_report.py calls it between the build and Stata; and
                 acs_population, the ACS populations disclose_map tests a mapped area against
    running      run, which runs one module here (job=None) or as its own PBS job (job="submit"),
                 handing the job its arguments through a file the job id names. oi_tools logs the
                 submission itself, under logs/

Adding a module
    Put it in code/build/modules/ and give it
        run(output, sample_frame, **options)
                                       required. output is the file to write, sample_frame is the
                                       path of the frame of people the module covers (None for
                                       everyone), read with read_sample and applied with in_sample,
                                       and options are the module's own arguments, typed out on its
                                       line in metafile.py. A module that covers no people (places,
                                       or the ACS variable list) takes no sample_frame. Returns its
                                       output (a DataFrame, or a dict).
                                       Every input the build produced is one of these arguments:
                                       nothing is carried between lines, and no module reads
                                       another's output unless its line names the file. The fixed
                                       sources under the build (the databank, the ACS releases, the
                                       censuses, the crosswalk weights) are not arguments: a module
                                       reads them through scan, databank_pull and SOURCES.
        DEMO                           optional. {"prefer": expr, "databank_columns": [...]} for the
                                       debug demo: which output rows make good examples (e.g. linked
                                       children) and which databank columns to print besides pik,
                                       year, yob and age.
    Then add a line for it in metafile.py. Shared names come from here: from utilities import PIK, scan.
'''
import importlib
import json
import os
from contextlib import contextmanager
from datetime import datetime
import shutil
import sys
import tempfile
import warnings
from functools import cache
from pathlib import Path
from types import SimpleNamespace

import polars as pl
from rich.console import Console
from rich.padding import Padding
from rich.table import Table

from db_schema import schema
from filepaths import (ACS_DIR, ACS_METADATA, ATLAS_DIR, COVARIATES_DIR, CROSSWALK_DIR, DATA_DIR,  # noqa: F401
                       DECENNIAL_DIR, PUBLIC_DIR)

console = Console()

# ======== databank: column names and readers shared by every module
# The databank's columns and types, as its files hold them: the schema db_schema.py casts the real
# bank to, read from there so the two cannot drift. A column a file does not have reads as null.
SCHEMA = schema
PIK, PARENT1, PARENT2, AGI = "pik", "claimer_pik_p", "claimer_pik_s", "adjgross"
# W-2 wages, beside AGI: the person's own and, on a joint return, their spouse's. A row can carry
# wages with no AGI, which is what lets income fall back on them.
WAGES, SPOUSE_WAGES = "wages", "wages_spouse"
# what parent_child_linkages writes the claiming adults as, and what a line reading it joins on
PARENT1_PIK, PARENT2_PIK = "parent1_pik", "parent2_pik"
# and their birth years beside them, which say which cohorts' folders hold those parents' own rows
PARENT1_YOB, PARENT2_YOB = "parent1_yob", "parent2_yob"
PIK_WIDTH = 9                  # piks are zero-padded text, e.g. "000010000"
FIRST_PARENTED_COHORT = 1978   # earlier cohorts were never assigned parents
# digits in each address field. mafid, last, is the housing unit in the Census Bureau's Master Address
# File: an identifier, not built from the geography. Its width is the synthetic bank's, not checked
# against the real one
SOURCE_WIDTH = {"state": 2, "county": 3, "tract": 6, "block": 4, "zip5": 5, "mafid": 9}
# the address on the 1040 (irtf) and on information returns (irmf)
SOURCE1, SOURCE2 = ([f"{source}_{field}" for field in SOURCE_WIDTH] for source in ("irtf", "irmf"))
# The traits of a person the bank carries on every one of their rows. Gender is one column; race and
# Hispanic origin are one each per source that asked -- the 2000 and 2010 censuses and the ACS -- and
# the sources need not agree. demographics is what turns each into the one value per person it is
# meant to be. RECORDED is when each source asked: a census year, or the column holding the ACS's.
GENDER = "gender"
RACE_ACS_YR = "race_acs_yr"
RECORDED = {"2000": 2000, "2010": 2010, "acs": RACE_ACS_YR}
RACE = [f"race1_{source}" for source in RECORDED]
HISP = [f"hisp_{source}" for source in RECORDED]
# what scan adds: the birth year from its century and two digits, and age
YOB = (pl.col("dobcc").cast(pl.Int32) * 100 + pl.col("dobyy")).alias("yob")


def dob(yob: int) -> dict[str, int]:
    """A birth year as the bank stores it, century and two digits apart."""
    return {"dobcc": yob // 100, "dobyy": yob % 100}


def bank_frame(records: list[dict]) -> pl.DataFrame:
    """records as databank rows: every SCHEMA column, typed and in order, null where a record has none."""
    blank = dict.fromkeys(SCHEMA)
    return pl.DataFrame([blank | record for record in records], schema=SCHEMA)


def scan(cohorts: list[int] | None = None, root: Path | None = None) -> pl.LazyFrame:
    """The databank, plus yob and age. yr and the wages are widened to Int64, so they join and subtract
    like every other year and dollar the build holds. Only the columns a query uses are read.
    A column a file does not have reads as null. cohorts reads just those
    cohorts' folders: the bank is partitioned by cohort, so naming them is what stops a run opening
    every file, which costs more than the rows it then throws away.

    Where the databank is is not an argument: it is SOURCES.databank, read here at every call so a
    debug run or a fixture test that pointed it elsewhere is followed. root= is for the one caller
    that must read a particular bank rather than the current one -- debug_databank, cutting the real
    databank down to build the extract that then becomes the current one."""
    root = Path(root or SOURCES.databank) / "partitioned"
    folders = [root] if cohorts is None else [root / str(cohort) for cohort in cohorts]
    files = [file for folder in folders for file in sorted(folder.rglob("*.parquet"))]
    if not files:
        which = "" if cohorts is None else f" for cohorts {cohorts}"
        raise FileNotFoundError(f"no parquet files{which} under {root}")
    return (pl.scan_parquet(files, schema=SCHEMA, missing_columns="insert")
            .with_columns(pl.col("yr", WAGES, SPOUSE_WAGES).cast(pl.Int64), YOB)
            .with_columns(age=pl.col("yr") - pl.col("yob")))


def bank_files(root: Path | None = None) -> tuple[Path, tuple]:
    """The databank root, and every file in it with its size and modification time: what bank_span's
    cache is keyed on, so a bank that is rebuilt in place (a fixture, a debug extract) is read again.

    Walked with scandir, which carries each entry's size and time back from the directory read rather
    than stat-ing every file. It runs on every bank_span call, cached or not, so it is what that call
    costs: 46ms on a bank of 3,488 files."""
    root = Path(root or SOURCES.databank).resolve()
    files = []
    for cohort in root.glob("partitioned/*"):  # nothing when there is no partitioned/, so scan reports it
        with os.scandir(cohort) as entries:
            files += [(e.path, e.stat().st_size, e.stat().st_mtime_ns)
                      for e in entries if e.name.endswith(".parquet")]
    return root, tuple(sorted(files))


@cache
def _bank_span(root: Path, files: tuple) -> tuple[int, int]:
    return year_span(scan(root=root)).collect(engine="streaming").row(0)


def bank_span() -> tuple[int, int]:
    """The whole databank's first and last tax year, read once per bank (see bank_files)."""
    return _bank_span(*bank_files())


def bank_cohorts() -> list[int]:
    """Every birth cohort the databank holds a folder for."""
    root = SOURCES.databank / "partitioned"
    return sorted(int(d.name) for d in root.iterdir() if d.is_dir() and d.name.isdigit())


def as_bank(given) -> pl.LazyFrame:
    """A bank= a module was handed rather than pulling its own: rows already pulled, or the path of a
    file holding them. Nothing is re-shaped or checked, so a source from outside the databank stands in
    for a databank_pull as long as it carries the columns that module reads -- pik, year, yob, age and
    whatever its own line asks for. A file is scanned (scan_frame), so only the columns used are read."""
    if isinstance(given, (pl.LazyFrame, pl.DataFrame)):
        return given.lazy()
    return scan_frame(given)


def databank_pull(restrictions: dict, columns: list[str],
                  years: tuple[int, int] | None = None) -> pl.LazyFrame:
    """scan, restricted to restrictions ({column: values it may take}; "yob" also picks which cohorts'
    folders scan opens) and to years ("yr" between its first and last), cut down to the columns a
    query needs. years is not folded into the file list: a debug extract's files carry no year in
    their name, so pruning by filename there would silently drop everything.

    restrictions is for time-invariant traits only (yob now; sex or race if the schema ever carries
    them) -- never a measured, time-varying quantity such as income, which the analysis itself can
    move: restricting the sample on one is a correctness trap, not a filter."""
    bank = scan(restrictions.get("yob"))
    for column, keep in restrictions.items():
        if column != "yob":
            bank = bank.filter(pl.col(column).is_in(list(keep)))
    if years:
        bank = bank.filter(pl.col("yr").is_between(*years))
    return bank.select(PIK, "yr", "yob", "age", *columns)


def year_span(bank: pl.LazyFrame) -> pl.LazyFrame:
    """The first and last tax year in bank as one row (lo, hi), to collect alongside a module's main query."""
    return bank.select(pl.col("yr").min().alias("lo"), pl.col("yr").max().alias("hi"))


def as_of(rows, table, on: str, right_on: str, by, strategy: str = "backward"):
    """Each row joined to the row of table in its own by group whose right_on is the latest at or before
    the row's on (strategy="backward"), or the first at or after it ("forward")."""
    return rows.sort(on).join_asof(table.sort(right_on), left_on=on, right_on=right_on, by=by,
                                   strategy=strategy, check_sortedness=False)


def grid(people: pl.LazyFrame, by: str, first: int, last: int, span: tuple[int, int]) -> pl.LazyFrame:
    """Each person (pik, yob, any other columns) once per year or age from first to last, by is which,
    keeping only years within span and from birth on."""
    requested_range = pl.LazyFrame({by: range(first, last + 1)}, schema={by: pl.Int64})  # the years or ages
    derived_from_yob = ((pl.col("yr") - pl.col("yob")).alias("age") if by == "yr"
                        else (pl.col("yob") + pl.col("age")).alias("yr"))
    return (people.join(requested_range, how="cross").with_columns(derived_from_yob)
            .filter(pl.col("yr").is_between(*span) & (pl.col("age") >= 0)))


def window(years: list[int] | None, ages: list[int] | None) -> tuple[str, int, int]:
    """("yr" or "age", first, last) from a module's years=[FIRST, LAST] / ages=[FIRST, LAST] arguments."""
    if (years is None) == (ages is None):
        raise ValueError("give exactly one of years=[FIRST, LAST] or ages=[FIRST, LAST]")
    return ("yr", *years) if years is not None else ("age", *ages)


def check_choice(name: str, chosen, options):
    """Refuse an argument that is not one of the few values it takes."""
    if chosen not in options:
        raise ValueError(f"{name} must be {' or '.join(map(repr, options))}, not {chosen!r}")


def read_frame(path: Path) -> pl.DataFrame:
    """A parquet or csv file, read whole (scan_frame, collected)."""
    return scan_frame(path).collect()


def scan_frame(path: Path) -> pl.LazyFrame:
    """A parquet or csv file, lazily, so a query reads only the columns and rows it uses. Csv is read as
    text with every pik column (pik, parent1_pik, ...) re-padded, since leading zeros are lost if ids
    went through a spreadsheet or an integer column."""
    path = Path(path)
    if path.suffix.lower() != ".csv":
        return pl.scan_parquet(path)
    return pl.scan_csv(path, infer_schema=False).with_columns(
        pl.col("^(.*_)?pik$").str.strip_chars().str.zfill(PIK_WIDTH))


def as_written(path: Path) -> Path:
    """The file a line naming path finds: path itself, or, when path names a .parquet that is not
    there, the .csv beside it -- a debug run writes its outputs as csv under the name the line gave."""
    path = Path(path)
    if path.suffix.lower() == ".parquet" and not path.is_file() and path.with_suffix(".csv").is_file():
        return path.with_suffix(".csv")
    return path


def read_output(path: Path) -> pl.DataFrame:
    """A file a run() line wrote, read back, finding a debug run's csv under the .parquet name."""
    return read_frame(as_written(path))


def write_frame(frame: pl.DataFrame, out: Path):
    """Write frame to out, making its folder. Parquet unless the name says csv: it keeps the column
    types, so the next module reads them back as written rather than as text."""
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    frame.write_csv(out) if out.suffix.lower() == ".csv" else frame.write_parquet(out)


def save(frame: pl.DataFrame, out: Path, counts: dict):
    """Write a module's output (write_frame) and print one line of counts."""
    write_frame(frame, out)
    print(f"{out}: " + ", ".join(f"{k} {v:,}" if v is not None else f"{k} none" for k, v in counts.items()))


def parquet_to_dta(*paths: Path | str) -> list[Path]:
    """Each build output as a .dta beside it, typed as written (write_dta): the hand-off to a Stata analysis."""
    outs = [Path(p).with_suffix(".dta") for p in paths]
    for path, out in zip(paths, outs):
        write_dta(pl.read_parquet(path), out)
    return outs


FILL_RULES = ("forward", "backward", "interpolate", "none")  # how a year with no release of its own is filled


def fill_releases(table: pl.DataFrame, keys: list[str], release: str, years, how: str) -> pl.DataFrame:
    """Every key on every year in years, filled in from the releases around it.

    table holds one row per key x release, with the release year in the column named by release and the
    values beside it. how is one of FILL_RULES:
        forward      the latest release at or before the year, carried forward
        backward     the first release at or after the year, carried back
        interpolate  a straight line between the releases either side; a year outside them stays empty
        none         only a release of the year itself
    A release is carried whole, values and all, rather than each value being filled on its own: a value
    the source suppressed stays empty instead of taking another release's number, and the release column
    keeps saying where the row's values came from (null where they were interpolated between two).
    Release years stay on the grid even when they fall outside the years asked for, so a year can be
    filled from a release beyond them; those extra years go at the end."""
    check_choice("how", how, FILL_RULES)
    names = [name for name in table.columns if name not in keys and name != release]
    axis = sorted(set(years) | set(table[release].to_list()))
    cells = (table.select(keys).unique()  # every key x year, and the release of that year where there is one
             .join(pl.DataFrame({"year": axis}, schema={"year": pl.Int64}), how="cross")
             .join(table.select(*keys, pl.col(release).alias("year"), pl.col(release).alias("own")),
                   on=[*keys, "year"], how="left")
             .sort([*keys, "year"]))
    own = pl.col("own")
    if how == "interpolate":
        # a year is filled only between two releases, from the line joining them. Its values then come
        # from no single release, so its release column stays empty (own.alias below); a year before
        # the first release or after the last has no line, and stays empty altogether
        after = table.rename({name: f"{name}_after" for name in names})
        span = pl.col("after") - pl.col("before")
        step = pl.when(span == 0).then(0).otherwise((pl.col("year") - pl.col("before")) / span)  # how far along
        filled = (cells.with_columns(before=own.forward_fill().over(keys), after=own.backward_fill().over(keys))
                  .with_columns(own.alias(release))
                  .join(table, left_on=[*keys, "before"], right_on=[*keys, release], how="left")
                  .join(after, left_on=[*keys, "after"], right_on=[*keys, release], how="left")
                  .with_columns(**{name: pl.col(name) + (pl.col(f"{name}_after") - pl.col(name)) * step
                                   for name in names}))
    else:
        carried = {"none": own, "forward": own.forward_fill().over(keys), "backward": own.backward_fill().over(keys)}
        filled = cells.with_columns(carried[how].alias(release)).join(table, on=[*keys, release], how="left")
    return filled.filter(pl.col("year").is_in(list(years))).select(*keys, "year", release, *names)


# ======== neighborhood characteristics: ACS 5-year estimates, read from files
ACS_YEARS = range(2009, 2024)          # the ACS 5-year releases the Census serves
RELEASE_YEARS = range(1990, 2024)      # releases characteristics may carry: the decennial years too
# a geography is the address fields it is made of, never those fields pasted into one id
ACS_LEVELS = {"state": ["state"], "county": ["state", "county"], "tract": ["state", "county", "tract"],
              "block_group": ["state", "county", "tract", "block_group"]}
GEO_WIDTH = {"state": 2, "county": 3, "tract": 6, "block_group": 1}  # digits in each field, in nesting order

# boundary vintages, and the crosswalks between them
BOUNDARY_VINTAGE = 2020   # the census whose boundaries the databank's address codes are on: what
                          # everything else is crosswalked onto. The databank codes addresses on 2020
                          # geography (confirmed 2026-11-20), and generate_data.py codes on 2020 too
VINTAGE = "vintage"       # the column a characteristics file says its own boundary vintage in
# a measure that cannot be added up over a crosswalk (a median, a per-capita figure) is averaged
# instead: these tables, and whatever a line's average= names (see crosswalk)
AVERAGED = ("B19013", "B19301", "B19113", "B25077", "B25064", "B06011")  # median and per-capita tables


# ======== the Opportunity Atlas
ATLAS_VINTAGE = 2010                   # the Atlas is published on 2010 census tracts
# Why ATLAS_LEVELS stops where it does. The Atlas is published at tract, county and commuting zone.
# A commuting zone is not an address field the databank carries, so it is not a level here. Below the
# tract there is nothing to read: the tract is the Atlas's finest geography, so a block group has no
# outcomes of its own, and opportunity_atlas will not hand it its tract's under another name. Above the
# county there is nothing either: no state file is published, and averaging counties into one would be
# producing an Atlas statistic rather than reading one. Either becomes a level the day a file exists
# for it -- ATLAS_LEVELS is what opportunity_atlas checks, and it reads {level}_outcomes.parquet (and
# {level}_covariates.parquet beside it, where there is one).
ATLAS_LEVELS = ("county", "tract")     # the levels it is published at, coarsest first: see above


# ======== the fixed sources
# Where the build's inputs are: the folders set in filepaths.py. These do not move: the databank is read-only and shared, and the
# public tables -- the ACS releases, the decennial censuses, the crosswalk weights, the Atlas and the
# county and CZ covariates -- sit in one place for every project (filepaths.PUBLIC_DIR). So they are not arguments on a metafile line and not parameters of a module's run() --
# naming them on every call would be renaming a constant, and would bury the arguments that do vary.
# They are read here, at every call, which is what lets the two cases that do move them work:
#     a debug run   filepaths(debug=...) builds an extract of the databank and points SOURCES at it
#     a test        use_sources(databank=FIXTURE, crosswalks=FIXTURE) for the length of one run
# Anything a project chooses rather than inherits stays an argument: which characteristics folder
# neighborhood_characteristics reads, which Atlas set opportunity_atlas pulls, which sample frame a
# line covers. Those are decisions; these are addresses.
SOURCES = SimpleNamespace(
    databank=DATA_DIR,          # the databank root, holding partitioned/{cohort}/
    acs=ACS_DIR,                # the ACS characteristics releases
    decennial=DECENNIAL_DIR,    # the decennial censuses behind the years the ACS does not reach
    crosswalks=CROSSWALK_DIR,   # the weights taking other boundary vintages onto the pinned one
    atlas=ATLAS_DIR,            # the Opportunity Atlas outcomes and covariates
    covariates=COVARIATES_DIR,  # the county and CZ covariates
)


def set_sources(**where: Path | str) -> dict[str, Path]:
    """Point one or more fixed sources somewhere else, and return what they were.

    Used by filepaths(debug=...), which redirects the databank to the debug extract once, for the
    session. Everything reads SOURCES at call time, so a module written after this call and one
    written before both follow it."""
    before = {}
    for name, path in where.items():
        if not hasattr(SOURCES, name):
            raise ValueError(f"there is no fixed source {name!r}: they are {list(vars(SOURCES))}")
        before[name] = getattr(SOURCES, name)
        setattr(SOURCES, name, Path(path))
    return before


@contextmanager
def use_sources(**where: Path | str):
    """set_sources for the length of a with block, then back. What a test wraps a module run in, so a
    fixture stands in for the databank or the crosswalk weights without the module taking a path."""
    before = set_sources(**where)
    try:
        yield SOURCES
    finally:
        set_sources(**before)


# ======== geography: boundary vintages, crosswalks, and the outside sources

def acs_vintage(year: int) -> int:
    """The boundaries and codes an ACS release is on: 2009 on 2000 tracts, 2010-2019 on 2010, 2020-2021
    on 2020, and 2022 on: 2020's boundaries, with Connecticut under its planning regions (vintage 2022).
    """
    # the release named for its last year: 2016-2020 is the first on 2020 tracts. In the real releases,
    # 2019 has 73,056 tracts and 2020 has 84,414, the same 84,414 as 2021. From 2022, Connecticut's
    # ~880 tracts carry its nine planning regions' county codes (09110-09190) in place of its eight
    # counties', on the same boundaries; xwalk_{level}_2022_to_2020 takes them back to the 2020 codes
    return 2000 if year <= 2009 else 2010 if year <= 2019 else 2020 if year <= 2021 else 2022


def load_crosswalk(level: str, source: int, target: int, folder: Path | str | None = None) -> pl.DataFrame:
    """The weights taking a level's source-vintage geographies onto the target vintage's.

    One row per pair of geographies that overlap, with the source's fields prefixed from_, the target's
    to_, and weight: the share of the source that went to the target. The Census publishes the same
    thing as its tract relationship files - the 2000-to-2010 one carries the population of each overlap,
    the 2020-to-2010 one only its area."""
    path = Path(folder if folder is not None else SOURCES.crosswalks) / f"xwalk_{level}_{source}_to_{target}.parquet"
    if not path.is_file():
        raise FileNotFoundError(
            f"no crosswalk from {source} to {target} boundaries for {level}: {path}. Characteristics on "
            f"{source} boundaries cannot be matched to {target} codes without one")
    return pl.read_parquet(path)


def weighted_mean(value: pl.Expr, weights: pl.DataFrame) -> pl.Expr:
    """A measure averaged over the source geographies of one target (in a group_by over the target), the
    rows that hold a value only.

    Each source is weighted by its share of the target (the crosswalk's target_share: the share of the
    target's people that came from it). Weighting by weight -- the share of the source -- would count a
    small source lying wholly inside the target as much as a large one the target holds a sliver of.
    Where the target shares of the sources holding a value add up to 0 (the only one with a value held
    no one), and for a crosswalk with no target_share column, it falls back to weight. Empty where no
    source holds a value."""
    held = value.is_not_null()
    weight = pl.col("weight").filter(held).sum()
    by_weight = pl.when(weight > 0).then((value * pl.col("weight")).filter(held).sum() / weight)
    if "target_share" not in weights.columns:
        return by_weight
    shares = pl.col("target_share").filter(held).sum()
    return pl.when(shares > 0).then((value * pl.col("target_share")).filter(held).sum() / shares).otherwise(by_weight)


def crosswalk(long: pl.DataFrame, level: str, source: int, target: int, folder: Path | str | None = None,
              average: tuple[str, ...] = ()) -> pl.DataFrame:
    """Characteristics on the source vintage's geographies, restated on the target vintage's.

    A target geography takes a share of each source geography that overlaps it: counts are added up
    across those shares (weight, the share of the source that went to the target). A measure that
    cannot be added - a median, a mean, a rate - is averaged over the sources instead, each weighted by
    its share of the target (target_share; see weighted_mean). Which codes those are comes from
    AVERAGED and average=; anything else is treated as a count, so a median not named there would be
    summed into nonsense. Columns besides the geography, year, variable and value (se) are dropped."""
    fields = ACS_LEVELS[level]
    weights = load_crosswalk(level, source, target, folder)
    averaged = tuple(average) + AVERAGED
    is_average = pl.col("variable").str.split("_").list.first().is_in(list(averaged))
    value = pl.col("value").cast(pl.Float64)  # summed over overlaps, so not in f32
    return (long.drop_nulls("value")
            .join(weights, left_on=fields, right_on=[f"from_{field}" for field in fields], how="inner")
            .group_by([*[f"to_{field}" for field in fields], "year", "variable"])
            .agg(count=(value * pl.col("weight")).sum(), mean=weighted_mean(value, weights),
                 averaged=is_average.first())
            .select(*[pl.col(f"to_{field}").alias(field) for field in fields], "year", "variable",
                    value=pl.when("averaged").then("mean").otherwise("count")))


def with_vintage(table: pl.DataFrame | pl.LazyFrame, kind: str) -> pl.DataFrame | pl.LazyFrame:
    """The table with a VINTAGE column saying which census's boundaries each row's codes are on: what it
    already says, or what its year implies for kind -- "acs5" (the ACS release schedule) or "decennial"
    (a census's own year). A LazyFrame stays lazy, reading only its years to say so."""
    if VINTAGE in table.collect_schema().names():
        return table
    years = table.lazy().select("year").unique().collect()["year"].to_list()
    schedule = {year: (year if kind == "decennial" else acs_vintage(year))  # acs_vintage is the only rule
                for year in years}
    return table.with_columns(
        pl.col("year").replace_strict(schedule, return_dtype=pl.Int32).alias(VINTAGE))


def to_vintage(table: pl.DataFrame, level: str, vintage: int, kind: str, folder: Path | str | None = None,
               average: tuple[str, ...] = ()) -> pl.DataFrame:
    """Every row on the vintage the build is pinned to: those already on it as they are, the rest
    crosswalked onto it. Raises if a crosswalk that is needed is not there. kind says what a table's
    years imply when it has no VINTAGE column (with_vintage)."""
    labelled = with_vintage(table, kind)
    if labelled.is_empty():  # e.g. load_acs cut to places none of which the file has
        return labelled.with_columns(pl.lit(vintage, pl.Int32).alias(VINTAGE))
    parts = []
    for (found,), rows in labelled.group_by(VINTAGE, maintain_order=True):
        rows = rows.drop(VINTAGE)
        parts.append(rows if found == vintage else
                     crosswalk(rows, level, found, vintage, folder, average).with_columns(
                         *[pl.col(column).cast(rows.schema[column]) for column in rows.columns
                           if column in ("year", "value")]))
    out = pl.concat(parts, how="diagonal")
    # the table keeps its columns whatever was crosswalked: one a crosswalk cannot carry (se) is
    # empty on the rows it restated, and still there when every row was restated
    out = out.with_columns(*[pl.lit(None, dtype).alias(column) for column, dtype in labelled.schema.items()
                             if column not in out.columns and column != VINTAGE])
    return out.select(*[column for column in labelled.columns if column != VINTAGE]).with_columns(
        pl.lit(vintage, pl.Int32).alias(VINTAGE))


def ordered_levels(levels: list[str] | None, allowed, why: str = "") -> list[str]:
    """levels, refused unless they are some of allowed, and put in allowed's order -- coarsest first,
    whatever order a line gave them in. why is added to the refusal."""
    if not levels or not set(levels) <= set(allowed):
        raise ValueError(f"levels must be some of {list(allowed)}, not {levels!r}{why}")
    return [level for level in allowed if level in levels]


def pivot_wide(long: pl.DataFrame, index: list[str], codes) -> pl.DataFrame:
    """long's variables as columns beside index, adding any code the pivot left out as an empty column."""
    table = long.pivot(on="variable", index=index, values="value")
    missing = sorted(set(codes) - set(table.columns))
    return table.with_columns(pl.lit(None, pl.Float64).alias(code) for code in missing)


def filled_by_level(out: pl.DataFrame, levels: list[str], names) -> dict[str, int]:
    """The summary a lookup prints: its rows, and for each level how many hold any {name}_{level}."""
    filled = [pl.any_horizontal(pl.col(f"{name}_{level}").is_not_null() for name in names).sum()
              .alias(f"{level}_filled") for level in levels]
    return out.select(pl.len().alias("rows"), *filled).row(0, named=True)


def reaching(table: pl.LazyFrame, level: str, places: pl.DataFrame, vintage: int) -> pl.LazyFrame:
    """table's rows that land on one of places once on vintage's boundaries: those already on it at one
    of them, and those on another vintage at a geography its crosswalk weights send any share of to one.
    A place keeps every geography that overlaps it, so its crosswalked value is what it is uncut; only
    places nobody asked for come out short, and the caller drops those. table carries VINTAGE
    (with_vintage); places holds the level's fields."""
    fields = ACS_LEVELS[level]
    places = places.select(pl.col(fields).cast(pl.Utf8)).unique()
    keep = []
    for (found,) in table.select(pl.col(VINTAGE).cast(pl.Int32)).unique().collect().iter_rows():
        if found == vintage:
            reached = places
        else:  # the old geographies with a share in a place
            reached = (load_crosswalk(level, found, vintage)
                       .join(places, left_on=[f"to_{field}" for field in fields], right_on=fields, how="semi")
                       .select(pl.col(f"from_{field}").cast(pl.Utf8).alias(field) for field in fields))
        keep.append(reached.with_columns(pl.lit(found, pl.Int32).alias(VINTAGE)))
    if not keep:  # nothing in the table to cut
        return table
    return (table.with_columns(pl.col(fields).cast(pl.Utf8), pl.col(VINTAGE).cast(pl.Int32))
            .join(pl.concat(keep).unique().lazy(), on=[*fields, VINTAGE], how="semi"))


def load_acs(characteristics: str | Path, level: str, codes: list[str], vintage: int = BOUNDARY_VINTAGE,
             average: tuple[str, ...] = (), places: pl.DataFrame | None = None) -> pl.DataFrame:
    """One level's characteristics, long (its fields, year, variable, value), from acs5_{level}.parquet in
    characteristics: every release kept, since one outside a line's years can still fill a year.
    places, the geographies the caller will keep (the level's fields, on vintage's boundaries), cuts the
    file to the rows that reach them (reaching) before anything is held or crosswalked; None reads it all."""
    path = Path(characteristics) / f"acs5_{level}.parquet"
    if not path.is_file():
        raise FileNotFoundError(f"no characteristics for {level}: {path}")
    fields = ACS_LEVELS[level]
    rows = pl.scan_parquet(path).filter(pl.col("variable").is_in(codes))
    # asked of the whole file, not the cut: a code the places happen to have no value for is still there
    if missing := sorted(set(codes) - set(rows.select("variable").unique().collect()["variable"])):
        raise ValueError(f"{level}: no values for {missing} in the characteristics")
    if places is not None:
        rows = reaching(with_vintage(rows, "acs5"), level, places, vintage)
    return (rows.collect()                                                    # before the costly crosswalk
            .pipe(to_vintage, level, vintage, kind="acs5", average=average)  # onto the pinned boundaries
            .select(*fields, "year", "variable", "value")
            .cast({**dict.fromkeys(fields, pl.Utf8), "year": pl.Int64, "value": pl.Float64}))


def acs_population(level: str, vintage: int = BOUNDARY_VINTAGE, characteristics: Path | str | None = None) -> Path:
    """Each geography's total population (ACS B01003_001) by year, on vintage's boundaries, written as
    acs5_<level>_population.csv beside the ACS files: what Stata's disclose_map, which cannot read parquet,
    tests a mapped area's population against (handbook section VI)."""
    folder = Path(characteristics or SOURCES.acs)
    out = folder / f"acs5_{level}_population.csv"
    (load_acs(folder, level, ["B01003_001"], vintage)
     .drop("variable").rename({"value": "population"}).drop_nulls("population")
     .write_csv(out))
    return out


def load_acs_metadata(year: int, cache: Path | str = ACS_METADATA) -> pl.DataFrame:
    """Every variable in one ACS 5-year release (variable, group, row, concept, label), from cache."""
    path = Path(cache) / f"acs5_{year}.parquet"
    if not path.is_file():
        raise FileNotFoundError(f"no {year} ACS variable list at {path}: copy acs5_{year}.parquet there, or "
                                "point metadata= at a folder holding it")
    return pl.read_parquet(path)


# ======== preview: what each module wrote, in plain terms

_preview = {"on": False, "rows": 5}   # set from the metafile's SETTINGS block by preview_outputs
PREVIEW_COLUMNS = 12                  # fields listed before the rest are summed up as "and N more"
PREVIEW_SCAN = 1_000                  # rows looked at for an example value, so a wide output stays cheap
KINDS = {pl.Utf8: "text", pl.Boolean: "true/false", pl.Date: "date"}  # anything else is int or number
# the keys these outputs are usually one row per, narrowest first
PREVIEW_KEYS = ([PIK, "yr"], [PIK, "age"], [PIK], ["state", "county", "tract", "block_group", "year"],
                ["state", "county", "tract", "block_group"], ["year", "variable"], ["code"], ["year"])


def preview_outputs(on: bool = True, rows: int = 5):
    """Turn on (or off) the card printed after each module: its size, its fields and its first rows."""
    _preview.update(on=bool(on), rows=int(rows))


def one_row_per(frame: pl.DataFrame) -> str:
    """The narrowest of the usual keys the rows are unique on, said in words."""
    for key in PREVIEW_KEYS:
        if set(key) <= set(frame.columns) and not frame.select(key).is_duplicated().any():
            return "one row per " + " x ".join(key)
    return "no single column identifies a row"


YEARLY = ("yr", "year", "yob", "vintage")  # columns whose numbers are years, and so carry no thousands mark


def example_value(value, column: str = "") -> str:
    """A value as someone would want to see it: thousands separated, a rate to a few digits, and a year
    left as the four digits it is."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return str(value)
    if any(word in column for word in YEARLY):
        return f"{value:.0f}"
    if isinstance(value, int):
        return f"{value:,}"
    return f"{value:,.0f}" if abs(value) >= 1000 else f"{value:,.4g}"


def field_kind(dtype) -> str:
    """A word for a dtype that means something to someone who does not use polars."""
    if dtype in KINDS:
        return KINDS[dtype]
    return "whole number" if dtype.is_integer() else "number" if dtype.is_float() else str(dtype)


def preview(name: str, result, output: Path | None, rows: int | None = None):
    """One card: the shape, the fields, and the first rows of what a module just wrote. rows overrides
    the setting, which is how a debug run asks for no rows: show() prints its own, longer, right after."""
    if not _preview["on"]:
        return
    rows = _preview["rows"] if rows is None else rows
    if isinstance(result, dict):  # e.g. underlying_data_checks, which returns {check: passed}
        console.print(f"  [bold]{name}[/bold] ran {len(result)} checks over the data it was given, "
                      f"{sum(map(bool, result.values()))} of them passing")
        return
    if not isinstance(result, pl.DataFrame):
        return

    where = f" -> {output}" if output else ""
    console.print("")
    console.print(f"  [bold]{name}[/bold]{where}")
    console.print(f"  [bold cyan]{result.height:,}[/bold cyan] rows x "
                  f"[bold cyan]{result.width}[/bold cyan] columns, {one_row_per(result)}")

    table = Table(show_edge=False, pad_edge=False, header_style="bold", box=None, padding=(0, 2))
    for column, style in (("field", ""), ("holds", "dim"), ("filled in", ""), ("for example", "dim")):
        table.add_column(column, style=style, overflow="fold")
    nulls = result.null_count().row(0)  # one pass, however wide the output
    for column, empty in list(zip(result.columns, nulls))[:PREVIEW_COLUMNS]:
        seen = result[column].head(PREVIEW_SCAN).drop_nulls()
        share = "everywhere" if not empty else f"{(result.height - empty) / max(result.height, 1):.0%}"
        table.add_row(column, field_kind(result.schema[column]), share,
                      example_value(seen[0], column) if seen.len() else "(nothing here)")
    console.print(Padding(table, (0, 0, 0, 2)))
    if result.width > PREVIEW_COLUMNS:
        console.print(f"  [dim]... and {result.width - PREVIEW_COLUMNS} more fields[/dim]")
    if rows and result.height:
        console.print(f"  [dim]the first {min(rows, result.height)} rows:[/dim]")
        with pl.Config(tbl_rows=rows, tbl_cols=10 if result.width <= PREVIEW_COLUMNS else 6,
                       float_precision=3, tbl_hide_dataframe_shape=True):
            print(result.head(rows))


# ======== debug mode

HEAD_ROWS, DEMO_CHILDREN, FALLBACK_ROWS = 20, 5, 1_000
_debug = {"dta": True}    # set from the metafile's SETTINGS block by debug_dta


def debug_dta(on: bool = True):
    """Turn on (or off) a .dta copy of each debug output beside its csv, to open in Stata."""
    _debug.update(dta=bool(on))


def write_dta(frame: pl.DataFrame, out: Path):
    """frame as a Stata .dta, typed as the module made it, through pandas."""
    try:
        import pandas as pd
    except ImportError:
        raise SystemExit("the .dta files Stata reads are written through pandas, which is not installed: "
                         "pip install -r requirements.txt") from None
    # Stata has no true/false and no missing text: give it 0/1 and ""
    frame = frame.with_columns(pl.col(pl.Boolean).cast(pl.Int8),
                               pl.col(pl.Utf8, pl.Categorical).cast(pl.Utf8).fill_null(""))
    # names cut to Stata's 32 characters here rather than by pandas, which loses a cut date column's format
    cut = {c: c[:32] for c in frame.columns if len(c) > 32}
    clashes = sorted(c for c in frame.columns if [n[:32] for n in frame.columns].count(c[:32]) > 1)
    if clashes:
        raise ValueError(f"{out.name}: {', '.join(clashes)} are one name once cut to Stata's 32 characters: "
                         "rename them on the line that writes them")
    for name, short in cut.items():
        console.print(f"[yellow]{out.name}: {name} is cut to {short}, Stata's longest name")
    frame = frame.rename(cut)
    dates = {c: "td" for c, t in frame.schema.items() if t == pl.Date}
    table = pd.DataFrame({c: frame[c].to_numpy() for c in frame.columns})  # numpy: no pyarrow needed
    with warnings.catch_warnings():  # pandas warns of those cuts too, less plainly
        warnings.simplefilter("ignore")
        table.to_stata(out, write_index=False, version=118, convert_dates=dates)


def debug_databank(data: Path, suffix: str, extract: Path) -> Path:
    """Cut the databank to people whose pik ends in suffix, plus their parents, grandparents, ..., so
    every parent id still points to a person. Written to extract in the same partitioned/{cohort}/
    layout the modules read, built once per suffix and reused after. Returns extract."""
    # An extract built before the databank gained a column would still be read -- scan fills a column
    # a file does not have with nulls -- so a debug run would quietly see nothing in it. The marker
    # records the columns the extract was built with, and a different SCHEMA rebuilds it.
    marker, columns = extract / "_complete", ",".join(SCHEMA)
    if marker.exists() and marker.read_text(encoding="utf-8") == columns:
        console.print(f"reusing debug extract {extract} (delete it to rebuild)")
    else:
        if marker.exists():
            console.print(f"[yellow]rebuilding debug extract {extract}: the databank's columns have changed")
        bank = scan(root=data).drop("age")
        keep, links = pl.collect_all([bank.filter(pl.col(PIK).str.ends_with(suffix)).select(PIK).unique(),
                                      bank.unpivot(index=PIK, on=[PARENT1, PARENT2], value_name="parent")
                                      .drop_nulls("parent").select(PIK, "parent").unique()])
        keep = new = keep[PIK]
        while new.len():  # add the parents of the people just added, until there are none left
            parents = links.filter(pl.col(PIK).is_in(new.implode()))["parent"].unique()
            new = parents.filter(~parents.is_in(keep.implode()))
            keep = pl.concat([keep, new])

        rows = bank.filter(pl.col(PIK).is_in(keep.implode())).collect()
        by_cohort = rows.partition_by("yob", as_dict=True)
        for cohort in sorted(d.name for d in (data / "partitioned").iterdir() if d.is_dir()):
            (extract / "partitioned" / cohort).mkdir(parents=True, exist_ok=True)  # every cohort gets a file, so cohort globs match
            # written as the bank holds it, without what scan added
            by_cohort.get((int(cohort),), rows.clear()).select(list(SCHEMA)).cast(SCHEMA).write_parquet(extract / "partitioned" / cohort / f"db_cohort{cohort}_debug.parquet")
        marker.write_text(columns, encoding="utf-8")  # written last, so a half-built extract is never reused

    keep = debug_sample(extract)
    n_sampled = int(keep.str.ends_with(suffix).sum())
    console.print(f"[bold]debug:[/] {n_sampled:,} people with pik ending {suffix}, plus {keep.len() - n_sampled:,} of their "
                  f"parents/grandparents, kept so parent ids resolve (they appear in outputs too); outputs in {extract.parent}")
    return extract


@cache
def debug_sample(extract: Path) -> pl.Series:
    """The piks in a debug extract."""
    return pl.scan_parquet(Path(extract) / "partitioned" / "*" / "*.parquet").select(PIK).unique().collect()[PIK]


def debug_input(value, keep: pl.Series, folder: Path):
    """An argument of a run() line in a debug run: the file it names, cut to the debug sample and copied
    into folder. A .parquet another line wrote is found as the .csv a debug run wrote instead
    (as_written); anything that is not a file (a number, a list, a folder) passes through untouched."""
    if not isinstance(value, (str, Path)) or not (path := as_written(value)).is_file():
        return value
    frame = read_frame(path)
    if PIK in frame.columns:
        frame = frame.filter(pl.col(PIK).is_in(keep.implode()))
    else:
        console.print(f"[yellow]{path} has no {PIK} column: debug keeps its first {FALLBACK_ROWS:,} rows")
        frame = frame.head(FALLBACK_ROWS)
    out = folder / f"{path.stem}_debug{path.suffix}"
    write_frame(frame, out)
    return out


def show(name: str, output, suffix: str, demo: dict):
    """Print the first rows of a module's output, then a demo of a few sampled children."""
    if isinstance(output, dict):  # e.g. underlying_data_checks returns {check: passed}
        output = pl.DataFrame({"check": list(output), "passed": list(output.values())})
    console.rule(f"[bold]{name}: first {HEAD_ROWS} rows of the output")
    with pl.Config(tbl_rows=HEAD_ROWS, tbl_cols=-1):
        print(output.head(HEAD_ROWS))
    if PIK not in output.columns:
        console.print(f"no {PIK} column in this output, so no per-child demo")
        return

    # prefer sampled children whose output rows match the module's demo filter (e.g. linked)
    prefer = demo.get("prefer", pl.lit(True))
    sampled = output.filter(pl.col(PIK).str.ends_with(suffix))
    pool = sampled if sampled.height else output  # fall back to anyone in the output
    kids = (pool.group_by(PIK).agg(prefer.any().alias("preferred"))
            .sort(["preferred", PIK], descending=[True, False])[PIK].head(DEMO_CHILDREN))

    columns = demo.get("databank_columns", [])  # shown after pik, year, yob, age
    cohorts = (sorted(output.filter(pl.col(PIK).is_in(kids.implode()))["yob"].cast(pl.Int64).unique().to_list())
               if "yob" in output.columns else None)  # only their cohorts' files are opened
    bank = (scan(cohorts).filter(pl.col(PIK).is_in(kids.implode()))
            .select(PIK, "yr", "yob", "age", *columns).sort(PIK, "yr").collect())
    with pl.Config(tbl_rows=-1, tbl_cols=-1):
        console.rule(f"[bold]demo: {kids.len()} children {kids.to_list()} in the stacked databank")
        print(bank)
        console.rule(f"[bold]demo: the same children in the {name} output")
        print(output.filter(pl.col(PIK).is_in(kids.implode())))


# ======== sample frame: every module covers only the people in it

SAMPLE_MODULE = "sample_frame"  # the module that builds a frame, and the only one that takes none


def read_sample(sample_frame: Path | str | None) -> pl.DataFrame | None:
    """The people a module covers: one row per pik, with yob where the frame carries one, read from the
    sample frame file named on that module's line. None when the line names none, which covers everyone.

    Every module that covers people takes sample_frame= and reads it with this. The frame is an
    argument like any other input, so a metafile line shows which frame it runs on, and two lines can
    run on different frames -- one cohort's, say, where sample_frame wrote several."""
    if sample_frame is None:
        return None
    path = Path(sample_frame)
    if not path.is_file():
        raise FileNotFoundError(f"the sample frame {path} does not exist: run the sample_frame line that "
                                "writes it first, or pass sample_frame=None to cover everyone")
    return sample_columns(read_frame(path))


def sample_columns(frame: pl.DataFrame) -> pl.DataFrame:
    """One row per pik, keeping yob when the frame has it."""
    columns = [PIK] + (["yob"] if "yob" in frame.columns else [])
    return frame.select(columns).unique(subset=PIK, keep="first", maintain_order=True)


def sample_cohorts(sample: pl.DataFrame | None) -> list[int] | None:
    """The birth cohorts a sample frame covers, to pass to scan as cohorts, or None for every cohort.

    The bank is partitioned by cohort, so naming the frame's cohorts is what stops a module opening
    every cohort's files and then throwing most of the rows away (see scan). None when there is no
    frame, or when it carries no yob to prune by. Cast because a csv frame reads its columns as text."""
    if sample is None or "yob" not in sample.columns:
        return None
    return sorted(sample["yob"].drop_nulls().cast(pl.Int64).unique()) or None


def in_sample(frame: pl.LazyFrame | pl.DataFrame, sample: pl.DataFrame | None, column: str = PIK):
    """frame's rows whose column holds a pik in the sample; all of them when sample is None.
    Every module applies this to the people it covers."""
    if sample is None:
        return frame
    keep = sample.rename({PIK: column})
    return frame.join(keep.lazy() if isinstance(frame, pl.LazyFrame) else keep, on=column, how="semi")


def check_in_sample(module: str, result, sample: pl.DataFrame | None):
    """A module's output holds no one outside the sample frame (checked by run, for every module)."""
    if sample is None or not isinstance(result, pl.DataFrame) or PIK not in result.columns:
        return
    outside = result.select(PIK).unique().join(sample, on=PIK, how="anti")
    assert outside.is_empty(), f"{module}: {outside.height:,} piks outside the sample frame, e.g. {outside[PIK][0]}"


# ======== running

# Where a submitted job picks up what to run. This is a hand-off, not a record: oi_tools writes the
# record itself, one .log file per submission under logs/{module}/{job id}/, and there is no reason
# for the build to keep a second one beside it.
JOB_ARGUMENTS = Path(tempfile.gettempdir()) / "oi_build_jobs"


def create_job(settings: dict) -> str:
    """Write one job's arguments where the job about to be submitted will look for them, and return
    the id that names them -- which is what to submit the job with.

    A job is started as `python utilities.py JOB_ID`, so the module name and its arguments -- a dict
    of variables, a list of levels, a handful of paths -- cannot ride on the command line: the id is
    all that fits. oi_tools names the PBS job and its log folder after the arguments it is handed, so
    a long one would also make an unusable job name. The arguments go to a file the id names instead,
    in the temp directory rather than the repository, since nothing reads it once the job has run.

    The id is minted here rather than by the caller, because naming the arguments is the only thing it
    is for. It is a timestamp, so it also reads as one wherever it turns up: the PBS job is
    {module}-{id} and oi_tools files that submission's log under logs/{module}/{id}/."""
    JOB_ARGUMENTS.mkdir(parents=True, exist_ok=True)
    job_id = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    (JOB_ARGUMENTS / f"{job_id}.json").write_text(json.dumps(settings, default=str), encoding="utf-8")
    return job_id


def take_arguments(job_id: str) -> dict:
    """The arguments handed to the job with this id. Read, not consumed: a job that has to be run
    again reads the same file, and the temp directory clears itself."""
    path = JOB_ARGUMENTS / f"{job_id}.json"
    if not path.is_file():
        raise KeyError(f"no arguments for job {job_id}: {path} is not there. A job reads them from "
                       "the machine that submitted it, so it has to run where run(..., job=...) was called")
    return json.loads(path.read_text(encoding="utf-8"))


def in_job() -> bool:
    """True inside a PBS job, where nothing is submitted again."""
    return "PBS_JOBID" in os.environ


def run(module: str, output: Path | None = None, debug: str | None = None,
        job: str | None = None, mem: str = "16G", cpus: int = 4, **options):
    """Run one module and return its output.

    Every input the build itself produced is an argument on its line, the sample frame included: the
    module takes sample_frame= and reads it with read_sample, so the line shows which frame it runs on
    and nothing is carried between lines. The fixed sources under it -- the databank, the ACS releases,
    the censuses, the crosswalk weights -- are not arguments at all: they are SOURCES, which the
    metafile's filepaths(debug=...) points at a debug extract when there is one.

    job=None runs the module here, which is what an interactive session and a debug run want.
    job="submit" sends it to PBS as its own job instead, with mem and cpus, and waits for it; inside a
    job it always runs here. The metafile sets one JOB for the whole build and every line passes it on.

    In a debug run, every argument that is an existing file (the sample frame, the linkages, ...) is
    first cut to the debug sample, a .parquet output is written as .csv instead (and as .dta beside
    it, unless the metafile sets DEBUG_DTA = False), and a demo is printed after. A module's second
    output, an argument named *_output (income's people_output), is an output too: never cut as if it
    were an input, and given a .dta beside it, read from the file the module wrote. It keeps the name
    its line gave it, so the .dta is typed from the parquet rather than from csv text."""
    if isinstance(options.get("sample_frame"), (pl.DataFrame, pl.LazyFrame)):
        raise ValueError("sample_frame= is the path of a frame to read, not its rows: pass the file "
                         "the sample_frame line wrote, or None to cover everyone")
    if isinstance(options.get("bank"), (pl.DataFrame, pl.LazyFrame)):  # rows, not a file to read
        if job is not None:
            raise ValueError("bank= holds rows, which a PBS job runs too late to be given: pass a path "
                             "instead, or run it here with job=None")
        if debug:
            raise ValueError("bank= holds rows, which are not cut to the debug sample the way a path "
                             "would be: pass a path instead, or drop debug= for this line")
    if job is not None and not in_job():
        if shutil.which("qsub") is None:
            raise SystemExit(f"PBS is not available here (no qsub), so {module} cannot be submitted: "
                             "set JOB = None in the metafile to run the build here")
        from oi_tools.pbs import submit_job
        # this file, run with the id create_job filed its arguments under, as a job named after the module
        # debug_dta goes with it: a job starts a fresh python, where the metafile's setting was never made
        submit_job(Path(__file__), [create_job(dict(module=module, output=output, debug=debug,
                                                    debug_dta=_debug["dta"], **options))],
                   wait=True, base_job_name=module, mem=mem, cpus=cpus)
        return None

    output = output and Path(output)
    seconds = [name for name, value in options.items()     # a module's second output: people_output=
               if name.endswith("_output") and isinstance(value, (str, Path))]
    if debug:
        # the databank is already the debug extract: filepaths(debug=...) pointed SOURCES at it when
        # the metafile's settings ran, so the modules below read it without being told
        extract = SOURCES.databank
        keep = debug_sample(extract)
        # a second output is written, not read: an earlier run's copy is not cut as if it were an input
        options = {name: value if name in seconds else debug_input(value, keep, extract.parent / "intermediate")
                   for name, value in options.items()}
        if output is not None and output.suffix.lower() == ".parquet":
            # a debug output is small and there to be read, and csv opens in anything. The sample frame
            # too, now that sample_frame writes the file its line names rather than one of its own
            output = output.with_suffix(".csv")
    console.rule(f"[bold cyan]{module}")
    code = importlib.import_module(module)  # every module follows the convention: run(output, ...)
    result = code.run(output=output, **options) if output else code.run(**options)
    # the frame is read again here, so the check is against the file the line named rather than
    # against whatever the module made of it
    check_in_sample(module, result, read_sample(options.get("sample_frame")))
    preview(module, result, output, rows=0 if debug else None)
    if debug:
        if _debug["dta"] and isinstance(result, pl.DataFrame) and output is not None and output.suffix:
            write_dta(result, output.with_suffix(".dta"))
            console.print(f"for Stata: {output.with_suffix('.dta')}")
        for name in (n for n in seconds if _debug["dta"] and Path(options[n]).is_file()):
            write_dta(read_frame(options[name]), Path(options[name]).with_suffix(".dta"))
            console.print(f"for Stata: {Path(options[name]).with_suffix('.dta')}")
        show(module, result, debug, getattr(code, "DEMO", {}))
    return result


if __name__ == "__main__":  # the command a PBS job made by run(..., job=...) executes: python utilities.py JOB_ID
    settings = take_arguments(sys.argv[1])  # what run(..., job=...) left for the id it was given
    debug_dta(settings.pop("debug_dta", True))
    run(settings.pop("module"), **settings)

# copied from oi-build (master zip of 2026-12-11, no commit hash): code/build/modules/utilities.py
# changed for this project: the ACS, crosswalk, Atlas and bank-span code and the fixed sources other than the databank
# are removed; scan ignores columns outside the schema; comments shortened.
# Rows 48, 49 of DECISIONS.md.
'''
What the modules and the metafile share: the databank readers, the preview card, debug mode, the sample frame, the .dta
hand-off, and run(), which runs one module here or as a PBS job.

A module has run(output, sample_frame, **options) and returns its output. The databank is not an argument: modules read
it through scan and databank_pull, which follow SOURCES. An optional DEMO dict picks the examples the debug demo prints.
'''
import importlib
import json
import os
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
from filepaths import DATA_DIR

console = Console()

# ======== databank
SCHEMA = schema
PIK, PARENT1, PARENT2, AGI = "pik", "claimer_pik_p", "claimer_pik_s", "adjgross"
WAGES, SPOUSE_WAGES = "wages", "wages_spouse"     # own and spouse's W-2 wages; a row can have wages and no AGI
# the parent links: what parent_child_linkages writes the claiming adults as, and their birth years
PARENT1_PIK, PARENT2_PIK = "parent1_pik", "parent2_pik"
PARENT1_YOB, PARENT2_YOB = "parent1_yob", "parent2_yob"
PIK_WIDTH = 9
FIRST_PARENTED_COHORT = 1978   # earlier cohorts were never assigned parents
# digits in each address field; mafid is the housing unit in the Census Bureau's Master Address File
SOURCE_WIDTH = {"state": 2, "county": 3, "tract": 6, "block": 4, "zip5": 5, "mafid": 9}
# race and Hispanic origin: one column per source (2000 census, 2010 census, ACS); RECORDED is when each asked
GENDER = "gender"
RACE_ACS_YR = "race_acs_yr"
RECORDED = {"2000": 2000, "2010": 2010, "acs": RACE_ACS_YR}
RACE = [f"race1_{source}" for source in RECORDED]
HISP = [f"hisp_{source}" for source in RECORDED]
YOB = (pl.col("dobcc").cast(pl.Int32) * 100 + pl.col("dobyy")).alias("yob")


def dob(yob: int) -> dict[str, int]:
    """A birth year as the bank stores it, century and two digits apart."""
    return {"dobcc": yob // 100, "dobyy": yob % 100}


def scan(cohorts: list[int] | None = None, root: Path | None = None) -> pl.LazyFrame:
    """The databank plus yob and age, yr and wages as Int64. cohorts opens only those cohorts' folders; a column a
    file lacks reads as null, one outside SCHEMA is ignored. root= is for debug_databank, which reads the real bank."""
    root = Path(root or SOURCES.databank) / "partitioned"
    folders = [root] if cohorts is None else [root / str(cohort) for cohort in cohorts]
    files = [file for folder in folders for file in sorted(folder.rglob("*.parquet"))]
    if not files:
        which = "" if cohorts is None else f" for cohorts {cohorts}"
        raise FileNotFoundError(f"no parquet files{which} under {root}")
    return (pl.scan_parquet(files, schema=SCHEMA, missing_columns="insert", extra_columns="ignore")
            .with_columns(pl.col("yr", WAGES, SPOUSE_WAGES).cast(pl.Int64), YOB)
            .with_columns(age=pl.col("yr") - pl.col("yob")))


def as_bank(given) -> pl.LazyFrame:
    """A bank= handed to a module instead of a pull: rows, or a file path. Used as given."""
    if isinstance(given, (pl.LazyFrame, pl.DataFrame)):
        return given.lazy()
    return scan_frame(given)


def databank_pull(restrictions: dict, columns: list[str],
                  years: tuple[int, int] | None = None) -> pl.LazyFrame:
    """scan, kept to restrictions ({column: values}; "yob" also picks the cohort folders) and years (first, last), with
    pik, yr, yob, age and columns. Restrict only on time-invariant traits, never on income."""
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


# ======== the fixed source, read at every call so a debug run can point it at its extract
SOURCES = SimpleNamespace(databank=DATA_DIR)


def set_sources(**where: Path | str) -> dict[str, Path]:
    """Point a fixed source somewhere else (filepaths(debug=...) does, for the debug extract); returns the old paths."""
    before = {}
    for name, path in where.items():
        if not hasattr(SOURCES, name):
            raise ValueError(f"there is no fixed source {name!r}: they are {list(vars(SOURCES))}")
        before[name] = getattr(SOURCES, name)
        setattr(SOURCES, name, Path(path))
    return before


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
    # the marker records the columns the extract was built with; a different SCHEMA rebuilds it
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


def read_sample(sample_frame: Path | str | None) -> pl.DataFrame | None:
    """The people a module covers (pik, and yob if present) from the sample frame on its line; None covers everyone."""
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
    """The frame's birth cohorts, for scan; None when there is no frame or no yob."""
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

# where a submitted PBS job finds its arguments (oi_tools keeps the logs)
JOB_ARGUMENTS = Path(tempfile.gettempdir()) / "oi_build_jobs"


def create_job(settings: dict) -> str:
    """Write a job's arguments to a file and return its id (a timestamp): only the id fits on the job's command line."""
    JOB_ARGUMENTS.mkdir(parents=True, exist_ok=True)
    job_id = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    (JOB_ARGUMENTS / f"{job_id}.json").write_text(json.dumps(settings, default=str), encoding="utf-8")
    return job_id


def take_arguments(job_id: str) -> dict:
    """The arguments filed under job_id; read, not consumed, so a rerun finds them."""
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

    job=None runs it here; job="submit" sends it to PBS with mem and cpus and waits. In a debug run every input file is
    cut to the debug sample, a .parquet output is written as .csv (and .dta), and a demo is printed after. An argument
    named *_output is a second output: never cut, and given a .dta too."""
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

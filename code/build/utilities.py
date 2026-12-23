# copied from oi-build (master zip of 2026-12-11, no commit hash): code/build/modules/utilities.py
# changed for this project: only the databank readers, the sample frame, save and run are kept; scan ignores columns
# outside the schema.
'''
What the modules and the metafile share. A module has run(output, sample_frame, **options) and returns its output.
'''
import importlib
from pathlib import Path

import polars as pl

from db_schema import schema
from filepaths import DATA_DIR

# ======== databank
SCHEMA = schema
PIK, PARENT1, PARENT2 = "pik", "claimer_pik_p", "claimer_pik_s"
WAGES, SPOUSE_WAGES = "wages", "wages_spouse"
PARENT1_PIK, PARENT2_PIK = "parent1_pik", "parent2_pik"     # the parent links, for the kids step
PARENT1_YOB, PARENT2_YOB = "parent1_yob", "parent2_yob"
FIRST_PARENTED_COHORT = 1978   # earlier cohorts were never assigned parents
SOURCE_WIDTH = {"state": 2, "county": 3, "tract": 6, "block": 4, "zip5": 5, "mafid": 9}   # digits in each address field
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


def scan(cohorts: list[int] | None = None) -> pl.LazyFrame:
    """The databank plus yob and age; cohorts opens only those cohorts' folders."""
    root = DATA_DIR / "partitioned"
    folders = [root] if cohorts is None else [root / str(cohort) for cohort in cohorts]
    files = [file for folder in folders for file in sorted(folder.rglob("*.parquet"))]
    if not files:
        raise FileNotFoundError(f"no parquet files under {root} for cohorts {cohorts}")
    return (pl.scan_parquet(files, schema=SCHEMA, missing_columns="insert", extra_columns="ignore")
            .with_columns(pl.col("yr", WAGES, SPOUSE_WAGES).cast(pl.Int64), YOB)
            .with_columns(age=pl.col("yr") - pl.col("yob")))


def databank_pull(restrictions: dict, columns: list[str], years: tuple[int, int] | None = None) -> pl.LazyFrame:
    """scan, kept to restrictions ({column: values}; "yob" picks the cohort folders) and years (first, last), with
    pik, yr, yob, age and columns. Restrict only on time-invariant traits."""
    bank = scan(restrictions.get("yob"))
    for column, keep in restrictions.items():
        if column != "yob":
            bank = bank.filter(pl.col(column).is_in(list(keep)))
    if years:
        bank = bank.filter(pl.col("yr").is_between(*years))
    return bank.select(PIK, "yr", "yob", "age", *columns)


def check_choice(name: str, chosen, options):
    if chosen not in options:
        raise ValueError(f"{name} must be {' or '.join(map(repr, options))}, not {chosen!r}")


def save(frame: pl.DataFrame, out: Path, counts: dict):
    """Write a module's output and print one line of counts."""
    out.parent.mkdir(parents=True, exist_ok=True)
    frame.write_parquet(out)
    print(f"{out}: " + ", ".join(f"{k} {v:,}" if v is not None else f"{k} none" for k, v in counts.items()))


# ======== sample frame: every module covers only the people in it
def read_sample(sample_frame: Path | None) -> pl.DataFrame | None:
    """One row per pik (with yob if the frame has it); None covers everyone."""
    if sample_frame is None:
        return None
    frame = pl.read_parquet(sample_frame)
    return frame.select(PIK, *(["yob"] if "yob" in frame.columns else [])).unique(subset=PIK, maintain_order=True)


def sample_cohorts(sample: pl.DataFrame | None) -> list[int] | None:
    """The frame's birth cohorts, for scan; None when there is no frame or no yob."""
    if sample is None or "yob" not in sample.columns:
        return None
    return sorted(sample["yob"].drop_nulls().cast(pl.Int64).unique()) or None


def in_sample(frame: pl.LazyFrame, sample: pl.DataFrame | None) -> pl.LazyFrame:
    return frame if sample is None else frame.join(sample.lazy(), on=PIK, how="semi")


def run(module: str, output: Path, **options) -> pl.DataFrame:
    """Run one module, then check its output holds no one outside its sample frame."""
    print(f"======== {module}", flush=True)
    result = importlib.import_module(module).run(output=output, **options)
    sample = read_sample(options.get("sample_frame"))
    if sample is not None:
        outside = result.select(PIK).unique().join(sample, on=PIK, how="anti")
        assert outside.is_empty(), f"{module}: {outside.height:,} piks outside the sample frame"
    return result

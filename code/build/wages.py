# written for this project, started from income.py
'''
wages: each participant's W-2 wages by event year (tax year minus enrollment year), one row per person per event year.

Every participant in the bank has a row for each event year in the window whose tax year is 1999-2025 (choice 31):
    no W-2 that year (null wages or no bank row)    0, wages_missing True (choice 34)
    tax year after the bank's death date             no row (choice 63)

Arguments on the metafile line
    sample_frame     List 2: pik, program, site, enroll_year, treated, birth_year
    event_window     [FIRST, LAST] event years kept (choice 36)
    real_dollars     the year's dollars of wages_real (choice 35)
    topcode          wages_real above this is set to it, year by year (choice 35)

Output columns: pik, program, site, enroll_year, treated, yob (the bank's), yr, event_year, wages (dollars of yr), wages_missing,
wages_real (real_dollars dollars, top-coded).
'''
from pathlib import Path

import polars as pl

from cpi import adjust
from utilities import PIK, databank_pull, save

WAGES_START, WAGES_END = 1999, 2025     # choice 30: the tax years W-2 wages cover; make_databank reads them too
WAGE_COL = "wages"                      # choice 32: the person's own W-2 wages
KEEP = [PIK, "program", "site", "enroll_year", "treated"]


def validate(out: pl.DataFrame, persons: pl.DataFrame, records: pl.DataFrame, event_window: list[int], topcode: int):
    assert not out.select(PIK, "event_year").is_duplicated().any(), "duplicate rows by pik x event_year"
    assert out["event_year"].is_between(*event_window).all(), "row outside the event window"
    assert out["yr"].is_between(WAGES_START, WAGES_END).all(), "row outside the wages years"
    assert (out["wages_real"] <= topcode).all(), "wages_real above the top-code"
    # rows each person should have, counted by arithmetic, so a wrong grid in run() cannot agree with itself
    first = pl.max_horizontal(pl.lit(event_window[0]), WAGES_START - pl.col("enroll_year"))
    last = pl.min_horizontal(pl.lit(event_window[1]), WAGES_END - pl.col("enroll_year"),
                             pl.col("died") - pl.col("enroll_year"))
    expected = persons.select((last - first + 1).clip(lower_bound=0).sum()).item()
    assert out.height == expected, "a year in the window is missing, or a row is outside it"
    checked = out.join(records.select(PIK, "yr", pl.col(WAGE_COL).alias("bank")), on=[PIK, "yr"], how="left")
    assert checked.select(pl.col("wages").eq(pl.col("bank").fill_null(0)).all()).item(), "a wage is not the bank's"
    assert checked.select(pl.col("wages_missing").eq(pl.col("bank").is_null()).all()).item(), "wages_missing mislabelled"


def summarize(out: pl.DataFrame) -> dict[str, float]:
    return out.select(pl.len().alias("rows"), pl.col(PIK).n_unique().alias("people"),
                      pl.col("wages_missing").sum().alias("missing_counted_as_0"),
                      pl.col("wages_real").median().alias("median_wages_real")).row(0, named=True)


def run(output: Path, sample_frame: Path, event_window: list[int], real_dollars: int, topcode: int) -> pl.DataFrame:
    people = pl.read_parquet(sample_frame)
    if people.select(PIK).is_duplicated().any():
        raise ValueError("the participant list has a pik twice")

    cohorts = sorted(people["birth_year"].unique().to_list())       # open only these cohorts' files
    records = (databank_pull({"yob": cohorts}, [WAGE_COL, "dodcc", "dodyy"], years=(WAGES_START, WAGES_END))
               .select(PIK, "yob", pl.col("yr").cast(pl.Int64), WAGE_COL,
                       died=pl.col("dodcc").cast(pl.Int64) * 100 + pl.col("dodyy"))
               .collect(engine="streaming"))
    # one row per participant the bank holds; a participant with no bank record is out (choice 31)
    persons = (people.select(KEEP).with_columns(pl.col("enroll_year").cast(pl.Int64))
               .join(records.group_by(PIK).agg(pl.col("yob").first(), pl.col("died").min()), on=PIK, how="inner"))
    event_years = pl.DataFrame({"event_year": range(event_window[0], event_window[1] + 1)}, schema={"event_year": pl.Int64})

    out = (persons.join(event_years, how="cross")
           .with_columns(yr=pl.col("enroll_year") + pl.col("event_year"))
           .filter(pl.col("yr").is_between(WAGES_START, WAGES_END)                       # choice 31
                   & (pl.col("died").is_null() | (pl.col("yr") <= pl.col("died"))))     # choice 63
           .join(records.select(PIK, "yr", WAGE_COL), on=[PIK, "yr"], how="left")       # choice 31: with or without a bank row
           .with_columns(wages_missing=pl.col(WAGE_COL).is_null(), wages=pl.col(WAGE_COL).fill_null(0))  # choice 34
           .with_columns(wages_real=adjust("wages", from_year="yr", to_year=real_dollars).clip(upper_bound=topcode))
           .select(*KEEP, "yob", "yr", "event_year", "wages", "wages_missing", "wages_real")
           .sort(PIK, "event_year"))

    validate(out, persons, records, list(event_window), topcode)
    save(out, output, summarize(out))
    return out


if __name__ == "__main__":
    raise SystemExit("run this module from code/build/metafile.py")

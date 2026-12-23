# written for this project, started from income.py
'''
wages: each participant's W-2 wages by event year (tax year minus enrollment year), one row per person per event year.

A person has a row only for a tax year the bank holds (choice 31):
    bank row with no wages     counts as 0, wages_missing True (choice 34)
    no bank row that year      no output row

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


def validate(out: pl.DataFrame, people: pl.DataFrame, records: pl.DataFrame, event_window: list[int], topcode: int):
    assert not out.select(PIK, "event_year").is_duplicated().any(), "duplicate rows by pik x event_year"
    assert out["event_year"].is_between(*event_window).all(), "row outside the event window"
    assert out["yr"].is_between(WAGES_START, WAGES_END).all(), "row outside the wages years"
    assert (out["wages_real"] <= topcode).all(), "wages_real above the top-code"
    # the bank's records joined again, so a wrong join in run() cannot agree with itself
    held = (people.select(PIK, "enroll_year").join(records, on=PIK)
            .filter((pl.col("yr") - pl.col("enroll_year")).is_between(*event_window)))
    assert out.height == held.height, "a bank record in the window is missing, or a row has no bank record"
    checked = out.join(held.select(PIK, "yr", pl.col(WAGE_COL).alias("bank")), on=[PIK, "yr"], how="left")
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
    records = (databank_pull({"yob": cohorts}, [WAGE_COL], years=(WAGES_START, WAGES_END))
               .select(PIK, "yob", "yr", WAGE_COL).collect(engine="streaming"))

    out = (people.select(KEEP).join(records, on=PIK, how="inner")
           .with_columns(event_year=(pl.col("yr") - pl.col("enroll_year")).cast(pl.Int64),
                         wages_missing=pl.col(WAGE_COL).is_null())
           .filter(pl.col("event_year").is_between(*event_window))
           .with_columns(wages=pl.col(WAGE_COL).fill_null(0))
           .with_columns(wages_real=adjust("wages", from_year="yr", to_year=real_dollars).clip(upper_bound=topcode))
           .select(*KEEP, "yob", "yr", "event_year", "wages", "wages_missing", "wages_real")
           .sort(PIK, "event_year"))

    validate(out, people, records, list(event_window), topcode)
    save(out, output, summarize(out))
    return out


if __name__ == "__main__":
    raise SystemExit("run this module from code/build/metafile.py")

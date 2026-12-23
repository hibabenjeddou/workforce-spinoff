# copied from oi-build (master zip of 2026-12-11, no commit hash): code/build/modules/demographics.py
# changed for this project: comments shortened
'''
demographics: one row per person with gender, race and Hispanic origin (hisp).

The bank records gender on every tax-year row, and race and hisp once per source (2000 census, 2010 census, ACS);
a person's recordings can disagree or be missing. resolve= picks one of the person's own values:
    "most_common"  the value most recordings carry, a tie to the earliest (default)
    "first"        the earliest recording
    "latest"       the latest recording

Arguments: traits (any of "gender", "race", "hisp"), resolve, sample_frame (None: everyone in the bank).
Columns: pik; {trait} (empty where nothing is recorded); {trait}_varied (recordings disagreed); {trait}_recorded (the
tax year, census or ACS year the value came from). Values are written as the bank holds them.
'''
from pathlib import Path

import polars as pl

from utilities import (GENDER, HISP, PIK, RACE, RECORDED, check_choice, databank_pull, in_sample, read_sample,
                       sample_cohorts, save)

# ======== settings
# each trait's bank columns: {column: when it was recorded}, a year or the column holding one
TRAITS = {
    "gender": {GENDER: "yr"},
    "race": {column: when for column, when in zip(RACE, RECORDED.values())},
    "hisp": {column: when for column, when in zip(HISP, RECORDED.values())},
}
RESOLVE = ("most_common", "first", "latest")   # the first is the default


def recordings(rows: pl.LazyFrame, trait: str) -> pl.LazyFrame:
    """Each person's distinct recordings of one trait: pik, recorded, value."""
    parts = []
    for column, recorded in TRAITS[trait].items():
        when = pl.lit(recorded, pl.Int64) if isinstance(recorded, int) else pl.col(recorded).cast(pl.Int64)
        parts.append(rows.select(PIK, when.alias("recorded"), pl.col(column).alias("value")))
    return pl.concat(parts).drop_nulls("value").unique()


def settle(held: pl.DataFrame, trait: str, resolve: str) -> pl.DataFrame:
    """One row per person: the value resolve= picks, whether it had to, and where it came from."""
    counted = held.group_by(PIK, "value").agg(pl.len().alias("recordings"),
                                              pl.col("recorded").min().alias("earliest"),
                                              pl.col("recorded").max().alias("latest"))
    # per rule: the sort columns, their directions, and which recording is named
    order, descending, taken = {
        "most_common": (["recordings", "earliest"], [True, False], "earliest"),  # a tie to the earliest
        "first": (["earliest"], [False], "earliest"),
        "latest": (["latest"], [True], "latest"),
    }[resolve]
    return (counted.sort(PIK, *order, descending=[False, *descending], maintain_order=True)
            .group_by(PIK, maintain_order=True)
            .agg(pl.col("value").first().alias(trait),
                 (pl.len() > 1).alias(f"{trait}_varied"),
                 pl.col(taken).first().alias(f"{trait}_recorded")))


# ======== validation and summary

def check_values(out: pl.DataFrame, held: dict[str, pl.DataFrame], traits: list[str]):
    """Every value is the person's own, varied is right, and recorded holds the value."""
    for trait in traits:
        flag, source = f"{trait}_varied", f"{trait}_recorded"
        theirs = held[trait].group_by(PIK).agg(pl.col("value").unique().alias("held"))
        beside = out.select(PIK, trait, flag, source).join(theirs, on=PIK, how="left")
        assert beside.drop_nulls(trait).select(pl.col("held").list.contains(pl.col(trait)).all()).item(), \
            f"{trait}: a value that person's own rows do not hold"
        assert beside.filter(pl.col(trait).is_null())["held"].list.len().sum() == 0, \
            f"{trait}: a person with a recorded value was left empty"
        assert beside.select((pl.col(flag).fill_null(False) == (pl.col("held").list.len() > 1)).all()).item(), \
            f"{trait}: {flag} does not say whether their recordings agreed"
        named = out.select(PIK, pl.col(trait).alias("value"), pl.col(source).alias("recorded")).drop_nulls("value")
        assert named.join(held[trait], on=[PIK, "value", "recorded"], how="anti").height == 0, \
            f"{trait}: {source} names a recording that does not hold that value"


def validate(out: pl.DataFrame, people: pl.DataFrame, held: dict[str, pl.DataFrame], traits: list[str]):
    assert not out.select(PIK).is_duplicated().any(), "more than one row for a person"
    assert out.select(PIK).sort(PIK).equals(people.select(PIK).sort(PIK)), \
        "the rows are not the people covered"
    check_values(out, held, traits)


def summarize(out: pl.DataFrame, traits: list[str]) -> dict[str, int]:
    counts = [pl.len().alias("people")]
    for trait in traits:
        counts.append(pl.col(trait).is_not_null().sum().alias(f"{trait}_known"))
        counts.append(pl.col(f"{trait}_varied").sum().alias(f"{trait}_varied"))
    return out.select(*counts).row(0, named=True)


# ======== metafile interface

def run(output: Path, traits: list[str], resolve: str = RESOLVE[0], sample_frame: Path | None = None) -> pl.DataFrame:
    """The traits that belong to a person rather than to a person-year, one row each."""
    if not traits or not set(traits) <= set(TRAITS):
        raise ValueError(f"traits must be some of {list(TRAITS)}, not {traits!r}")
    check_choice("resolve", resolve, RESOLVE)
    traits = [trait for trait in TRAITS if trait in traits]

    sample = read_sample(sample_frame)
    columns = [column for trait in traits for column in TRAITS[trait]]
    columns += sorted({when for trait in traits for when in TRAITS[trait].values()
                       if isinstance(when, str) and when != "yr"})
    bank = databank_pull({"yob": sample_cohorts(sample)}, columns)
    rows = in_sample(bank, sample)
    # the people covered and each trait's recordings, in one streaming pass
    people, *found = pl.collect_all([rows.select(PIK).unique(), *[recordings(rows, trait) for trait in traits]],
                                    engine="streaming")
    held = dict(zip(traits, found))

    out = people
    for trait in traits:
        out = out.join(settle(held[trait], trait, resolve), on=PIK, how="left")
    out = out.with_columns(pl.col("^.+_varied$").fill_null(False)).sort(PIK)

    validate(out, people, held, traits)
    save(out, output, summarize(out, traits))
    return out


if __name__ == "__main__":
    raise SystemExit("run this module from code/build/metafile.py")

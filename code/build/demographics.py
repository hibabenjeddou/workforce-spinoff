# copied from oi-build (master zip of 2026-12-11, no commit hash): code/build/modules/demographics.py
'''
demographics

Objective
    One row per person, holding the traits that are meant to be properties of the person rather than
    of a person-year: gender, race and Hispanic origin. All are in the databank, and none arrives as
    one value.

    gender is one column, repeated down every one of a person's rows -- and for a few people those
    rows do not agree.

    race and Hispanic origin are one column per source that asked: race1_2000, race1_2010, race1_acs
    and hisp_2000, hisp_2010, hisp_acs -- the 2000 and 2010 censuses, and the ACS in the year
    race_acs_yr says. A person has nothing from a census taken before they were born, or from an ACS
    that never reached them, and the sources need not agree with each other: people answer the
    question differently years apart. There is no "the" race in the bank to read.

    So this is where the choice gets made, once. Every module and analysis downstream would otherwise
    make it separately, probably differently, and probably without noticing it was making one.

    Enforcing is not assuming. The output is one row per person by construction. Where a person's
    recordings disagree, resolve= says which of their own values wins, {trait}_varied marks them and
    {trait}_recorded says which recording it came from -- for race and hisp, which census or ACS
    year. What the module will not do is invent a value: every trait it writes is one that person's
    own rows actually hold.

Options (arguments on this module's line in a metafile)
    traits             which to pull, any of TRAITS: "gender", "race", "hisp" (required)
    resolve            which of a person's recordings wins when they disagree (default "most_common"):
                         "most_common"  the value the most recordings carry; a tie goes to the earliest
                         "first"        the earliest recording
                         "latest"       the most recent recording
                       A recording is a tax year for gender and a census or ACS year for race and hisp,
                       so resolve="latest" means the last year the bank saw them for gender and the
                       latest of the 2010 census and their ACS for race
    sample_frame       the people covered (None: everyone in the databank)

Sample
    One row per person in the frame this line's sample_frame= names, or everyone in the databank when
    it names none. A person the bank holds but has no value for keeps their row, with an empty trait:
    the output is the people covered, not the people known.

Columns
    pik
    {trait}            one value, or empty where nothing was recorded for that person
    {trait}_varied     true where their recordings held more than one value, so resolve= had to pick
    {trait}_recorded   which recording the value came from: a census or ACS year for race and hisp,
                       a tax year for gender. Empty where the trait is

    Each value is text, written exactly as the databank holds it: this module picks between a person's
    recordings and never recodes them. The synthetic databank (generators/generate_data.py) codes
    gender "female" / "male", race "white" / "black" / "asian" / "other" and hisp "Y" / "N"; the real
    databank's codes may differ, so look at a debug run's values before writing a comparison on them
    (generate female = gender == "female").

Validation checks
    Only what something upstream of this module could break -- which, since every trait comes straight
    out of the databank, is the databank's own shape.
    - one row per person, and exactly the people covered.
    - every value is one that person's own rows hold, and a person whose rows hold nothing is left
      empty rather than filled from somewhere.
    - {trait}_varied is set exactly where their recordings hold more than one value, and
      {trait}_recorded is a recording that actually holds the value written beside it.
    Which of several values resolve= should pick is this file's own rule, so
    tests/test_demographics.py checks that; no check here can see the difference, because every
    candidate is the person's own.

Output
    the file named by output (output/examples/all_modules/demographics.parquet in the metafile): one row per person, to
    merge onto any panel on pik alone
'''
from pathlib import Path

import polars as pl

from utilities import (GENDER, HISP, PIK, RACE, RECORDED, as_bank, check_choice, databank_pull, in_sample,
                       read_sample, sample_cohorts, save)

# ======== settings
# each trait, and the databank columns it is recorded in: {column: when it was recorded}, a year or the
# column holding one. gender is recorded once per tax year, so the recording is the row's yr; race and
# hisp once per source, so the recording is the census the column is named for, or the ACS year in
# race_acs_yr, and every row of a person repeats all of them
TRAITS = {
    "gender": {GENDER: "yr"},
    "race": {column: when for column, when in zip(RACE, RECORDED.values())},
    "hisp": {column: when for column, when in zip(HISP, RECORDED.values())},
}
RESOLVE = ("most_common", "first", "latest")   # the first is the default


def recordings(rows: pl.LazyFrame, trait: str) -> pl.LazyFrame:
    """Everything the databank records for each person about one trait: pik, recorded, value.

    Recordings are made distinct, so a value repeated down thirty rows of the same person is one
    recording of that year or census and not thirty. That is what stops a long-lived person's gender
    outweighing a short-lived one's, and what makes counting them mean the same thing for every trait."""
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
    # what each rule puts first among a person's values (the columns to sort by, and whether each sorts
    # highest first), and which recording it then names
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
    """Every value is one that person's own rows hold, varied says whether there was more than one,
    and recorded is a recording that holds the value written beside it. Which of several the rule
    picks is tests/test_demographics.py'."""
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
        # the recording named must be one that holds that value, not merely one the person has
        named = out.select(PIK, pl.col(trait).alias("value"), pl.col(source).alias("recorded")).drop_nulls("value")
        assert named.join(held[trait], on=[PIK, "value", "recorded"], how="anti").height == 0, \
            f"{trait}: {source} names a recording that does not hold that value"


def validate(out: pl.DataFrame, people: pl.DataFrame, held: dict[str, pl.DataFrame], traits: list[str]):
    """The checks something upstream could break (see the module's docstring)."""
    assert not out.select(PIK).is_duplicated().any(), "more than one row for a person"
    assert out.select(PIK).sort(PIK).equals(people.select(PIK).sort(PIK)), \
        "the rows are not the people covered"
    check_values(out, held, traits)


def summarize(out: pl.DataFrame, traits: list[str]) -> dict[str, int]:
    """Row counts worth eyeballing after a run, computed in one pass."""
    counts = [pl.len().alias("people")]
    for trait in traits:
        counts.append(pl.col(trait).is_not_null().sum().alias(f"{trait}_known"))
        counts.append(pl.col(f"{trait}_varied").sum().alias(f"{trait}_varied"))
    return out.select(*counts).row(0, named=True)


# ======== metafile interface

DEMO = {"prefer": pl.any_horizontal(pl.col("^.+_varied$")), "databank_columns": [GENDER, *RACE, *HISP]}


def run(output: Path, traits: list[str], resolve: str = RESOLVE[0],
        sample_frame: Path | None = None, bank: pl.LazyFrame | None = None) -> pl.DataFrame:
    """The traits that belong to a person rather than to a person-year, one row each."""
    if not traits or not set(traits) <= set(TRAITS):
        raise ValueError(f"traits must be some of {list(TRAITS)}, not {traits!r}")
    check_choice("resolve", resolve, RESOLVE)
    traits = [trait for trait in TRAITS if trait in traits]  # a fixed order, whatever order they came in

    sample = read_sample(sample_frame)
    # each trait's columns, and the columns saying when they were recorded that the pull does not already carry
    columns = [column for trait in traits for column in TRAITS[trait]]
    columns += sorted({when for trait in traits for when in TRAITS[trait].values()
                       if isinstance(when, str) and when != "yr"})
    # only the frame's cohorts' files are opened. bank=: rows handed in instead, used as they are
    bank = databank_pull({"yob": sample_cohorts(sample)}, columns) if bank is None else as_bank(bank)
    rows = in_sample(bank, sample)
    # the people covered (whether or not anything is known of them) and each trait's recordings, in one
    # streaming pass: the person-year rows are never held, only what is left once a value repeated
    # down them counts once
    people, *found = pl.collect_all([rows.select(PIK).unique(), *[recordings(rows, trait) for trait in traits]],
                                    engine="streaming")
    held = dict(zip(traits, found))

    out = people
    for trait in traits:
        out = out.join(settle(held[trait], trait, resolve), on=PIK, how="left")
    # a person nothing was recorded for leaves no row to join, so their flag comes back null
    out = out.with_columns(pl.col("^.+_varied$").fill_null(False)).sort(PIK)

    validate(out, people, held, traits)
    save(out, output, summarize(out, traits))
    return out


if __name__ == "__main__":
    raise SystemExit("run this module from a metafile: code/build/metafile.py, or one in templates/examples/")

# copied from oi-build (master zip of 2026-12-11, no commit hash): code/build/modules/income.py
'''
income

Objective
    Measure adjusted gross income (AGI) for each person in the sample, either over a range of
    calendar years or over a range of ages. AGI is taken from the person's own tax record for
    that year: a record in tax year t is income for t, with no shift and nothing carried between
    years. Every person in the sample gets a row for every year in the range, so a year with no
    AGI is a labelled null rather than a missing row.

    percentile=True additionally ranks that income within cohort: the same task, one step further,
    so it is an option here rather than a second module that reads this one's output. The rank is
    taken over the whole birth cohort, which reaches wider than the sample frame whenever the frame
    is a subset of it -- a percentile means nothing against an arbitrary handful -- and the output is
    then cut back to the frame. It is the one thing here that takes who it covers from the bank rather
    than from the frame.

Options (arguments on this module's line in a metafile)
    years=[FIRST, LAST]     calendar years to measure, inclusive, or
    ages=[FIRST, LAST]      ages to measure, inclusive (one of the two is required)
    topcode                 ceiling on AGI, a level in real_dollars dollars, converted into each
                            row's own year before it is applied; None for no ceiling
    real_dollars            adjust AGI to this year's dollars with the BLS CPI-U, in an extra
                            adjgross_real column; None to leave it in the dollars of its own year.
                            Required when topcode is set
    percentile              also rank each row's income within cohort x year, as income_percentile
                            (0 to 1), over the whole cohort rather than the frame alone; a missing
                            AGI ranks as 0. False for income alone
    average_ages            the ages to also write one row per person over, holding their mean
                            income across them, or
    average_years           the calendar years to average over instead (at most one of the two).
                            Either takes a range for a span, range(31, 38), or a list for exactly
                            those values, [30, 35, 40] -- unlike ages= and years= above, which are
                            still [FIRST, LAST]. With percentile, that mean is ranked within cohort
    people_output           where those person rows go; required when averaging
    fill_from_wages         where the bank has no AGI for a person-year, use the household's W-2 wages
                            instead -- their own plus their spouse's, each counted as 0 where the bank
                            has none, so a non-filing spouse still gets the household's. False to leave
                            those rows as no_agi
    bank                    a pre-pulled databank_pull(...) result, used as-is
                            instead of pulling one; for tests. Trusted, not re-verified: giving it
                            the wrong columns or too narrow a restriction is not caught here

Sample
    Limited to the people in the frame this line's sample_frame= names, which the module reads itself
    (None covers everyone in the databank). Who is covered is read off that frame, which already holds
    pik and yob, rather than worked out of the bank again; a frame with no yob, or no frame at all,
    leaves the bank as the only source. That every pik in a frame is in the databank is
    underlying_data_checks'. percentile= ranks over the cohort and cuts back to the frame after.

Labels
    income_type             observed (an AGI for that person-year), from_wages (fill_from_wages only:
                            no AGI, so the household's wages stand in) or no_agi (neither)

Validation checks
    These test what this module did to the records, not what the records are: a unique pik x year and a
    constant yob within a pik are the databank's, checked once by underlying_data_checks rather than
    again by every module that reads it.
    - every row is inside the requested range, and one row per person-year in range: the join neither
      dropped a year without a record nor duplicated one.
    - a person-year the databank has no income for has none here.
    - every AGI is the databank's for that pik x year -- or, under fill_from_wages, the household's
      wages where it has none -- capped at the ceiling for its own year, with no row above that
      ceiling, and income_type matches.
    - real_dollars: one adjustment factor per year, each matching a fresh adjustment of one dollar
      from that year. That the CPI series covers those years is an input check, not this module's.
    - averaging: every age or year asked for is inside the range measured, one row per person, the
      person rows cover the panel's people, and each mean covers exactly their rows at those ages or
      years, the mean taken again from the panel since a window of the right size on the wrong ages
      covers the right number of rows.
    The percentiles -- midpoint ranks within cohort x year (or cohort, for a mean), over the whole
    cohort, cut back to the frame -- can only be wrong if this file changes, or the pinned oi_tools
    version that ranks them does, so tests/test_income.py checks them against ranks it works out itself.

Output
    the file named by output (output/examples/all_modules/income_by_{year,age}.parquet in the metafile): one row per
    person-year, holding pik, yob, yr, age, adjgross, income_type, adjgross_real and income_percentile.

    Averaging writes a second file, named by people_output (output/examples/all_modules/income_by_person.parquet): one row
    per person, holding mean_income, years_averaged, years_observed (the years averaged that had an
    income: an AGI, or wages standing in for one under fill_from_wages) and, under percentile,
    mean_income_percentile. They are kept apart because they are different grains -- a mean belongs
    to a person, not to each of their years -- and one file holding both repeats the person's figures
    down every row of theirs.

    What mean_income is, exactly:
    - the mean of adjgross_real when real_dollars is set, so it is in real_dollars dollars; of adjgross,
      in each year's own dollars, when it is not
    - taken after topcode, so a capped year counts at the ceiling
    - over every age or year averaged: a no_agi year counts as 0, not left out, so years_averaged is
      the divisor and years_observed says how many of those years had an income
    - null only for a person with no row at any age or year averaged (years_averaged 0)
    mean_income_percentile ranks it within birth cohort (0 to 1), as income_percentile does a year.
'''
from pathlib import Path

import polars as pl
from oi_tools.helpers import inflation_adjust
from oi_tools.stats import weighted_rank

from utilities import (AGI, PIK, SPOUSE_WAGES, WAGES, as_bank, databank_pull, grid, in_sample,
                       read_sample, sample_cohorts, save, window, year_span)

# ======== settings and shared expressions
INCOME_TYPES = ("observed", "from_wages", "no_agi")
REAL = f"{AGI}_real"  # AGI in the dollars of the real_dollars year
DOLLAR = 1.0  # the capped figure is rounded to whole dollars, so ceilings are compared to within one
PERCENTILE, MEAN, MEAN_PERCENTILE = "income_percentile", "mean_income", "mean_income_percentile"
COHORT_YEAR, COHORT = ("yob", "yr"), ("yob",)  # the cell a person is ranked within, per year and on their mean


def real_ceiling(topcode: int, real_dollars: int) -> pl.Expr:
    """The topcode, a level in real_dollars dollars, converted into the dollars of each row's own year."""
    return inflation_adjust(pl.lit(float(topcode)), from_year=real_dollars, to_year="yr")


def household_wages() -> pl.Expr:
    """The household's W-2 wages: the person's own plus their spouse's, each counted as 0 where the bank
    has none -- a person with no W-2 of their own still has the household's if their spouse filed one.
    Null only where neither did, so it stands in for a missing AGI rather than reading as a zero."""
    own, spouse = pl.col(WAGES), pl.col(SPOUSE_WAGES)
    return (pl.when(own.is_null() & spouse.is_null()).then(None)
            .otherwise(own.fill_null(0) + spouse.fill_null(0)))


def measured_income(fill_from_wages: bool) -> pl.Expr:
    """Income for a person-year: AGI, or the household's wages where the bank has no AGI and
    fill_from_wages is set. AGI on a joint return already counts both spouses, so the stand-in does too."""
    return pl.coalesce(pl.col(AGI), household_wages()) if fill_from_wages else pl.col(AGI)


def income_label(income: pl.Expr) -> pl.Expr:
    """Where a row's income came from: observed, from_wages, or no_agi when there was neither."""
    return (pl.when(pl.col(AGI).is_not_null()).then(pl.lit("observed"))
            .when(income.is_not_null()).then(pl.lit("from_wages"))
            .otherwise(pl.lit("no_agi")))


def rank_within(frame: pl.LazyFrame, value: str, group: tuple, name: str) -> pl.LazyFrame:
    """Add name: value's midpoint rank within group, between 0 and 1, ties sharing the mean rank."""
    return (frame.with_columns(weight=pl.lit(1.0))
            .with_columns(weighted_rank(value, "weight", ties="average").over(group).alias(name))
            .drop("weight"))


# ======== validation and summary

def validate(out: pl.DataFrame, rows: pl.DataFrame, records: pl.DataFrame, by: str, first: int, last: int,
             span, topcode: int | None, real_dollars: int | None, fill_from_wages: bool = False):
    """What this module did to the records. What the records themselves are is underlying_data_checks'."""
    assert not out.select(PIK, "yr").is_duplicated().any(), "duplicate rows by pik x year"
    assert (out[by].is_between(first, last) & out["yr"].is_between(*span)).all(), "row outside the range"
    assert out.height == rows.height, "a person-year in range was dropped or duplicated"

    # re-joined here, so a wrong join in run() cannot agree with itself
    # renamed rather than relying on the join's suffix, which only renames the columns that collide
    bank = records.rename({c: f"{c}_bank" for c in (AGI, WAGES, SPOUSE_WAGES) if c in records.columns})
    checked = out.join(bank, on=[PIK, "yr"], how="left")
    # spelled out again, not measured_income's expression, so a changed rule cannot pass itself
    own_agi = pl.col(f"{AGI}_bank")
    expected_income = own_agi
    if fill_from_wages:
        own, spouse = pl.col(f"{WAGES}_bank"), pl.col(f"{SPOUSE_WAGES}_bank")
        expected_income = (pl.when(own_agi.is_not_null()).then(own_agi)
                    .when(own.is_not_null() | spouse.is_not_null())
                    .then(own.fill_null(0) + spouse.fill_null(0)).otherwise(None))
    assert checked.filter(expected_income.is_null()).select(pl.col(AGI).is_null().all()).item(), \
        "a person-year the databank has no income for was given one"
    below = checked
    if topcode is not None:
        # the ceiling is real, the comparison nominal; rounding leaves exactly DOLLAR of slack
        bank_real = inflation_adjust(expected_income, from_year="yr", to_year=real_dollars)
        ceiling = real_ceiling(topcode, real_dollars)
        below = checked.filter(bank_real <= topcode)
        assert checked.select((pl.col(AGI) <= ceiling + DOLLAR).all()).item(), "an AGI is above the ceiling"
        assert checked.filter(bank_real > topcode).select(
            ((pl.col(AGI) - ceiling).abs() <= DOLLAR).all()).item(), "an AGI above the ceiling was not set to it"
    assert below.select(pl.col(AGI).eq_missing(expected_income).all()).item(), "an AGI does not match the databank"
    expected_type = (pl.when(own_agi.is_not_null()).then(pl.lit("observed"))
                     .when(expected_income.is_not_null()).then(pl.lit("from_wages"))
                     .otherwise(pl.lit("no_agi")))
    assert checked.select((pl.col("income_type") == expected_type).all()).item(), "income_type mislabelled"

    if real_dollars:
        # one factor per year, once float noise is rounded away
        factors = (out.filter(pl.col(AGI) != 0)
                   .select("yr", (pl.col(REAL) / pl.col(AGI)).round(9).alias("factor")).unique())
        assert factors.height == factors["yr"].n_unique(), "the adjustment is not one factor per year"

        # against a fresh one-dollar adjustment: the CPI is correct, the wiring is what breaks
        probe = pl.DataFrame({"yr": out["yr"].unique()}).with_columns(
            inflation_adjust(pl.lit(1.0), from_year="yr", to_year=real_dollars).alias("probe"))
        compared = factors.join(probe, on="yr")
        assert compared.select(((pl.col("factor") - pl.col("probe")).abs() < 1e-9).all()).item(), \
            f"AGI was not adjusted from its own year to {real_dollars}"


def validate_people(people: pl.DataFrame, rows: pl.DataFrame, average_by: str, average_over: list[int]):
    """One row per person, each mean covering exactly their rows in the range averaged over; rows is
    the panel."""
    # sets ignore duplicates
    assert people[PIK].n_unique() == people.height, "more than one row for a person"
    assert people.select(PIK).sort(PIK).equals(rows.select(PIK).unique().sort(PIK)), \
        "the person rows are not the people the panel covers"
    # the values, not just that some row matched: a window past the range measured would shorten the mean
    missing = sorted(set(average_over) - set(rows[average_by].unique()))
    assert not missing, f"averaging asked for {average_by} {missing}, outside the range measured"
    in_range = rows.filter(pl.col(average_by).is_in(average_over))
    averaged = people.drop_nulls(MEAN)
    assert averaged.select(PIK).sort(PIK).equals(in_range.select(PIK).unique().sort(PIK)), \
        "a mean is missing, or given to someone with no year in range"
    # a mean over only the years someone filed covers the wrong number of rows
    counted = averaged.join(in_range.group_by(PIK).len(), on=PIK, how="left")
    assert (counted["years_averaged"] == counted["len"]).all(), "the mean does not cover the range averaged over"
    # a window of the right size on the wrong ages covers the right number of rows, so the value is
    # taken again from the panel rather than trusting the count
    value = REAL if REAL in rows.columns else AGI
    fresh = (in_range.with_columns(pl.col(value).fill_null(0))
             .group_by(PIK).agg(pl.col(value).mean().alias("fresh")))
    assert averaged.join(fresh, on=PIK, how="left").select(
        (pl.col(MEAN) - pl.col("fresh")).abs().max() < 1e-6).item(), \
        "a mean is not the mean of that person's rows at the ages or years averaged over"


def summarize(out: pl.DataFrame, topcode: int | None, real_dollars: int | None) -> dict[str, float]:
    """Row counts worth eyeballing after a run, computed in one pass."""
    counts = [
        pl.len().alias("rows"),
        pl.col(PIK).n_unique().alias("people"),
        *[pl.col("income_type").eq(t).sum().alias(t) for t in INCOME_TYPES],
        pl.col(AGI).median().alias("median_agi"),
        (pl.col(AGI) < 0).sum().alias("negative_agi"),
    ]
    if topcode is not None:
        counts.append((pl.col(AGI) >= real_ceiling(topcode, real_dollars) - DOLLAR).sum().alias("at_topcode"))
    if REAL in out.columns:
        counts.append(pl.col(REAL).median().alias(f"median_{REAL}"))
    if PERCENTILE in out.columns:
        counts.append(pl.col(PERCENTILE).mean().alias("mean_percentile"))
    return out.select(counts).row(0, named=True)


def summarize_people(people: pl.DataFrame, percentile: bool) -> dict[str, float]:
    """Row counts worth eyeballing after a run, computed in one pass."""
    counts = [pl.len().alias("people"), pl.col(MEAN).median().alias(f"median_{MEAN}"),
              pl.col("years_averaged").median().alias("median_years_averaged"),
              (pl.col("years_observed") == 0).sum().alias("no_year_observed")]
    if percentile:
        counts.append(pl.col(MEAN_PERCENTILE).mean().alias(f"mean_{MEAN_PERCENTILE}"))
    return people.select(counts).row(0, named=True)


# ======== metafile interface

# The debug demo prefers people with an AGI, and shows the databank's adjgross column.
DEMO = {"prefer": pl.col("income_type") == "observed", "databank_columns": [AGI]}


def run(output: Path, years: list[int] | None = None, ages: list[int] | None = None,
        sample_frame: Path | None = None, topcode: int | None = None, real_dollars: int | None = None,
        percentile: bool = False, average_ages: list[int] | None = None,
        average_years: list[int] | None = None, people_output: Path | None = None,
        fill_from_wages: bool = False, bank: pl.LazyFrame | None = None) -> pl.DataFrame:
    # ======== income per pik per year
    # arguments
    if topcode is not None and not real_dollars:
        raise ValueError("topcode is a level in real_dollars dollars, so real_dollars must be set as well")
    if average_ages is not None and average_years is not None:
        raise ValueError("give at most one of average_ages= or average_years=, each a range for a span "
                         "or a list for exactly those values")
    if (average_ages is not None or average_years is not None) and people_output is None:
        raise ValueError("averaging writes one row per person, so it needs people_output= to write them to")
    average_over = average_years if average_years is not None else average_ages
    average_by = "yr" if average_years is not None else "age"
    # a range becomes the values it spans; a list already is them
    average_over = None if average_over is None else sorted(average_over)

    # the bank, cut to the people and tax years this line needs
    by, first, last = window(years, ages)
    sample = read_sample(sample_frame)
    cohorts = sample_cohorts(sample)  # a frame carrying yob prunes the files read

    # the frame's cohorts are the files read; databank_pull is where a later restriction (sex, race) goes
    measures = [AGI, WAGES, SPOUSE_WAGES] if fill_from_wages else [AGI]
    bank = databank_pull({"yob": cohorts}, measures) if bank is None else as_bank(bank)

    # bounds the tax years read, not who is covered: someone with no record in range still gets rows
    records = bank.select(PIK, "yr", *measures)
    if by == "yr":
        records = records.filter(pl.col("yr").is_between(first, last))
    elif cohorts:
        records = records.filter(pl.col("yr").is_between(min(cohorts) + first, max(cohorts) + last))

    # ranking covers the whole cohort and is cut back to the frame after; otherwise the frame answers it
    if percentile:
        covered = bank.select(PIK, "yob").unique()
    elif sample is not None and "yob" in sample.columns:
        # a csv frame (what a debug run writes) reads yob back as text, and the grid adds ages to it
        covered = sample.lazy().with_columns(pl.col("yob").cast(pl.Int32))  # as scan derives it
    else:
        covered = in_sample(bank.select(PIK, "yob").unique(), sample)

    # one pass for the span, the people, and their records
    span, covered, records = pl.collect_all(
        [year_span(bank), covered, records.join(covered.select(PIK), on=PIK, how="semi")],
        engine="streaming")
    span = span.row(0)

    # one row per person-year
    # clip, not min_horizontal: that ignores nulls, so a missing AGI would become the ceiling
    income = measured_income(fill_from_wages)
    capped = (income if topcode is None else
              income.clip(upper_bound=real_ceiling(topcode, real_dollars)).round(0).cast(pl.Int64))
    rows = grid(covered.lazy(), by, first, last, span).collect()
    out = (rows.lazy().join(records.lazy(), on=[PIK, "yr"], how="left")
           .select(PIK, "yob", "yr", "age", capped.alias(AGI), income_label(income).alias("income_type")))
    if real_dollars:
        out = out.with_columns(inflation_adjust(AGI, from_year="yr", to_year=real_dollars).alias(REAL))
    out = out.sort(PIK, "yr").collect()  # stable row order across runs, as sample_frame does

    # a missing AGI counts as 0 in a rank and a mean, on a copy so the output's own adjgross stays null
    filled = out.lazy().with_columns(pl.col(name).fill_null(0) for name in (AGI, REAL) if name in out.columns)

    # ======== percentile rank within birth cohort
    if percentile:
        # filled is out row for row, so its ranks are taken across as a column rather than joined
        out = out.with_columns(rank_within(filled, AGI, COHORT_YEAR, PERCENTILE).collect()[PERCENTILE])

    # ======== mean income per person
    people = None  # written to its own file: a mean belongs to a person, not to each of their years
    if average_over is not None:
        value = REAL if REAL in out.columns else AGI  # a mean of nominal figures from different years mixes units
        means = (filled.filter(pl.col(average_by).is_in(average_over))
                 .group_by(PIK, "yob").agg(pl.col(value).mean().alias(MEAN),
                                           pl.len().alias("years_averaged"),
                                           (pl.col("income_type") != "no_agi").sum().alias("years_observed")))
        if percentile:  # ranking the mean is percentile's, the mean itself is not
            means = rank_within(means, MEAN, COHORT, MEAN_PERCENTILE)
        # everyone gets a row, so no year in range means a null mean, not a missing person
        people = (out.lazy().select(PIK, "yob").unique()
                  .join(means.drop("yob"), on=PIK, how="left").sort(PIK).collect())

    # ======== check and write
    # the cohort was ranked, so the frame is cut out of it here
    if percentile:
        out, rows = in_sample(out, sample), in_sample(rows, sample)
        if people is not None:
            people = in_sample(people, sample)

    validate(out, rows, records, by, first, last, span, topcode, real_dollars, fill_from_wages)
    if people is not None:
        validate_people(people, out, average_by, average_over)
    save(out, output, summarize(out, topcode, real_dollars))
    if people is not None:
        save(people, people_output, summarize_people(people, percentile))
    return out


if __name__ == "__main__":
    raise SystemExit("run this module from a metafile: code/build/metafile.py, or one in templates/examples/")

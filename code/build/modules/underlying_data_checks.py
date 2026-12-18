# copied from oi-build (master zip of 2026-12-11, no commit hash): code/build/modules/underlying_data_checks.py
'''
underlying_data_checks

Objective
    Check the build's input data against the assumptions the modules rely on, so those modules can take
    their data as given: the databank, and the ACS characteristics files neighborhood_characteristics
    reads. These test the data, not the code: run once per databank rather than on every build.

Databank checks
    The first two and the last cover the sample's people and the parents their rows name; the rest are
    about the claims the sample's rows make.
    - unique on pik x year: each person-year is recorded once, so pik x age is a
      key and a claim cannot be counted twice. For a parent: one filing per tax year, since
      address_histories reads a child's address from the parent's filings.
    - yob is constant within pik: age is computed as year - yob.
    - rows with parent2 but no parent1 are counted, not failed: the linkage module
      handles them by moving parent2 into parent1.
    - no one claims themselves.
    - every parent id is a person (pik) in the databank.
    - parents are born before their children.
    - every address field is digits of its own width (state 2, county 3, tract 6, block 4, zip5 5),
      so it can match the characteristics field of the same name (neighborhood_characteristics).

Characteristics checks (data/neighborhoods, or wherever characteristics points; skipped if absent)
    The ACS releases (acs5_{level}.parquet) and the decennial censuses behind the years before them
    (decennial/dec_{level}.parquet), which are in the same format and get the same checks.
    - one value per geography x release x variable: the module looks a value up by those three.
    - every geography field is digits of its own width (state 2, county 3, tract 6, block group 1),
      the widths the databank writes, so an address can match one field by field.
    - every release is a year the modules know of (1990-2023: the ACS 5-year releases, and the
      decennial years behind characteristics that reach further back).
    - every boundary vintage the characteristics use can be crosswalked onto the pinned one. A file
      may hold several, as the real releases do (2009 on 2000 boundaries, 2010-2019 on 2010, 2020-2021
      on 2020, 2022 on 2022: Connecticut's planning regions); what it may not hold is a vintage there are no weights for, since a tract keeps its number
      across a redrawing and matching it to an address coded on another vintage would be matching
      different areas.
    - every county, tract and block group sits inside the coarser geographies in the other files.

Sample
    The checks cover the sample frame's people and the parents their rows name, whose own rows are
    checked as well as the sample's: the modules read them (a child's address is the parent's), and a
    parent need not be in the sample. Parents are looked up in the whole databank. Anyone neither in
    the sample nor named by it is not checked; with no sample frame, everyone is.

Output
    Prints each check; raises if any fail.
'''
from pathlib import Path

import polars as pl

from utilities import (ACS_LEVELS, BOUNDARY_VINTAGE, GENDER, GEO_WIDTH, HISP, PARENT1, PARENT2, PIK, RACE,
                       RELEASE_YEARS, SOURCE1, SOURCE2, SOURCE_WIDTH, SOURCES, VINTAGE, acs_vintage,
                       as_bank, databank_pull, in_sample, read_sample)


def characteristics_checks(characteristics: Path, crosswalks: Path) -> tuple[dict[str, bool], dict[str, list[str]]]:
    """Check the characteristics files under characteristics, one per level: {check: passed}, {} when
    there are none, and {check: the files that failed it}, so a failure says where to look."""
    seen, checks, failed_in = {}, {}, {}
    for pattern in ("acs5_{level}.parquet", "decennial/dec_{level}.parquet"):  # the ACS releases and the censuses
        for level, fields in ACS_LEVELS.items():
            path = Path(characteristics) / pattern.format(level=level)
            if not path.is_file():
                continue
            long = pl.read_parquet(path)
            seen[level] = pl.concat([seen[level], long.select(fields)]).unique() if level in seen \
                else long.select(fields).unique()
            digits = [pl.col(field).str.contains(rf"^\d{{{GEO_WIDTH[field]}}}$") for field in fields]
            # which boundaries the rows are on: what the file says, or what the year implies
            vintages = (set(long[VINTAGE].drop_nulls().to_list()) if VINTAGE in long.columns else
                        {year if pattern.startswith("decennial") else acs_vintage(year)
                         for year in long["year"].unique().to_list()})
            for name, passed in (
                ("one value per geography x release x variable",
                 not long.select(*fields, "year", "variable").is_duplicated().any()),
                # a file may hold several vintages, as the real releases do; what it may not do is hold
                # one that cannot be brought onto the pinned boundaries
                ("every boundary vintage can be crosswalked onto the pinned one",
                 all(found == BOUNDARY_VINTAGE
                     or (Path(crosswalks) / f"xwalk_{level}_{found}_to_{BOUNDARY_VINTAGE}.parquet").is_file()
                     for found in vintages)),
                ("geography fields are digits of their own width",
                 long.select(pl.all_horizontal(digits).all()).item()),
                ("releases are years the modules know", long["year"].is_in(list(RELEASE_YEARS)).all()),
            ):
                checks[name] = checks.get(name, True) and passed
                if not passed:
                    failed_in.setdefault(name, []).append(pattern.format(level=level))
    # a county sits inside its state, a tract inside its county, a block group inside its tract: the
    # fields a finer level shares with a coarser one must name a geography that level has
    nesting = "finer geographies sit inside coarser ones"
    for finer, coarser in (("county", "state"), ("tract", "county"), ("block_group", "tract")):
        if finer in seen and coarser in seen:
            inside = seen[finer].join(seen[coarser], on=ACS_LEVELS[coarser], how="anti").is_empty()
            checks[nesting] = checks.get(nesting, True) and inside
            if not inside:
                failed_in.setdefault(nesting, []).append(f"{finer} outside {coarser}")
    return checks, failed_in


def run(sample_frame: Path | None = None, bank: pl.LazyFrame | None = None) -> dict[str, bool]:
    """Check the databank for the people the sample frame at sample_frame names (None for everyone)
    and the parents their rows name, the ACS characteristics files beside it, and the crosswalks they
    need. All three are fixed sources, read from utilities.SOURCES: this module checks the build's
    inputs, so where those inputs are is not something a line gets to vary.
    bank: a pre-pulled databank_pull result, used as-is instead of pulling one; for tests, trusted
    and not re-verified."""
    characteristics, crosswalks = SOURCES.acs, SOURCES.crosswalks
    bank = databank_pull({}, [*SOURCE1, *SOURCE2, PARENT1, PARENT2, GENDER, *RACE, *HISP]) if bank is None else as_bank(bank)
    sample = read_sample(sample_frame)
    rows = in_sample(bank, sample)
    # an address field is null, or digits of its documented width ("06", "037", ...), in either source,
    # so it matches the characteristics field of the same name
    fields = [pl.col(column).is_null() | pl.col(column).str.contains(rf"^\d{{{SOURCE_WIDTH[field]}}}$")
              for source in (SOURCE1, SOURCE2) for column, field in zip(source, SOURCE_WIDTH)]
    # The row checks cover the sample's people and the parents their rows name, since the modules read
    # those parents' rows too: address_histories takes a child's address from the parent's filings.
    # Only those people's rows are checked -- the checks read every field of every row, so they are not
    # worked out for the rest of the databank only to be thrown away.
    named = rows.select(PARENT1, PARENT2).unpivot(value_name=PIK).select(PIK).drop_nulls()
    checked = bank if sample is None else bank.join(pl.concat([rows.select(PIK), named]).unique(), on=PIK, how="semi")
    covered = checked.group_by(PIK).agg((pl.len() == pl.col("yr").n_unique()).alias("unique on pik x year"),
                                        (pl.col("yob").n_unique() == 1).alias("yob constant within pik"),
                                        pl.all_horizontal(fields).all().alias("address fields are digits of their own width"),
                                        pl.col("yob").first().alias("parent_yob"),
                                        # counted, not failed: gender is meant to be the same on
                                        # every one of a person's rows and for a few people is not,
                                        # and the censuses need not agree with each other at all.
                                        # demographics settles both with its resolve= rule
                                        (pl.col(GENDER).drop_nulls().n_unique() > 1).alias("gender_varies"),
                                        *[pl.col(column).drop_nulls().n_unique().alias(f"{column}_values")
                                          for column in [*RACE, *HISP]])
    # A parent's yob is looked up across the whole databank, since a parent named may be anyone -- one
    # column, which is cheap; with no frame everyone is covered and it is already worked out
    yob_of = covered if sample is None else bank.group_by(PIK).agg(pl.col("yob").first().alias("parent_yob"))
    parents = (rows.unpivot(index=[PIK, "yob"], on=[PARENT1, PARENT2], value_name="parent").drop_nulls("parent")
               .join(yob_of.select(pl.col(PIK).alias("parent"), "parent_yob"), on="parent", how="left"))

    people, claims, parent2_only, traits = pl.collect_all([
        covered.select(pl.col("unique on pik x year", "yob constant within pik",
                              "address fields are digits of their own width").all()),
        parents.select((pl.col("parent") != pl.col(PIK)).all().alias("no one claims themselves"),
                       pl.col("parent_yob").is_not_null().all().alias("every parent is in the databank"),
                       (pl.col("parent_yob") < pl.col("yob")).all().alias("parents born before children")),
        rows.select((pl.col(PARENT1).is_null() & pl.col(PARENT2).is_not_null()).sum()),
        covered.select(pl.col("gender_varies").sum(),
                       # a census the person's own rows disagree about: a databank error rather than
                       # people answering two censuses differently, which is why it is counted apart
                       pl.any_horizontal(pl.col(f"{column}_values") > 1 for column in [*RACE, *HISP]).sum(),
                       pl.len())], engine="streaming")
    files, failed_in = characteristics_checks(characteristics, crosswalks)
    results = {**people.row(0, named=True), **claims.row(0, named=True), **files}
    for name, passed in results.items():
        where = f" (in {', '.join(failed_in[name])})" if name in failed_in else ""
        print(f"{'ok  ' if passed else 'FAIL'}  {name}{where}")
    print(f"note  {parent2_only.item():,} rows with parent2 but no parent1 (used as parent1 by the linkages)")
    gender_varies, census_disagrees, checked = traits.row(0)
    print(f"note  {gender_varies:,} of {checked:,} people have more than one gender down their rows, "
          f"and {census_disagrees:,} have rows that disagree about what one census said "
          f"(both settled by demographics' resolve=)")
    assert all(results.values()), "the input data failed the checks above"
    return results


if __name__ == "__main__":
    raise SystemExit("run this module from a metafile: code/build/metafile.py, or one in templates/examples/")

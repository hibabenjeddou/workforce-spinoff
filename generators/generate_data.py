from pathlib import Path
import argparse
import random
import sys

import polars as pl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code" / "build"))

from utilities import PARENT1, PARENT2, RECORDED, SCHEMA, SOURCE_WIDTH, dob

DATA_DIR = ROOT / "data" / "raw"

# ======== global settings
SEED = 20260101   # seeded, so every run writes the same bank. Anything drawn per person iterates a
#                   sorted pik list, since polars' unique() promises no order.
# Every column of utilities.SCHEMA is written. The ones the build reads (adjgross, wages, the addresses,
# the claimers, gender, race) are drawn with care below; the rest of the return is drawn to be plausible
# and consistent with the row around it, from its own stream (SEED + 2), so it leaves those be.
N_PEOPLE_PER_COHORT = 100
FIRST_PARENTED_COHORT = 1978
MAX_PARENT_AGE_AT_BIRTH = 55
MIN_PARENT_AGE_AT_BIRTH = 18
PARENT_LINK_DECAY_START_AGE = 16
PARENT1_FILL_RATE_DECAY_PER_YEAR = 0.08
MIN_PARENT1_FILL_RATE = 0.10
LOCATION_SOURCE_MISSING_RATES = {
    "irtf":   {"geo": 0.30, "zip5": 0.20},
    "irmf":   {"geo": 0.45, "zip5": 0.32},
}
LOCATION_PERSON_MISSING_SD = 0.12
LOCATION_YEAR_MISSING_SD = 0.08
# Traits of the person, carried on every one of their rows, and shaped the way the real bank shapes them:
#   gender  one column, meant to hold the same value down all of a person's rows
#   race    race1 and race2 (a second race), and hisp (Hispanic origin), once per source that asked:
#           the 2000 census, the 2010 census and, for some, an ACS year (race_acs_yr). A person has
#           nothing from a census taken before they were born, and the sources do not have to agree
#           with each other -- people answer the question differently years apart, which is the
#           whole reason demographics has a resolve= rule
RACES = ["white", "black", "asian", "other"]
RACE_SHARES = [0.68, 0.17, 0.09, 0.06]
SECOND_RACE_RATE = 0.03           # answers giving a second race
HISP_RATE = 0.19                  # people of Hispanic origin
RACE_MISSING_RATE = 0.05          # a source that recorded nothing for someone it asked
RACE_CHANGES_RATE = 0.08          # people answering a later source's race differently from an earlier one
HISP_CHANGES_RATE = 0.04          # and the Hispanic origin question
RACE_EDIT_RATE = 0.04             # answers the Census Bureau edited
ACS_RATE = 0.35                   # people an ACS reached, in a year between 2005 and 2023
ACS_YEARS = (2005, 2023)
GENDERS = ["female", "male"]
GENDER_SHARES = [0.508, 0.492]
GENDER_MISSING_RATE = 0.02        # people the bank has no gender for at all
GENDER_VARIES_RATE = 0.01         # people whose rows do not agree, which demographics has to settle
# where and when: deaths, citizenship and place of birth, all drawn once per person
DEATH_COHORTS_BEFORE = 1940       # only people born before this die within the bank's years
DEATH_RATE = 0.6                  # of them, the share who do, at an age from DEATH_AGES
DEATH_AGES = (60, 100)
FOREIGN_BORN_RATE = 0.14          # born abroad: pobfin
CITIZEN_RATE_FOREIGN = 0.5        # of the foreign born, the share who are citizens; the rest are aliens
BIRTH_CITIES = {"06": ["LOS ANGELES", "SAN FRANCISCO", "FRESNO"], "12": ["MIAMI", "TAMPA"],
                "17": ["CHICAGO", "PEORIA"], "36": ["NEW YORK", "BUFFALO"], "48": ["HOUSTON", "SAN ANTONIO"],
                "13": ["ATLANTA"], "26": ["DETROIT"], "39": ["CLEVELAND", "COLUMBUS"], "42": ["PHILADELPHIA"]}
# Where people live. The counties and tracts are real: every tract is a 2020 Census tract, the geography
# the databank codes addresses on (utilities.BOUNDARY_VINTAGE). The published Opportunity Atlas is on
# 2010 tracts, and the build crosswalks it onto these, so it can run on the real Atlas as well as the
# synthetic one. Three came from a 2010 tract that was redrawn: 06/075/013401 and 013402 are 2010's
# 013400 split in two (the split generate_crosswalk_data.py models), 12/086/000507 is most of 2010's
# 000501, and 48/201/980200 is 2010's 210100 renumbered, whose mobility estimate the Atlas suppresses.
# Blocks and ZIP codes are only plausible.
LOCATION_CATALOG = [
    {
        "state": "06",
        "county": "037",
        "tracts": ["101110", "603801", "533401", "115403"],
        "blocks": ["1000", "1001", "2000", "3001", "4002"],
        "zip5s": ["90001", "90011", "90210", "91331"],
    },
    {
        "state": "06",
        "county": "075",
        "tracts": ["011700", "025200", "013401", "013402"],
        "blocks": ["1000", "1002", "2001", "3000", "4001"],
        "zip5s": ["94102", "94110", "94122", "94133"],
    },
    {
        "state": "12",
        "county": "086",
        "tracts": ["000507", "001903", "010608", "015700"],
        "blocks": ["1000", "1003", "2000", "3002", "4000"],
        "zip5s": ["33125", "33139", "33156", "33186"],
    },
    {
        "state": "17",
        "county": "031",
        "tracts": ["010100", "061100", "150800", "839100"],
        "blocks": ["1001", "1002", "2002", "3001", "4000"],
        "zip5s": ["60614", "60622", "60637", "60657"],
    },
    {
        "state": "36",
        "county": "061",
        "tracts": ["002201", "007400", "021100", "012700"],
        "blocks": ["1000", "1004", "2001", "3003", "4002"],
        "zip5s": ["10001", "10011", "10027", "10032"],
    },
    {
        "state": "36",
        "county": "047",
        "tracts": ["000900", "029800", "050300", "092800"],
        "blocks": ["1001", "1005", "2000", "3000", "4004"],
        "zip5s": ["11201", "11215", "11226", "11235"],
    },
    {
        "state": "48",
        "county": "029",
        "tracts": ["110100", "150501", "171923", "181302"],
        "blocks": ["1000", "1002", "2003", "3001", "4001"],
        "zip5s": ["78201", "78212", "78230", "78258"],
    },
    {
        "state": "48",
        "county": "201",
        "tracts": ["980200", "313300", "411100", "333600"],
        "blocks": ["1003", "1004", "2000", "3002", "4000"],
        "zip5s": ["77002", "77005", "77024", "77077"],
    },
]
AGI_MIN_AGE = 17
AGI_BASE_MEAN = 35_000
AGI_AGE_SLOPE = 1_500
AGI_SD_FRACTION = 0.45
AGI_NEGATIVE_RATE = 0.02
AGI_NEGATIVE_MEAN = -5_000
AGI_NEGATIVE_SD = 3_000
# W-2 wages, beside AGI. Wages are drawn for adult rows whether or not the row has an AGI, which is the
# point: income can then fall back on them where AGI is missing. Spouse wages need a spouse, so each
# person marries at an age or not at all, and carries spouse wages from that year on.
WAGE_SHARE_OF_AGI = 0.78          # wages as a share of AGI for someone who has both
WAGE_SHARE_SD = 0.15
WAGE_MISSING_RATE = 0.12          # adult rows with no W-2 at all: self-employed, or no earnings
MARRIED_RATE = 0.58               # people who marry at some point
MARRIED_FIRST_AGE, MARRIED_LAST_AGE = 22, 45
SPOUSE_WAGE_SHARE = 0.72          # the spouse's wages as a share of this person's
SPOUSE_WAGE_SHARE_SD = 0.35
SPOUSE_WAGE_MISSING_RATE = 0.18   # a married row whose spouse has no W-2
SPOUSE_AGE_GAP_SD = 3             # a spouse is someone in the bank born about this close to the person
# the rest of the return, on rows that have an adjgross (a 1040 was filed)
JOINT_RATE = 0.9                  # married filers filing jointly (fil_stat 2) rather than apart (3)
SCHEDULE_RATES = {"schd_a": 0.30, "schd_c": 0.12, "schd_d": 0.20, "schd_e": 0.10, "schd_f": 0.015}
SCHD_SE_GIVEN_C = 0.85            # a schedule C filer who also files schedule SE
EITC_AGI_LIMIT = 55_000           # children count for the EIC/EITC below this adjgross
SOC_SEC_AGE = 62
FICA_WAGE_BASE = 168_600
DEFERRED_RATE, DEFERRED_SHARE = 0.4, 0.06   # W-2 earners deferring compensation, and how much
MULTI_ADDRESS_RATE = 0.05         # information returns reporting more than one address
# information returns other than the W-2, on adult rows: flag_1099_ssa, _int and _div follow the
# amounts above; these are drawn on their own
FLAG_RATES = {"flag_1099_misc": 0.08, "flag_1099_s": 0.01, "flag_1099_g": 0.06}
RETIREMENT_FLAG_AGE, RETIREMENT_FLAG_RATE = 55, 0.30   # flag_1099_r
MORTGAGE_FLAG_AGE, MORTGAGE_FLAG_RATE = 30, 0.25       # flag_1098

def define_year_ranges():
    tax_years = [*range(1969,1995,5), 1995, *range(1999,2025,1)]
    cohorts = [*range(1900,2018,1)]
    kid_cohorts = [*range(FIRST_PARENTED_COHORT,2018,1)]

    return tax_years, cohorts, kid_cohorts


def create_subfolders(parent_path: Path, folder_names: list[int]):
    for folder_name in folder_names:
        (parent_path / str(folder_name)).mkdir(parents=True, exist_ok=True)

# ======== create pik x yr for each birth cohort
def create_spine(cohorts: list[int], tax_years: list[int]) -> dict[int, pl.DataFrame]:
    '''
    for each cohort:
        1) create a list of 100 ids. 
        these should be strings of length 9 that only have numeric characters. 
        the ids should be unique across all cohorts, not just within a given cohort

        2) create a data frame with a pik column and a yr column.
        for each pik, create a row for each tax_year. this should result in a 100*len(tax_years) length dataframe

        3) create a column called yob that is equal to the value of cohort

    create and return a dictionary such that each of these dataframes is stored with the cohort as the key
    '''
    cohort_dfs = {}

    for cohort_index, cohort in enumerate(cohorts):
        # Offset IDs by cohort index so they are unique across all cohorts.
        ids = [
            f"{cohort_index * N_PEOPLE_PER_COHORT + id_index:09d}"
            for id_index in range(N_PEOPLE_PER_COHORT)
        ]

        # Cross join gives one row per pik-year pair.
        cohort_dfs[cohort] = (
            pl.DataFrame({"pik": ids})
            .join(pl.DataFrame({"yr": tax_years}), how="cross")
            .with_columns(pl.lit(cohort).alias("yob"))
            .filter(pl.col('yr')>= pl.col('yob'))
        )

    return cohort_dfs

def birth_and_death(yob: int) -> dict:
    """A birth date, and for some of the oldest cohorts a death date, as the bank stores dates."""
    traits = {**dob(yob), "dobmm": random.randint(1, 12), "dobdd": random.randint(1, 28)}
    died = (yob + random.randint(*DEATH_AGES)
            if yob < DEATH_COHORTS_BEFORE and random.random() < DEATH_RATE else None)
    died = died if died is not None and died <= 2024 else None
    traits |= ({"dodcc": died // 100, "dodyy": died % 100, "dodmm": random.randint(1, 12),
                "doddd": random.randint(1, 28)} if died else dict.fromkeys(["dodcc", "dodyy", "dodmm", "doddd"]))
    return traits | {"died": died}


def birthplace() -> dict:
    """Where a person was born, and whether they are a citizen: the foreign born may not be."""
    abroad = random.random() < FOREIGN_BORN_RATE
    citizen = not abroad or random.random() < CITIZEN_RATE_FOREIGN
    state = None if abroad else random.choice(sorted(BIRTH_CITIES))
    return {"citizen": "Y" if citizen else "N", "alien": int(not citizen), "pobfin": abroad,
            "pobst": state, "pobcity": random.choice(BIRTH_CITIES[state]) if state else None}


def race_answers(yob: int) -> dict:
    """race1, race2 and hisp as each source recorded them, with its edit flags, and imp_re.

    A census taken before they were born has nothing for them, which is the main reason a race column
    is empty. Otherwise each source mostly repeats the last one and sometimes does not: that is what a
    person answering the question differently years apart looks like in a file. imp_re is one race and
    ethnicity code for the person, imputed (imp_re_edit 1) where no source recorded one."""
    reached = random.random() < ACS_RATE and yob <= ACS_YEARS[1]
    asked = {"2000": 2000, "2010": 2010, "acs": random.randint(max(yob, ACS_YEARS[0]), ACS_YEARS[1]) if reached else None}
    assert asked.keys() == RECORDED.keys(), "the sources drawn are not the ones utilities.RECORDED names"
    race = random.choices(RACES, weights=RACE_SHARES)[0]
    second = random.choice([r for r in RACES if r != race]) if random.random() < SECOND_RACE_RATE else None
    hisp = "Y" if random.random() < HISP_RATE else "N"
    traits, latest = {"race_acs_yr": asked["acs"]}, None
    for source, year in asked.items():
        recorded = year is not None and year >= yob and random.random() >= RACE_MISSING_RATE
        if recorded:  # answered, perhaps differently from last time
            if random.random() < RACE_CHANGES_RATE:
                race = random.choice([r for r in RACES if r != race])
            if random.random() < HISP_CHANGES_RATE:
                hisp = "N" if hisp == "Y" else "Y"
            latest = (race, hisp)
        edited = [random.random() < RACE_EDIT_RATE for _ in range(2)]
        traits |= {f"race1_{source}": race if recorded else None,
                   f"race2_{source}": second if recorded and second != race else None,
                   f"hisp_{source}": hisp if recorded else None,
                   f"race_edit_{source}": int(edited[0]) if recorded else None,
                   f"hisp_edit_{source}": (edited[1] if source == "2010" else int(edited[1])) if recorded else None}
    imputed = latest is None
    race, hisp = latest or (random.choices(RACES, weights=RACE_SHARES)[0], hisp)
    code = 3 if hisp == "Y" else {"white": 1, "black": 2, "asian": 4, "other": 5}[race]
    return traits | {"imp_re": code, "imp_re_edit": int(imputed)}


def generate_traits(df: pl.DataFrame) -> pl.DataFrame:
    """The person's own columns -- birth and death, birthplace and citizenship, gender, race and
    Hispanic origin -- drawn per person and carried down all of their rows. A person who died has no
    rows after the year they died.

    Drawn per person is the point: these are traits of the person, so the bank is meant to repeat them
    on every row. GENDER_VARIES_RATE breaks that for gender for a few people, because the real bank
    does too and demographics is what settles it."""
    columns, keep = {}, []
    for (pik,), rows in df.group_by("pik", maintain_order=True):
        yob = rows["yob"][0]
        traits = birth_and_death(yob)
        died = traits.pop("died")
        traits |= birthplace()
        traits["gender"] = (None if random.random() < GENDER_MISSING_RATE
                            else random.choices(GENDERS, weights=GENDER_SHARES)[0])
        traits |= race_answers(yob)
        other = next(g for g in GENDERS if g != traits["gender"]) if traits["gender"] else None
        varies = other is not None and random.random() < GENDER_VARIES_RATE
        for year in rows["yr"]:
            keep.append(died is None or year <= died)
            for name, value in traits.items():
                if name == "gender" and varies and random.random() < 0.4:
                    value = other                        # this row says the other one
                columns.setdefault(name, []).append(value)
    return (df.with_columns(pl.Series(name, values, dtype=SCHEMA[name]) for name, values in columns.items())
            .filter(pl.Series(keep)))


# ======= create parent linkages

def nearest_available_cohort(parent_cohort: int, candidate_parents: dict[int,list[str]]) -> int:
        return min(candidate_parents, key=lambda available: abs(available - parent_cohort))

def draw_parent_id(kid_cohort:int, candidate_parents: dict[int,list[str]], excluded_ids: set[str] | None = None) -> str | None:
    parent_age = round(random.gauss(30, 5))
    parent_cohort = nearest_available_cohort(kid_cohort - parent_age, candidate_parents)

    # Try the drawn cohort first, then nearby cohorts if all ids are excluded.
    for cohort in sorted(candidate_parents, key=lambda available: abs(available - parent_cohort)):
        possible_ids = [
            parent_id
            for parent_id in candidate_parents[cohort]
            if excluded_ids is None or parent_id not in excluded_ids
        ]
        if possible_ids:
            return random.choice(possible_ids)

    return None

def parent1_fill_probability(age: int) -> float:
    if age < PARENT_LINK_DECAY_START_AGE:
        return 1.0

    return max(
        MIN_PARENT1_FILL_RATE,
        1.0 - PARENT1_FILL_RATE_DECAY_PER_YEAR * (age - PARENT_LINK_DECAY_START_AGE + 1),
    )

def generate_parents(kid_cohort_df: pl.DataFrame, cohort_dfs: dict[int, pl.DataFrame]) -> pl.DataFrame:
    '''
    Attach each person in a 1978+ birth cohort to one or two parents from
    earlier cohorts. Parent links are generated once per child id, then joined
    back to every tax-year row for that child.
    '''
    parent2_rate = 0.80
    kid_cohort = kid_cohort_df.select("yob").unique().item()

    # Cache unique ids by cohort for uniform parent draws. Only earlier cohorts
    # with plausible ages at the child's birth are eligible.
    # candidate parent ids
    candidate_parents = {
        cohort: sorted(df.select("pik").unique().get_column("pik").to_list())
        for cohort, df in cohort_dfs.items()
        if MIN_PARENT_AGE_AT_BIRTH <= kid_cohort - cohort <= MAX_PARENT_AGE_AT_BIRTH
    }
    cohorts = sorted(candidate_parents)

    if not cohorts:
        raise ValueError(f"No eligible parent cohorts found for child cohort {kid_cohort}")

    

    child_ids = sorted(kid_cohort_df.select("pik").unique().get_column("pik").to_list())
    child_to_parent1 = {child_id: draw_parent_id(kid_cohort,candidate_parents) for child_id in child_ids}
    two_parent_child_ids = set(random.sample(child_ids, round(len(child_ids) * parent2_rate)))
    parent1_to_parent2 = {}

    # iterate over each row and attach parent2, ensuring that parent 2 != parent1
    parent_rows = []
    for child_id in child_ids:
        parent1_id = child_to_parent1[child_id]
        parent2_id = None

        if child_id in two_parent_child_ids and parent1_id is not None:
            parent2_id = parent1_to_parent2.setdefault(
                parent1_id,
                draw_parent_id(kid_cohort, candidate_parents, excluded_ids={parent1_id}),
            )

        parent_rows.append(
            {
                "pik": child_id,
                PARENT1: parent1_id,
                PARENT2: parent2_id,
            }
        )

    result = kid_cohort_df.join(pl.DataFrame(parent_rows), on="pik", how="left")

    parent1_ids = []
    parent2_ids = []
    for row in result.to_dicts():
        is_parent1_filled = random.random() < parent1_fill_probability(row["yr"] - row["yob"])
        parent1_ids.append(row[PARENT1] if is_parent1_filled else None)
        parent2_ids.append(row[PARENT2] if is_parent1_filled else None)

    result = result.with_columns(
        pl.Series(PARENT1, parent1_ids, dtype=pl.Utf8),
        pl.Series(PARENT2, parent2_ids, dtype=pl.Utf8),
    )

    # Check that repeated parent1 ids never imply multiple parent2 ids.
    parent_pair_counts = (
        result.drop_nulls([PARENT1, PARENT2])
        .group_by(PARENT1)
        .agg(pl.col(PARENT2).n_unique().alias("n_parent2_ids"))
    )
    assert (
        parent_pair_counts.is_empty()
        or parent_pair_counts.select(pl.col("n_parent2_ids").max()).item() <= 1
    )

    return result


# ======= Define location variables
'''
given a df with columns yob, pik, yr- randomly draw values for
mafid, block, tract, zip5, zip_plus4, county, state for irtf (the 1040) and irmf (information returns).
irtf should be more populated than irmf
missing rate should be about 30% per year, and missingness across years within perosn should be correlated

if state is missing, so should county block tract and mafid
but not necessarily zip5- zip5 should be closer to 20% missing, and zip_plus4 goes with it

state  should be drawn from FIPS codes, and county/block/tract should align with real census definitions / distributions
same for zip5
'''
GEO_FIELDS = ["mafid", *[field for field in SOURCE_WIDTH if field not in ("zip5", "mafid")]]  # missing together, with state
ZIP_FIELDS = ["zip5", "zip_plus4"]


def draw_person_missing_rate(target_rate: float) -> float:
    return min(
        0.95,
        max(
            0.05,
            random.gauss(target_rate, LOCATION_PERSON_MISSING_SD)
            )
    )


def is_missing(person_rate: float) -> bool:
    return (
        random.random() <
        min(
            0.95,
            max(
                0.05,
                random.gauss(person_rate, LOCATION_YEAR_MISSING_SD)
            )
        )
    )


def draw_location() -> dict[str, str]:
    location = random.choice(LOCATION_CATALOG)
    return {
        "state": location["state"],
        "county": location["county"],
        "tract": random.choice(location["tracts"]),
        "block": random.choice(location["blocks"]),
        "zip5": random.choice(location["zip5s"]),
        "mafid": f"{random.randrange(10**9):09d}",       # the housing unit in the Census Bureau's address file
        "zip_plus4": f"{random.randrange(10**4):04d}",
    }


def generate_locations(df: pl.DataFrame) -> pl.DataFrame:
    '''
    Add source-specific mafid/state/county/tract/block/zip5/zip_plus4 columns. mafid, county, tract,
    and block are populated only when state is present; zip5 and zip_plus4 are missing
    independently at a lower rate.
    '''
    # For each person, draw a true location and a propensity of having missing location
    person_profiles = {}
    for person_id in sorted(df.select("pik").unique().get_column("pik").to_list()):
        person_profiles[person_id] = {
            source: {
                "location": draw_location(),
                "geo_missing_rate": draw_person_missing_rate(missing_rates["geo"]),
                "zip5_missing_rate": draw_person_missing_rate(missing_rates["zip5"]),
            }
            for source, missing_rates in LOCATION_SOURCE_MISSING_RATES.items()
        }

    # set location rows to be true location vs missing location depending on person level missing rate
    location_rows = []
    for row in df.select(["pik", "yr"]).sort(["pik", "yr"]).to_dicts():
        location_row = {"pik": row["pik"], "yr": row["yr"]}

        for source in LOCATION_SOURCE_MISSING_RATES:
            profile = person_profiles[row["pik"]][source]
            location = profile["location"]
            is_geo_missing = is_missing(profile["geo_missing_rate"])
            is_zip5_missing = is_missing(profile["zip5_missing_rate"])

            for field in GEO_FIELDS:
                location_row[f"{source}_{field}"] = (
                    None if is_geo_missing else location[field]
                )

            for field in ZIP_FIELDS:
                location_row[f"{source}_{field}"] = (
                    None if is_zip5_missing else location[field]
                )

        location_rows.append(location_row)

    return df.join(pl.DataFrame(location_rows), on=["pik", "yr"], how="left")


# ======= Define income variables
def generate_agi(df: pl.DataFrame) -> pl.DataFrame:
    '''
    Add adjusted gross income (adjgross) for adult person-year rows. AGI is generated for
    participants older than 16 and set missing when irtf geography is missing.
    '''
    agi_values = []
    for row in df.select(["yob", "yr", "irtf_state"]).to_dicts():
        age = row["yr"] - row["yob"]
        is_irtf_geo_missing = row["irtf_state"] is None

        if age < AGI_MIN_AGE or is_irtf_geo_missing:
            agi_values.append(None)
            continue

        if random.random() < AGI_NEGATIVE_RATE:
            agi = min(-1, round(random.gauss(AGI_NEGATIVE_MEAN, AGI_NEGATIVE_SD)))
        else:
            expected_agi = AGI_BASE_MEAN + AGI_AGE_SLOPE * (age - AGI_MIN_AGE)
            agi = max(0, round(random.gauss(expected_agi, expected_agi * AGI_SD_FRACTION)))
        agi_values.append(agi)

    return df.with_columns(pl.Series("adjgross", agi_values, dtype=pl.Int64))


def generate_wages(df: pl.DataFrame, rng: random.Random) -> pl.DataFrame:
    '''
    Add W-2 wages and spouse wages. Wages are drawn for every adult row, with or without an AGI, so a
    row can carry wages where adjgross is null. Where both exist, wages are a share of AGI. Spouse wages
    start at the age the person marries, which is drawn once per person rather than per row; married
    marks those rows, for the spouse's columns drawn later, and is not written.

    Own and spouse wages are drawn apart, so a person with no W-2 of their own can still have a spouse
    who filed one. That row is the reason income's fill_from_wages adds the two together.

    rng is passed in rather than made here, since this is called once per cohort and each needs its own
    draws. It is its own stream (SEED + 1), so changing the wages leaves adjgross, locations and parents be.
    '''
    married_from = {pik: (rng.randint(MARRIED_FIRST_AGE, MARRIED_LAST_AGE)
                          if rng.random() < MARRIED_RATE else None)
                    for pik in sorted(df["pik"].unique().to_list())}

    wages, spouse, marriages = [], [], []
    for row in df.select(["pik", "yob", "yr", "adjgross"]).to_dicts():
        age = row["yr"] - row["yob"]
        since = married_from[row["pik"]]
        married = since is not None and age >= since
        marriages.append(married)
        if age < AGI_MIN_AGE:
            wages.append(None)
            spouse.append(None)
            continue
        agi = row["adjgross"]
        if agi is not None and agi > 0:
            earned = max(0, round(agi * rng.gauss(WAGE_SHARE_OF_AGI, WAGE_SHARE_SD)))
        else:  # no AGI to anchor to, so wages come from the age profile on their own
            expected = AGI_BASE_MEAN + AGI_AGE_SLOPE * (age - AGI_MIN_AGE)
            earned = max(0, round(rng.gauss(expected * WAGE_SHARE_OF_AGI, expected * AGI_SD_FRACTION)))
        wages.append(None if rng.random() < WAGE_MISSING_RATE else earned)

        # scaled off what this person earned, not off the W-2 kept for them: a spouse's wages do not
        # vanish because the person's own were not observed
        spouse.append(None if not married or rng.random() < SPOUSE_WAGE_MISSING_RATE
                      else max(0, round(earned * rng.gauss(SPOUSE_WAGE_SHARE, SPOUSE_WAGE_SHARE_SD))))

    return df.with_columns(pl.Series("wages", wages, dtype=pl.Int64),
                           pl.Series("wages_spouse", spouse, dtype=pl.Int64),
                           pl.Series("married", marriages, dtype=pl.Boolean))


# ======= the rest of the return: the spouse, the 1040's other lines, the W-2s and the information returns
SPOUSE_COPIED = ["dobcc", "dobyy", "dobmm", "dobdd", "dodcc", "dodyy", "dodmm", "doddd",
                 "gender", "citizen", "alien", "pobfin", "pobst", "pobcity"]  # each written as {column}_spouse
IRMF = [f"irmf_{field}" for field in [*GEO_FIELDS, *ZIP_FIELDS]]


def people_table(cohort_dfs: dict[int, pl.DataFrame]) -> dict[str, dict]:
    """Each person's own columns that a spouse's are copied from, by pik."""
    people = pl.concat([df.group_by("pik", maintain_order=True).agg(pl.col("yob", *SPOUSE_COPIED).first())
                        for df in cohort_dfs.values()])
    return {row["pik"]: row for row in people.to_dicts()}


def draw_spouses(people: dict[str, dict], rng: random.Random) -> dict[str, str]:
    """A spouse for everyone, used in the years they are married: someone else in the bank born about
    SPOUSE_AGE_GAP_SD years either side of them. Not made mutual -- it is a stand-in, not a household."""
    by_cohort = {}
    for pik in sorted(people):
        by_cohort.setdefault(people[pik]["yob"], []).append(pik)
    spouses = {}
    for pik in sorted(people):
        wanted = people[pik]["yob"] + round(rng.gauss(0, SPOUSE_AGE_GAP_SD))
        cohort = nearest_available_cohort(wanted, by_cohort)
        spouses[pik] = rng.choice([other for other in by_cohort[cohort] if other != pik] or by_cohort[cohort])
    return spouses


def count_claims(cohort_dfs: dict[int, pl.DataFrame]) -> pl.DataFrame:
    """For each adult and year, how many children name them as a claimer, and how many of those are under 9."""
    claims = pl.concat([df.select("yr", "yob", PARENT1, PARENT2) for df in cohort_dfs.values() if PARENT1 in df.columns])
    return (claims.unpivot(index=["yr", "yob"], on=[PARENT1, PARENT2], value_name="pik").drop_nulls("pik")
            .group_by("pik", "yr").agg(pl.len().alias("claimed"),
                                       (pl.col("yr") - pl.col("yob") < 9).sum().alias("claimed_under_9")))


def dependent_switch(df: pl.DataFrame) -> pl.DataFrame:
    """dep_switch: a claimed child whose primary claimer is not the one who last claimed them."""
    if PARENT1 not in df.columns:
        return df.with_columns(pl.lit(None, pl.Boolean).alias("dep_switch"))
    before = pl.col(PARENT1).forward_fill().shift(1).over("pik", order_by="yr")
    return df.with_columns(pl.when(pl.col(PARENT1).is_not_null())
                           .then(before.is_not_null() & (pl.col(PARENT1) != before)).alias("dep_switch"))


def w2s(wages: int | None, rng: random.Random) -> tuple[int | None, int | None]:
    """How many W-2s make up wages, and the largest one."""
    if wages is None:
        return None, None
    count = rng.choices([1, 2, 3], weights=[0.70, 0.22, 0.08])[0]
    return count, wages if count == 1 else round(wages * rng.uniform(0.5, 0.95))


def return_lines(row: dict, spouse: str | None, rng: random.Random) -> dict:
    """The 1040's lines beyond adjgross, for a row that filed one: who is on it, the filing status,
    children, the other income it reports and its schedules."""
    age, agi, claimed = row["yr"] - row["yob"], row["adjgross"], row["claimed"]
    joint = spouse is not None and rng.random() < JOINT_RATE
    pik_p, pik_s = sorted((row["pik"], spouse)) if joint else (row["pik"], None)
    eligible = min(claimed, 3) if agi < EITC_AGI_LIMIT else 0
    schedules = {name: rng.random() < rate for name, rate in SCHEDULE_RATES.items()}
    return {
        "pik_p": pik_p, "pik_s": pik_s,
        "fil_stat": 2 if joint else 3 if spouse else 4 if claimed else 1,
        "children_home": claimed, "children_away": int(claimed > 0 and rng.random() < 0.05),
        "children_9": row["claimed_under_9"], "children_eic": eligible, "children_eitc": eligible,
        "wage_sal": min(2**32 - 1, (row["wages"] or 0) + ((row["wages_spouse"] or 0) if joint else 0)),
        "soc_sec": max(0, round(rng.gauss(19_000, 6_000))) if age >= SOC_SEC_AGE else 0,
        "epftloss": round(rng.uniform(10, 500), 2) if rng.random() < 0.01 else 0.0,
        "txdivamt": round(rng.lognormvariate(7, 1.5), 2) if rng.random() < 0.25 else 0.0,
        "txexint": round(rng.lognormvariate(6, 1.5)) if rng.random() < 0.03 else 0,
        "txintamt": round(rng.lognormvariate(5, 1.5), 2) if rng.random() < 0.45 else 0.0,
        **schedules, "schd_se": schedules["schd_c"] and rng.random() < SCHD_SE_GIVEN_C,
        "adjgross_spouse": max(0, round(agi * rng.gauss(SPOUSE_WAGE_SHARE, SPOUSE_WAGE_SHARE_SD))) if spouse else None,
    }


def information_returns(row: dict, filed: dict, employers: dict, rng: random.Random) -> dict:
    """The W-2s behind wages and wages_spouse, and the flags for the other information returns."""
    age, wages = row["yr"] - row["yob"], row["wages"]
    adult = age >= AGI_MIN_AGE
    count, largest = w2s(wages, rng)
    count_spouse, largest_spouse = w2s(row["wages_spouse"], rng)
    if wages is not None and (row["pik"] not in employers or rng.random() < 0.1):  # changes job now and then
        employers[row["pik"]] = f"{rng.randrange(10**9):09d}"
    return {
        "w2_form_count": count, "wages_max": largest,
        "w2_form_count_spouse": count_spouse, "wages_max_spouse": largest_spouse,
        "payer_tin_w2_max": employers[row["pik"]] if wages is not None else None,
        "fica_wages": None if wages is None else min(wages, FICA_WAGE_BASE),
        "dfrd_cmp": None if wages is None else round(wages * DEFERRED_SHARE) if rng.random() < DEFERRED_RATE else 0,
        "flag_w2": wages is not None,
        "flag_1099_ssa": age >= SOC_SEC_AGE and rng.random() < 0.95,
        "flag_1099_int": filed["txintamt"] > 0 if filed else adult and rng.random() < 0.2,
        "flag_1099_div": filed["txdivamt"] > 0 if filed else adult and rng.random() < 0.1,
        **{name: adult and rng.random() < rate for name, rate in FLAG_RATES.items()},
        "flag_1099_r": age >= RETIREMENT_FLAG_AGE and rng.random() < RETIREMENT_FLAG_RATE,
        "flag_1098": age >= MORTGAGE_FLAG_AGE and rng.random() < MORTGAGE_FLAG_RATE,
    }


def generate_returns(df: pl.DataFrame, people: dict, spouses: dict, claims: pl.DataFrame,
                     rng: random.Random) -> pl.DataFrame:
    '''
    Add the rest of the schema: the spouse (pik_spouse and their own columns, in the years married),
    the 1040's other lines on rows with an adjgross, the W-2s behind the wages, the information-return
    flags, dep_switch, and irmf's multiple-address flag and the spouse's irmf address.

    rng is its own stream (SEED + 2), so none of this moves the columns the build reads.
    '''
    df = dependent_switch(df).join(claims, on=["pik", "yr"], how="left").with_columns(
        pl.col("claimed", "claimed_under_9").fill_null(0))
    employers, columns = {}, {}
    for row in df.select("pik", "yob", "yr", "adjgross", "wages", "wages_spouse", "married", "claimed",
                         "claimed_under_9", *IRMF).to_dicts():
        spouse = spouses[row["pik"]] if row["married"] else None
        theirs = people[spouse] if spouse else {}
        filed = return_lines(row, spouse, rng) if row["adjgross"] is not None else {}
        values = {
            "pik_spouse": spouse,
            **{f"{column}_spouse": theirs.get(column) for column in SPOUSE_COPIED},
            **{name: filed.get(name) for name in FILED},
            **information_returns(row, filed, employers, rng),
            "irmf_multi_adrs": None if row["irmf_state"] is None else rng.random() < MULTI_ADDRESS_RATE,
            **{f"{column}_spouse": row[column] if spouse else None for column in IRMF},
        }
        for name, value in values.items():
            columns.setdefault(name, []).append(value)
    return df.with_columns(pl.Series(name, values, dtype=SCHEMA[name]) for name, values in columns.items())


FILED = ["pik_p", "pik_s", "fil_stat", "children_home", "children_away", "children_9", "children_eic",
         "children_eitc", "wage_sal", "soc_sec", "epftloss", "txdivamt", "txexint", "txintamt",
         *SCHEDULE_RATES, "schd_se", "adjgross_spouse"]  # what return_lines writes; null on rows with no 1040


def as_schema(df: pl.DataFrame) -> pl.DataFrame:
    """df as the bank holds it: SCHEMA's columns, types and order, and nothing else."""
    missing = [pl.lit(None).alias(name) for name in SCHEMA if name not in df.columns]
    return df.with_columns(missing).select(list(SCHEMA)).cast(SCHEMA)


# ======= Main function to create and save datasets
def main(data_dir: Path = DATA_DIR):
    random.seed(SEED)
    tax_years, cohorts, kid_cohorts = define_year_ranges()

    create_subfolders(data_dir / "stacked", tax_years)
    create_subfolders(data_dir / "partitioned", cohorts)
    create_subfolders(data_dir / "parents", kid_cohorts)

    cohort_dfs = create_spine(cohorts, tax_years)

    # attach the invariant traits for all cohorts, before the columns that vary by year
    cohort_dfs = {
        cohort: generate_traits(cohort_df)
        for cohort, cohort_df in cohort_dfs.items()
    }

    # attach location for all cohorts
    cohort_dfs = {
        cohort: generate_locations(cohort_df)
        for cohort, cohort_df in cohort_dfs.items()
    }

    # attach income for all cohorts
    cohort_dfs = {
        cohort: generate_agi(cohort_df)
        for cohort, cohort_df in cohort_dfs.items()
    }

    # attach wages after AGI, since they are drawn around it
    wage_rng = random.Random(SEED + 1)   # its own stream, as generate_decennial_data does
    cohort_dfs = {
        cohort: generate_wages(cohort_df, wage_rng)
        for cohort, cohort_df in cohort_dfs.items()
    }

    # attach parents only for kid cohorts
    cohort_dfs = {
        cohort: generate_parents(cohort_df, cohort_dfs)
        if cohort in kid_cohorts
        else cohort_df
        for cohort, cohort_df in cohort_dfs.items()

    }

    # and the rest of the return, which needs everyone's traits and claims first
    return_rng = random.Random(SEED + 2)
    people = people_table(cohort_dfs)
    spouses = draw_spouses(people, return_rng)
    claims = count_claims(cohort_dfs)
    cohort_dfs = {
        cohort: as_schema(generate_returns(cohort_df, people, spouses, claims, return_rng))
        for cohort, cohort_df in cohort_dfs.items()
    }

    # save files by cohort
    for cohort, cohort_df in cohort_dfs.items():
        for tax_year in tax_years:
            if tax_year >= cohort:
                (
                    cohort_df
                    .filter(pl.col('yr') == tax_year)
                    .write_parquet(data_dir / "partitioned" / str(cohort) / f"db_cohort{cohort}_taxyear{tax_year}.parquet")
                )

    # save files by tax year
    for tax_year in tax_years:
        (
            pl.concat(
                [cohort_df.filter(pl.col("yr") == tax_year) for cohort_df in cohort_dfs.values()]
            )
            .write_parquet(data_dir / "stacked" / str(tax_year) / f"db_taxyear{tax_year}.parquet")
        )

    # save parents by cohort of kid
    for cohort in kid_cohorts:
        parent_ids = pl.concat(
            [cohort_dfs[cohort].select(pl.col(PARENT1).unique().alias('parent')),
             cohort_dfs[cohort].select(pl.col(PARENT2).unique().alias('parent'))]
        ).select('parent').to_series()

        (
            pl.concat(
                [cohort_dfs[parent_cohort].filter(pl.col("pik").is_in(parent_ids.implode())) for parent_cohort in cohorts]
            )
            .write_parquet(data_dir / "parents" / str(cohort) / f"db_parents{cohort}.parquet")
        )

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate the synthetic databank.")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR, help="Databank output directory")
    main(parser.parse_args().data_dir)

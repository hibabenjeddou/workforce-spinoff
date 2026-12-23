# started from generators/generate_data.py, the oi-build databank generator; the participants are planted in it
'''
The synthetic databank: a general population with the List 2 participants among them, each treated participant's
wages carrying their site's RCT effect from event year 1. Choices 22, 40, 43-45, 59-61.
Writes data/raw/partitioned/{cohort}/, data/raw/stacked/{yr}/, and data/raw/parents/{cohort}/ when FAMILY is on.
Run after make_participants.py: python code/build/synthetic_db/make_databank.py
'''
import random
import shutil
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))     # code/build
from cpi import factor
from db_schema import YEARS
from filepaths import DATA_DIR, PARTICIPANTS
from synthetic_db.effects import EFFECT_DOLLARS, EFFECTS
from utilities import FIRST_PARENTED_COHORT, PARENT1, PARENT2, RECORDED, SCHEMA, SOURCE_WIDTH, dob
from wages import WAGES_END, WAGES_START

# ======== SETTINGS
SEED = 20261220                   # choice 43: streams SEED (traits, addresses, AGI), SEED + 1 (wages), SEED + 2 (the rest)
BACKGROUND_PER_COHORT = 100       # choice 22: background people in each birth cohort
BACKGROUND_FIRST = 90_000         # choice 59: their pik numbers start here, above every participant's
FAMILY = False                    # choice 60: parents, spouses and claiming; off until the kids step
COHORTS = range(1900, 2018)       # choice 12: the birth cohorts the bank holds
FACTOR = {yr: factor(EFFECT_DOLLARS, yr) for yr in range(WAGES_START, WAGES_END + 1)}   # choice 40

# the generator's draws (choice 43)
MAX_PARENT_AGE_AT_BIRTH = 55
MIN_PARENT_AGE_AT_BIRTH = 18
PARENT_LINK_DECAY_START_AGE = 16
PARENT1_FILL_RATE_DECAY_PER_YEAR = 0.08
MIN_PARENT1_FILL_RATE = 0.10
LOCATION_SOURCE_MISSING_RATES = {"irtf": {"geo": 0.30, "zip5": 0.20}, "irmf": {"geo": 0.45, "zip5": 0.32}}
LOCATION_PERSON_MISSING_SD = 0.12
LOCATION_YEAR_MISSING_SD = 0.08
# race and Hispanic origin once per source that asked (2000 census, 2010 census, an ACS year); sources may disagree
RACES = ["white", "black", "asian", "other"]
RACE_SHARES = [0.68, 0.17, 0.09, 0.06]
SECOND_RACE_RATE = 0.03
HISP_RATE = 0.19
RACE_MISSING_RATE = 0.05          # a source that asked and recorded nothing
RACE_CHANGES_RATE = 0.08          # a later source's race differs from an earlier one
HISP_CHANGES_RATE = 0.04
RACE_EDIT_RATE = 0.04             # answers the Census Bureau edited
ACS_RATE = 0.35
ACS_YEARS = (2005, 2023)
GENDERS = ["female", "male"]
GENDER_SHARES = [0.508, 0.492]
GENDER_MISSING_RATE = 0.02
GENDER_VARIES_RATE = 0.01         # people whose rows disagree on gender
DEATH_COHORTS_BEFORE = 1940       # only people born before this die within the bank's years
DEATH_RATE = 0.6
DEATH_AGES = (60, 100)
FOREIGN_BORN_RATE = 0.14
CITIZEN_RATE_FOREIGN = 0.5
BIRTH_CITIES = {"06": ["LOS ANGELES", "SAN FRANCISCO", "FRESNO"], "12": ["MIAMI", "TAMPA"],
                "17": ["CHICAGO", "PEORIA"], "36": ["NEW YORK", "BUFFALO"], "48": ["HOUSTON", "SAN ANTONIO"],
                "13": ["ATLANTA"], "26": ["DETROIT"], "39": ["CLEVELAND", "COLUMBUS"], "42": ["PHILADELPHIA"]}
# real counties and 2020 Census tracts; blocks and ZIP codes only plausible
LOCATION_CATALOG = [
    {"state": "06", "county": "037", "tracts": ["101110", "603801", "533401", "115403"],
     "blocks": ["1000", "1001", "2000", "3001", "4002"], "zip5s": ["90001", "90011", "90210", "91331"]},
    {"state": "06", "county": "075", "tracts": ["011700", "025200", "013401", "013402"],
     "blocks": ["1000", "1002", "2001", "3000", "4001"], "zip5s": ["94102", "94110", "94122", "94133"]},
    {"state": "12", "county": "086", "tracts": ["000507", "001903", "010608", "015700"],
     "blocks": ["1000", "1003", "2000", "3002", "4000"], "zip5s": ["33125", "33139", "33156", "33186"]},
    {"state": "17", "county": "031", "tracts": ["010100", "061100", "150800", "839100"],
     "blocks": ["1001", "1002", "2002", "3001", "4000"], "zip5s": ["60614", "60622", "60637", "60657"]},
    {"state": "36", "county": "061", "tracts": ["002201", "007400", "021100", "012700"],
     "blocks": ["1000", "1004", "2001", "3003", "4002"], "zip5s": ["10001", "10011", "10027", "10032"]},
    {"state": "36", "county": "047", "tracts": ["000900", "029800", "050300", "092800"],
     "blocks": ["1001", "1005", "2000", "3000", "4004"], "zip5s": ["11201", "11215", "11226", "11235"]},
    {"state": "48", "county": "029", "tracts": ["110100", "150501", "171923", "181302"],
     "blocks": ["1000", "1002", "2003", "3001", "4001"], "zip5s": ["78201", "78212", "78230", "78258"]},
    {"state": "48", "county": "201", "tracts": ["980200", "313300", "411100", "333600"],
     "blocks": ["1003", "1004", "2000", "3002", "4000"], "zip5s": ["77002", "77005", "77024", "77077"]},
]
AGI_MIN_AGE = 17
AGI_BASE_MEAN = 35_000
AGI_AGE_SLOPE = 1_500
AGI_SD_FRACTION = 0.45
AGI_NEGATIVE_RATE = 0.02
AGI_NEGATIVE_MEAN = -5_000
AGI_NEGATIVE_SD = 3_000
WAGE_SHARE_OF_AGI = 0.78
WAGE_SHARE_SD = 0.15
WAGE_MISSING_RATE = 0.12          # adult rows with no W-2
MARRIED_RATE = 0.58
MARRIED_FIRST_AGE, MARRIED_LAST_AGE = 22, 45
SPOUSE_WAGE_SHARE = 0.72          # of this person's wages
SPOUSE_WAGE_SHARE_SD = 0.35
SPOUSE_WAGE_MISSING_RATE = 0.18
SPOUSE_AGE_GAP_SD = 3
JOINT_RATE = 0.9                  # married filers filing jointly
SCHEDULE_RATES = {"schd_a": 0.30, "schd_c": 0.12, "schd_d": 0.20, "schd_e": 0.10, "schd_f": 0.015}
SCHD_SE_GIVEN_C = 0.85
EITC_AGI_LIMIT = 55_000
SOC_SEC_AGE = 62
FICA_WAGE_BASE = 168_600
DEFERRED_RATE, DEFERRED_SHARE = 0.4, 0.06
MULTI_ADDRESS_RATE = 0.05
FLAG_RATES = {"flag_1099_misc": 0.08, "flag_1099_s": 0.01, "flag_1099_g": 0.06}
RETIREMENT_FLAG_AGE, RETIREMENT_FLAG_RATE = 55, 0.30   # flag_1099_r
MORTGAGE_FLAG_AGE, MORTGAGE_FLAG_RATE = 30, 0.25       # flag_1098


# ======== step 1, the spine: pik x yr from birth on, background people then participants, per cohort
def create_spine(people: pl.DataFrame) -> dict[int, pl.DataFrame]:
    cohort_dfs = {}
    for cohort in COHORTS:
        piks = [f"{cohort}{BACKGROUND_FIRST + i:05d}" for i in range(BACKGROUND_PER_COHORT)]
        piks += people.filter(pl.col("birth_year") == cohort)["pik"].to_list()
        cohort_dfs[cohort] = (pl.DataFrame({"pik": piks}).join(pl.DataFrame({"yr": YEARS}), how="cross")
                              .with_columns(pl.lit(cohort).alias("yob")).filter(pl.col("yr") >= pl.col("yob")))
    return cohort_dfs


def birth_and_death(yob: int, alive_in: int | None) -> dict:
    """Birth date, and a death date for some of the oldest; a participant is alive in alive_in (choice 61)."""
    traits = {**dob(yob), "dobmm": random.randint(1, 12), "dobdd": random.randint(1, 28)}
    died = (yob + random.randint(*DEATH_AGES)
            if yob < DEATH_COHORTS_BEFORE and random.random() < DEATH_RATE else None)
    died = died if died is not None and died <= YEARS[-1] and (alive_in is None or died > alive_in) else None
    traits |= ({"dodcc": died // 100, "dodyy": died % 100, "dodmm": random.randint(1, 12),
                "doddd": random.randint(1, 28)} if died else dict.fromkeys(["dodcc", "dodyy", "dodmm", "doddd"]))
    return traits | {"died": died}


def birthplace() -> dict:
    abroad = random.random() < FOREIGN_BORN_RATE
    citizen = not abroad or random.random() < CITIZEN_RATE_FOREIGN
    state = None if abroad else random.choice(sorted(BIRTH_CITIES))
    return {"citizen": "Y" if citizen else "N", "alien": int(not citizen), "pobfin": abroad,
            "pobst": state, "pobcity": random.choice(BIRTH_CITIES[state]) if state else None}


def race_answers(yob: int) -> dict:
    """race1, race2 and hisp per source with edit flags; imp_re imputed (imp_re_edit 1) where no source recorded."""
    reached = random.random() < ACS_RATE and yob <= ACS_YEARS[1]
    asked = {"2000": 2000, "2010": 2010, "acs": random.randint(max(yob, ACS_YEARS[0]), ACS_YEARS[1]) if reached else None}
    assert asked.keys() == RECORDED.keys(), "the sources drawn are not the ones utilities.RECORDED names"
    race = random.choices(RACES, weights=RACE_SHARES)[0]
    second = random.choice([r for r in RACES if r != race]) if random.random() < SECOND_RACE_RATE else None
    hisp = "Y" if random.random() < HISP_RATE else "N"
    traits, latest = {"race_acs_yr": asked["acs"]}, None
    for source, year in asked.items():
        recorded = year is not None and year >= yob and random.random() >= RACE_MISSING_RATE
        if recorded:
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


def generate_traits(df: pl.DataFrame, enrolled: dict[str, int]) -> pl.DataFrame:
    """Birth, death, birthplace, gender, race and Hispanic origin, drawn per person and repeated on their rows; no rows
    after death."""
    columns, keep = {}, []
    for (pik,), rows in df.group_by("pik", maintain_order=True):
        yob = rows["yob"][0]
        traits = birth_and_death(yob, enrolled.get(pik))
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
                    value = other
                columns.setdefault(name, []).append(value)
    return (df.with_columns(pl.Series(name, values, dtype=SCHEMA[name]) for name, values in columns.items())
            .filter(pl.Series(keep)))


# ======== parents (FAMILY)
def nearest_available_cohort(parent_cohort: int, candidate_parents: dict[int, list[str]]) -> int:
    return min(candidate_parents, key=lambda available: abs(available - parent_cohort))


def draw_parent_id(kid_cohort: int, candidate_parents: dict[int, list[str]], excluded_ids: set[str] | None = None):
    parent_cohort = nearest_available_cohort(kid_cohort - round(random.gauss(30, 5)), candidate_parents)
    for cohort in sorted(candidate_parents, key=lambda available: abs(available - parent_cohort)):
        possible = [p for p in candidate_parents[cohort] if excluded_ids is None or p not in excluded_ids]
        if possible:
            return random.choice(possible)
    return None


def parent1_fill_probability(age: int) -> float:
    if age < PARENT_LINK_DECAY_START_AGE:
        return 1.0
    return max(MIN_PARENT1_FILL_RATE, 1.0 - PARENT1_FILL_RATE_DECAY_PER_YEAR * (age - PARENT_LINK_DECAY_START_AGE + 1))


def generate_parents(kid_cohort_df: pl.DataFrame, cohort_dfs: dict[int, pl.DataFrame]) -> pl.DataFrame:
    """One or two parents per child from earlier cohorts, drawn once per child and joined to every row."""
    parent2_rate = 0.80
    kid_cohort = kid_cohort_df.select("yob").unique().item()
    candidate_parents = {cohort: sorted(df.select("pik").unique().get_column("pik").to_list())
                         for cohort, df in cohort_dfs.items()
                         if MIN_PARENT_AGE_AT_BIRTH <= kid_cohort - cohort <= MAX_PARENT_AGE_AT_BIRTH}
    if not candidate_parents:
        raise ValueError(f"No eligible parent cohorts found for child cohort {kid_cohort}")
    child_ids = sorted(kid_cohort_df.select("pik").unique().get_column("pik").to_list())
    child_to_parent1 = {child_id: draw_parent_id(kid_cohort, candidate_parents) for child_id in child_ids}
    two_parent_child_ids = set(random.sample(child_ids, round(len(child_ids) * parent2_rate)))
    parent1_to_parent2, parent_rows = {}, []
    for child_id in child_ids:
        parent1_id, parent2_id = child_to_parent1[child_id], None
        if child_id in two_parent_child_ids and parent1_id is not None:
            parent2_id = parent1_to_parent2.setdefault(
                parent1_id, draw_parent_id(kid_cohort, candidate_parents, excluded_ids={parent1_id}))
        parent_rows.append({"pik": child_id, PARENT1: parent1_id, PARENT2: parent2_id})
    result = kid_cohort_df.join(pl.DataFrame(parent_rows), on="pik", how="left", maintain_order="left")

    parent1_ids, parent2_ids = [], []
    for row in result.to_dicts():
        filled = random.random() < parent1_fill_probability(row["yr"] - row["yob"])
        parent1_ids.append(row[PARENT1] if filled else None)
        parent2_ids.append(row[PARENT2] if filled else None)
    result = result.with_columns(pl.Series(PARENT1, parent1_ids, dtype=pl.Utf8),
                                 pl.Series(PARENT2, parent2_ids, dtype=pl.Utf8))
    pairs = result.drop_nulls([PARENT1, PARENT2]).group_by(PARENT1).agg(pl.col(PARENT2).n_unique().alias("n"))
    assert pairs.is_empty() or pairs["n"].max() <= 1, "a parent1 has more than one parent2"
    return result


# ======== addresses, per source (irtf the 1040, irmf information returns); geography missing together with state
GEO_FIELDS = ["mafid", *[field for field in SOURCE_WIDTH if field not in ("zip5", "mafid")]]
ZIP_FIELDS = ["zip5", "zip_plus4"]


def draw_person_missing_rate(target_rate: float) -> float:
    return min(0.95, max(0.05, random.gauss(target_rate, LOCATION_PERSON_MISSING_SD)))


def is_missing(person_rate: float) -> bool:
    return random.random() < min(0.95, max(0.05, random.gauss(person_rate, LOCATION_YEAR_MISSING_SD)))


def draw_location() -> dict[str, str]:
    location = random.choice(LOCATION_CATALOG)
    return {"state": location["state"], "county": location["county"], "tract": random.choice(location["tracts"]),
            "block": random.choice(location["blocks"]), "zip5": random.choice(location["zip5s"]),
            "mafid": f"{random.randrange(10**9):09d}", "zip_plus4": f"{random.randrange(10**4):04d}"}


def generate_locations(df: pl.DataFrame) -> pl.DataFrame:
    """One true address per person and source; each year it is missing at a person-level rate."""
    profiles = {pik: {source: {"location": draw_location(),
                               "geo_missing_rate": draw_person_missing_rate(rates["geo"]),
                               "zip5_missing_rate": draw_person_missing_rate(rates["zip5"])}
                      for source, rates in LOCATION_SOURCE_MISSING_RATES.items()}
                for pik in sorted(df.select("pik").unique().get_column("pik").to_list())}
    location_rows = []
    for row in df.select(["pik", "yr"]).sort(["pik", "yr"]).to_dicts():
        location_row = {"pik": row["pik"], "yr": row["yr"]}
        for source in LOCATION_SOURCE_MISSING_RATES:
            profile = profiles[row["pik"]][source]
            geo_missing = is_missing(profile["geo_missing_rate"])
            zip5_missing = is_missing(profile["zip5_missing_rate"])
            for field in GEO_FIELDS:
                location_row[f"{source}_{field}"] = None if geo_missing else profile["location"][field]
            for field in ZIP_FIELDS:
                location_row[f"{source}_{field}"] = None if zip5_missing else profile["location"][field]
        location_rows.append(location_row)
    return df.join(pl.DataFrame(location_rows), on=["pik", "yr"], how="left", maintain_order="left")


# ======== income
def generate_agi(df: pl.DataFrame) -> pl.DataFrame:
    """adjgross for adult rows with an irtf address."""
    agi_values = []
    for row in df.select(["yob", "yr", "irtf_state"]).to_dicts():
        age = row["yr"] - row["yob"]
        if age < AGI_MIN_AGE or row["irtf_state"] is None:
            agi_values.append(None)
        elif random.random() < AGI_NEGATIVE_RATE:
            agi_values.append(min(-1, round(random.gauss(AGI_NEGATIVE_MEAN, AGI_NEGATIVE_SD))))
        else:
            expected = AGI_BASE_MEAN + AGI_AGE_SLOPE * (age - AGI_MIN_AGE)
            agi_values.append(max(0, round(random.gauss(expected, expected * AGI_SD_FRACTION))))
    return df.with_columns(pl.Series("adjgross", agi_values, dtype=pl.Int64))


def generate_wages(df: pl.DataFrame, rng: random.Random) -> pl.DataFrame:
    """W-2 wages on adult rows in the wages years (a share of AGI where there is one), and spouse wages from the age
    a person marries; married is kept for the spouse columns drawn later."""
    married_from = {pik: (rng.randint(MARRIED_FIRST_AGE, MARRIED_LAST_AGE)
                          if FAMILY and rng.random() < MARRIED_RATE else None)
                    for pik in sorted(df["pik"].unique().to_list())}
    wages, spouse, marriages = [], [], []
    for row in df.select(["pik", "yob", "yr", "adjgross"]).to_dicts():
        age = row["yr"] - row["yob"]
        since = married_from[row["pik"]]
        married = since is not None and age >= since
        marriages.append(married)
        if age < AGI_MIN_AGE or not WAGES_START <= row["yr"] <= WAGES_END:
            wages.append(None)
            spouse.append(None)
            continue
        agi = row["adjgross"]
        if agi is not None and agi > 0:
            earned = max(0, round(agi * rng.gauss(WAGE_SHARE_OF_AGI, WAGE_SHARE_SD)))
        else:
            expected = AGI_BASE_MEAN + AGI_AGE_SLOPE * (age - AGI_MIN_AGE)
            earned = max(0, round(rng.gauss(expected * WAGE_SHARE_OF_AGI, expected * AGI_SD_FRACTION)))
        wages.append(None if rng.random() < WAGE_MISSING_RATE else earned)
        spouse.append(None if not married or rng.random() < SPOUSE_WAGE_MISSING_RATE
                      else max(0, round(earned * rng.gauss(SPOUSE_WAGE_SHARE, SPOUSE_WAGE_SHARE_SD))))
    return df.with_columns(pl.Series("wages", wages, dtype=pl.Int64),
                           pl.Series("wages_spouse", spouse, dtype=pl.Int64),
                           pl.Series("married", marriages, dtype=pl.Boolean))


# ======== the rest of the return: the spouse, the 1040's other lines, the W-2s and the information returns
SPOUSE_COPIED = ["dobcc", "dobyy", "dobmm", "dobdd", "dodcc", "dodyy", "dodmm", "doddd",
                 "gender", "citizen", "alien", "pobfin", "pobst", "pobcity"]  # each written as {column}_spouse
IRMF = [f"irmf_{field}" for field in [*GEO_FIELDS, *ZIP_FIELDS]]


def people_table(cohort_dfs: dict[int, pl.DataFrame]) -> dict[str, dict]:
    people = pl.concat([df.group_by("pik", maintain_order=True).agg(pl.col("yob", *SPOUSE_COPIED).first())
                        for df in cohort_dfs.values()])
    return {row["pik"]: row for row in people.to_dicts()}


def draw_spouses(people: dict[str, dict], rng: random.Random) -> dict[str, str]:
    """A spouse for everyone, born about SPOUSE_AGE_GAP_SD years either side; not mutual."""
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
    """Per adult and year: children claiming them, and how many are under 9."""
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
    """The 1040's lines beyond adjgross, for a row that filed one."""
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
    """The W-2s behind wages and wages_spouse, and the other information-return flags."""
    age, wages = row["yr"] - row["yob"], row["wages"]
    adult = age >= AGI_MIN_AGE
    count, largest = w2s(wages, rng)
    count_spouse, largest_spouse = w2s(row["wages_spouse"], rng)
    if wages is not None and (row["pik"] not in employers or rng.random() < 0.1):  # a job change now and then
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
    """The rest of the schema: spouse columns in married years, the 1040's other lines, W-2s, information-return
    flags, dep_switch and irmf's multiple-address flag."""
    df = dependent_switch(df).join(claims, on=["pik", "yr"], how="left", maintain_order="left").with_columns(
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
    missing = [pl.lit(None).alias(name) for name in SCHEMA if name not in df.columns]
    return df.with_columns(missing).select(list(SCHEMA)).cast(SCHEMA)


# ======== step 2, the planting (choices 40, 44)
def plant(df: pl.DataFrame, treated: pl.DataFrame) -> pl.DataFrame:
    """Each treated participant's effect (pik, enroll_year, effect) added to their W-2 from event year 1."""
    in_effect = (pl.col("yr") - pl.col("enroll_year") >= 1) & pl.col("wages").is_not_null()
    added = (pl.col("effect") * pl.col("yr").replace_strict(FACTOR, default=None)).round().cast(pl.Int64)
    return (df.join(treated, on="pik", how="left", maintain_order="left")
            .with_columns(pl.when(in_effect).then((pl.col("wages") + added).clip(lower_bound=0))
                          .otherwise(pl.col("wages")).alias("wages"))
            .drop("enroll_year", "effect"))


# ======== the bank, written as the databank is laid out
def main(data_dir: Path = DATA_DIR, effects: dict = EFFECTS):
    random.seed(SEED)
    people = pl.read_parquet(PARTICIPANTS).sort("pik")
    unpriced = set(people.select("program", "site").unique().iter_rows()) - set(effects)
    if unpriced:
        raise ValueError(f"no RCT estimate for these program-sites: {sorted(unpriced)}")
    if not (people["pik"].str.slice(4).cast(pl.Int32) < BACKGROUND_FIRST).all():
        raise ValueError("a participant's pik number reaches the background block")
    treated = (people.filter(pl.col("treated") == 1)      # choice 44: divided by the share with a W-2
               .join(pl.DataFrame([(p, s, e / (1 - WAGE_MISSING_RATE)) for (p, s), e in effects.items()],
                                  schema=["program", "site", "effect"], orient="row"),
                     on=["program", "site"], how="left", validate="m:1")
               .select("pik", "enroll_year", "effect"))

    cohort_dfs = create_spine(people)
    piks = pl.concat([df.select("pik").unique() for df in cohort_dfs.values()])["pik"]
    if piks.n_unique() != piks.len() or not people["pik"].is_in(piks.implode()).all():
        raise ValueError("a pik is reused, or a participant is missing from the spine")

    enrolled = dict(people.select("pik", "enroll_year").iter_rows())
    cohort_dfs = {cohort: generate_traits(df, enrolled) for cohort, df in cohort_dfs.items()}
    cohort_dfs = {cohort: generate_locations(df) for cohort, df in cohort_dfs.items()}
    cohort_dfs = {cohort: generate_agi(df) for cohort, df in cohort_dfs.items()}
    wage_rng = random.Random(SEED + 1)
    cohort_dfs = {cohort: plant(generate_wages(df, wage_rng), treated) for cohort, df in cohort_dfs.items()}
    kid_cohorts = range(FIRST_PARENTED_COHORT, COHORTS[-1] + 1)
    if FAMILY:
        cohort_dfs = {cohort: generate_parents(df, cohort_dfs) if cohort in kid_cohorts else df
                      for cohort, df in cohort_dfs.items()}

    return_rng = random.Random(SEED + 2)
    everyone = people_table(cohort_dfs) if FAMILY else {}
    spouses = draw_spouses(everyone, return_rng) if FAMILY else {}
    claims = (count_claims(cohort_dfs) if FAMILY else
              pl.DataFrame(schema={"pik": pl.String, "yr": pl.Int64, "claimed": pl.UInt32, "claimed_under_9": pl.UInt32}))
    cohort_dfs = {cohort: as_schema(generate_returns(df, everyone, spouses, claims, return_rng))
                  for cohort, df in cohort_dfs.items()}

    # ======== CHECKS
    bank = pl.concat(cohort_dfs.values())
    if bank.filter(pl.col("pik").is_in(people["pik"].implode()))["pik"].n_unique() != people.height:
        raise ValueError("a person in List 2 has no rows in the bank")
    if bank.filter(~pl.col("yr").is_between(WAGES_START, WAGES_END))["wages"].drop_nulls().len():
        raise ValueError("wages outside the wages years")

    # ======== WRITE: by cohort and tax year, and by tax year
    for folder in ("partitioned", "stacked", "parents"):
        shutil.rmtree(data_dir / folder, ignore_errors=True)
    for cohort, df in cohort_dfs.items():
        (data_dir / "partitioned" / str(cohort)).mkdir(parents=True)
        for (yr,), rows in df.partition_by("yr", as_dict=True, maintain_order=True).items():
            rows.write_parquet(data_dir / "partitioned" / str(cohort) / f"db_cohort{cohort}_taxyear{yr}.parquet")
    for (yr,), rows in bank.partition_by("yr", as_dict=True, maintain_order=True).items():
        (data_dir / "stacked" / str(yr)).mkdir(parents=True)
        rows.write_parquet(data_dir / "stacked" / str(yr) / f"db_taxyear{yr}.parquet")
    if FAMILY:  # each kid cohort's parents' own rows
        for cohort in kid_cohorts:
            ids = cohort_dfs[cohort].select(pl.concat_list(PARENT1, PARENT2).explode().drop_nulls().unique())[PARENT1]
            (data_dir / "parents" / str(cohort)).mkdir(parents=True)
            bank.filter(pl.col("pik").is_in(ids.implode())).write_parquet(
                data_dir / "parents" / str(cohort) / f"db_parents{cohort}.parquet")

    print("bank:", bank.height, "rows,", bank["pik"].n_unique(), "people,", people.height, "of them participants,",
          len(cohort_dfs), "cohorts")


if __name__ == "__main__":
    main()

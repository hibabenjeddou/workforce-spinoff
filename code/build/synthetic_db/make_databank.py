# started from oi-build (master zip of 2026-12-11, no commit hash): generators/generate_data.py -- rewritten; the
# draw constants are copied from it
'''
The synthetic databank for the people in List 2: one row per tax year of db_schema.YEARS from birth on, with the
generator's AGI and W-2 wages, then each treated person's site RCT effect added to wages. No background people, parents
or spouses, and no treatment or enrollment year (those come from List 2). Choices 22, 40, 43-45.

Writes data/raw/partitioned/{birth_year}/db_cohort{birth_year}_synthetic.parquet.
Run after make_participants.py: python code/build/synthetic_db/make_databank.py
'''
import random
import sys
from pathlib import Path

import polars as pl
from oi_tools.helpers import inflation_adjust

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))     # code/build
from db_schema import YEARS, schema
from filepaths import DATA_DIR, PARTICIPANTS
from wages import WAGES_END, WAGES_START

# ======== SETTINGS
SEED = 20261220                    # choice 43
EFFECT_DOLLARS = 2021              # the paper's estimates are in 2021 dollars
# the generator's draws (choice 43)
AGI_MIN_AGE = 17
AGI_BASE_MEAN = 35_000
AGI_AGE_SLOPE = 1_500
AGI_SD_FRACTION = 0.45
AGI_NEGATIVE_RATE = 0.02
AGI_NEGATIVE_MEAN = -5_000
AGI_NEGATIVE_SD = 3_000
WAGE_SHARE_OF_AGI = 0.78
WAGE_SHARE_SD = 0.15
WAGE_MISSING_RATE = 0.12
RACES = ["white", "black", "asian", "other"]
RACE_SHARES = [0.68, 0.17, 0.09, 0.06]
HISP_RATE = 0.19
GENDERS = ["female", "male"]
GENDER_SHARES = [0.508, 0.492]

# choice 40: each (program, site)'s RCT estimate, 2021 dollars, from the paper's table (Workforce Spinoffs.pdf).
# ERA R3 is Riverside PASS; ERA LP is Reach for Success and LE Enhanced Job Club (choice 41). STED LA pools PWE and
# OJT. PTC uses the pooled "access to PTC" estimate at every site.
EFFECTS = {
    ("STED", "CSGA"): 897, ("STED", "YAIP"): 308, ("STED", "MN"): 836, ("STED", "LA"): 1262,
    ("STED", "CSCS"): 1223, ("STED", "SF2"): 1744,
    ("ERA", "HO"): -724, ("ERA", "CC"): 878, ("ERA", "FW"): 1952, ("ERA", "IL"): 1055, ("ERA", "R2"): 407,
    ("ERA", "R3"): 1493, ("ERA", "ME"): -387, ("ERA", "SC"): -563, ("ERA", "LP"): -61, ("ERA", "LE"): -679,
    ("ERA", "CL"): -1000, ("ERA", "SA"): 518, ("ERA", "EU"): -869,
    ("PTC", "BAL"): 3448, ("PTC", "BELLV"): 3448, ("PTC", "BMCC"): 3448,
    ("SEIS", "JVS"): 1006, ("SEIS", "PS"): 7362, ("SEIS", "QP"): 3322, ("SEIS", "WRTP"): 1707,
    ("WorkAdvance", "PS"): 6424, ("WorkAdvance", "TE"): 4747, ("WorkAdvance", "SN"): 3724, ("WorkAdvance", "MS"): 735,
    ("PACE", "NY"): 7721, ("PACE", "NCR"): 8891, ("PACE", "SF"): 20170, ("PACE", "RI"): 5201, ("PACE", "GA"): 7049,
    ("PACE", "MA"): 5732, ("PACE", "WA"): 6396, ("PACE", "IL"): 4292, ("PACE", "SV"): 22980,
}

# ======== THE PEOPLE
people = pl.read_parquet(PARTICIPANTS).sort("pik")
unpriced = people.select("program", "site").unique().filter(
    ~pl.struct("program", "site").is_in([{"program": p, "site": s} for p, s in EFFECTS]))
if unpriced.height:
    raise ValueError(f"no RCT estimate for these program-sites: {unpriced.rows()}")

# one factor per tax year: 2021 dollars into that year's dollars
to_year = (pl.DataFrame({"yr": YEARS})
           .with_columns(factor=inflation_adjust(pl.lit(1.0), from_year=EFFECT_DOLLARS, to_year="yr"))
           .to_dict(as_series=False))
FACTOR = dict(zip(to_year["yr"], to_year["factor"]))

# ======== THE ROWS
rng = random.Random(SEED)
rows = []
for pik, program, site, enroll_year, treated, yob in people.select(
        "pik", "program", "site", "enroll_year", "treated", "birth_year").iter_rows():
    gender = rng.choices(GENDERS, weights=GENDER_SHARES)[0]
    race = rng.choices(RACES, weights=RACE_SHARES)[0]
    hisp = "Y" if rng.random() < HISP_RATE else "N"
    # divided by the share of rows with a W-2, so the mean with no W-2 counted as 0 recovers the estimate (choice 44)
    effect = EFFECTS[(program, site)] / (1 - WAGE_MISSING_RATE) if treated else 0
    for yr in YEARS:
        age = yr - yob
        if age < 0:
            continue
        agi = wages = None
        if age >= AGI_MIN_AGE:
            expected = AGI_BASE_MEAN + AGI_AGE_SLOPE * (age - AGI_MIN_AGE)
            if rng.random() < AGI_NEGATIVE_RATE:
                agi = min(-1, round(rng.gauss(AGI_NEGATIVE_MEAN, AGI_NEGATIVE_SD)))
            else:
                agi = max(0, round(rng.gauss(expected, expected * AGI_SD_FRACTION)))
            # drawn for every adult row, so the random stream does not depend on the effect or the wages years
            earned = (max(0, round(agi * rng.gauss(WAGE_SHARE_OF_AGI, WAGE_SHARE_SD))) if agi > 0
                      else max(0, round(rng.gauss(expected * WAGE_SHARE_OF_AGI, expected * AGI_SD_FRACTION))))
            has_w2 = rng.random() >= WAGE_MISSING_RATE
            if has_w2 and WAGES_START <= yr <= WAGES_END:
                wages = earned
                if yr - enroll_year >= 1:        # the effect starts in event year 1
                    wages = max(0, wages + round(effect * FACTOR[yr]))
        rows.append((pik, yr, yob // 100, yob % 100, gender, agi, wages,
                     race if yob <= 2000 else None, race if yob <= 2010 else None,
                     hisp if yob <= 2000 else None, hisp if yob <= 2010 else None))

COLUMNS = ["pik", "yr", "dobcc", "dobyy", "gender", "adjgross", "wages", "race1_2000", "race1_2010", "hisp_2000", "hisp_2010"]
bank = pl.DataFrame(rows, orient="row", schema={c: schema[c] for c in COLUMNS})

# ======== CHECKS
if bank["pik"].n_unique() != people.height:
    raise ValueError("a person in List 2 has no rows in the bank")
if bank.filter(~pl.col("yr").is_between(WAGES_START, WAGES_END))["wages"].drop_nulls().len():
    raise ValueError("wages outside the wages years")

# ======== WRITE: one file per birth cohort (the pik's first four characters)
bank = bank.with_columns(cohort=pl.col("pik").str.slice(0, 4))
for (cohort,), part in bank.group_by("cohort"):
    folder = DATA_DIR / "partitioned" / cohort
    folder.mkdir(parents=True, exist_ok=True)
    part.drop("cohort").write_parquet(folder / f"db_cohort{cohort}_synthetic.parquet")

in_years = bank.filter(pl.col("yr").is_between(WAGES_START, WAGES_END))
print("bank:", bank.height, "rows,", bank["pik"].n_unique(), "people,", bank["cohort"].n_unique(), "cohorts")
print("wages null in rows", WAGES_START, "to", WAGES_END, ":", in_years["wages"].null_count(), "of", in_years.height)

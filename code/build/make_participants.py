'''
Make the participant lists from the de-identified program files.

    The question    Who was in the five workforce RCTs, when, and were they treated?
    The build       read the de-identified files, set each person's enrollment year, treatment and birth year,
                    then give each person a fake PIK that carries their birth cohort.
    The output      data/derived/participants_deidentified.parquet   List 1: the de-identified data only
                    data/derived/participants.parquet                List 2: List 1 plus the fake pik

OUTSIDE ONLY. This script reads de-identified files, which have no PIKs, and invents the PIK. Inside Census the
real participant list already exists and this script never goes there.

List 1 (one row per person per trial):
    source_id          the de-identified id, kept as the text in the file
    program            ERA, STED, WorkAdvance, SEIS or PACE
    site               the program's site code; STED's Los Angeles is split into LA-OJT and LA-PWE (see STED)
    enroll_year        event year 0, the calendar year of random assignment (dates below)
    treated            1 if assigned to the program, 0 if control
    birth_year         the file's yob; where it is missing or not a year the bank can hold, the year that gives
                       the program's median age at enrollment
    birth_year_filled  True where birth_year was filled that way
    age_flag           True where age at enrollment is under 16 or over 80 (flagged, never dropped)
List 2 is List 1 with one more column, first: pik.

The pik is a 9-character string, the 4-digit birth year then a 5-digit number: make_databank (a later script)
reads the cohort off the first four characters. The number is a seeded shuffle within the cohort, so the order
of the files does not show in it. Every pik is above 190000000, the oi-build generator's own piks stop at 11799.

Run it from anywhere: python code/build/make_participants.py
The de-identified files are read from data/raw/{Program}/{file}. They sit in the shared Dropbox, not in this
repo, so point WF_DEIDENTIFIED at the folder that holds the program folders:
    WF_DEIDENTIFIED=".../workforce_training/data/raw" python code/build/make_participants.py
The source files are only read. Both outputs are git-ignored (data/derived/).

Seed 20261219 (the PIK shuffle, the only random draw). Written for Polars 1.44.2.
'''

# ======== IMPORTS
import os
import random
import sys
from pathlib import Path

import polars as pl

# the build's paths are relative to the project's root, so start there, wherever this was run from
ROOT = Path(__file__).resolve().parents[2]
os.chdir(ROOT)
sys.path.insert(0, str(Path(__file__).resolve().parent))

from filepaths import DATA_DIR, DERIVED

# ======== SETTINGS
SOURCE = Path(os.environ.get("WF_DEIDENTIFIED", DATA_DIR))   # holds ERA/, STED/, WorkAdvance/, SEIS/, PACE/
SEED = 20261219                          # choice 16: the PIK shuffle
COHORT_MIN, COHORT_MAX = 1900, 2017      # choice 12: the birth cohorts the databank holds (oi-build generator)
AGE_MIN, AGE_MAX = 16, 80                # choice 14: age at enrollment outside these is flagged
WA_SITES = {"1": "PS", "2": "SN", "3": "TE", "4": "MS"}                  # choice 7: Per Scholas, St Nicks, Towards Employment, Madison
SEIS_SITES = {"1": "JVS", "2": "PS", "3": "WRTP", "4": "QP"}             # choice 7: JVS Boston, Per Scholas NYC, WRTP, Project QUEST
KEEP = ["source_id", "program", "site", "enroll_year", "treated", "yob", "arm"]

for folder in ("ERA", "STED", "WorkAdvance", "SEIS", "PACE"):
    if not (SOURCE / folder).is_dir():
        raise FileNotFoundError(f"{SOURCE / folder} -- set WF_DEIDENTIFIED to the folder that holds the program folders")


def read(path, columns):
    # every column as text, so an id keeps its exact characters and leading zeros; only what is needed
    return pl.scan_csv(SOURCE / path, infer_schema=False).select(columns)


YOB = pl.col("yob").cast(pl.Float64, strict=False).cast(pl.Int32)    # year of birth as a number; blank or text -> null

# ======== THE PROGRAMS: each one gives source_id, program, site, enroll_year, treated, yob (and arm, STED's racode)
# Which programs are here is choice 1 (the others are pending, choice 2); each one's treated rule is choice 3,
# its enroll_year rule choice 8 (PACE: choice 9), its sites choice 7. No program is filtered on later status
# (choice 11), and ERA keeps every year (choice 10).
# ERA: enrolled at the date of random assignment (radate); treated = either program arm (P1 or P2), control = C
era = read("ERA/era_deidentified_nov2025.csv", ["id", "racode", "radate", "site", "yob"]).select(
    source_id="id", program=pl.lit("ERA"), site="site",
    enroll_year=pl.col("radate").str.to_date("%Y-%m-%d").dt.year().cast(pl.Int32),
    treated=pl.col("racode").replace_strict({"P1": 1, "P2": 1, "C": 0}, return_dtype=pl.Int8),
    yob=YOB, arm=pl.lit(None, pl.String))

# STED: assignment date radate (ddmonyyyy); treated = O or P, control = C. Los Angeles is split below
sted = read("STED/sted_deidentified_april2026.csv", ["oi_id", "racode", "radate", "rayear", "site", "yob"]).select(
    source_id="oi_id", program=pl.lit("STED"), site="site",
    enroll_year=pl.col("radate").str.to_date("%d%b%Y").dt.year().cast(pl.Int32),
    treated=pl.col("racode").replace_strict({"O": 1, "P": 1, "C": 0}, return_dtype=pl.Int8),
    yob=YOB, arm=pl.col("racode"), rayear=pl.col("rayear").cast(pl.Int32))

# WorkAdvance: random_year is the year of random assignment; treated = E, control = C
workadvance = read("WorkAdvance/workadvance_deidentified_may2024.csv", ["row_id", "racode", "random_year", "site", "yob"]).select(
    source_id="row_id", program=pl.lit("WorkAdvance"), site=pl.col("site").replace_strict(WA_SITES),
    enroll_year=pl.col("random_year").cast(pl.Int32),
    treated=pl.col("racode").replace_strict({"E": 1, "C": 0}, return_dtype=pl.Int8),
    yob=YOB, arm=pl.lit(None, pl.String))

# SEIS: the year of enrolldate (all 2003-2008, the reports' window); treated = status 1, control = status 0
seis = read("SEIS/seis_deidentified_jul2025.csv", ["studyid", "status", "enrolldate", "site", "yob"]).select(
    source_id="studyid", program=pl.lit("SEIS"), site=pl.col("site").replace_strict(SEIS_SITES),
    enroll_year=pl.col("enrolldate").str.to_date("%m/%d/%Y").dt.year().cast(pl.Int32),
    treated=pl.col("status").replace_strict({"1": 1, "0": 0}, return_dtype=pl.Int8),
    yob=YOB, arm=pl.lit(None, pl.String))

# PACE (Year Up): the file has only a cohort label ("July 2015"), not the date of the lottery. The year is the
# label's year minus one for every cohort. Basis: the PACE reports call the PACE period "1/14-7/15 completion
# cohorts" and the program runs about 12 months, so a cohort completing in a year began about a year before, and
# the report puts intake at January 2013 to September 2014. That the cohort field is a completion month is
# INFERRED from the report, not confirmed in the file, and the ~12-month lead for July cohorts is an assumption.
pace = read("PACE/yearup_pace_deidentified_jan2020.csv", ["contact_id", "pace_group", "cohort", "site", "yob"]).select(
    source_id="contact_id", program=pl.lit("PACE"), site="site",
    enroll_year=pl.col("cohort").str.extract(r"^[A-Za-z]+ (\d{4})$").cast(pl.Int32) - 1,
    treated=pl.col("pace_group").replace_strict({"PACE - Treatment": 1, "PACE - Control": 0}, return_dtype=pl.Int8),
    yob=YOB, arm=pl.lit(None, pl.String))

# ======== STACK, ONE ROW PER SOURCE ID (choices 4, 5)
# a source id seen twice in a program (ERA, PACE) keeps its earliest enrollment year, the first row on a tie; no
# other special-casing. STED's ids are unique, so its Los Angeles control is still one row here
people = (pl.concat([p.select(KEEP) for p in (era, sted, workadvance, seis, pace)])
          .sort("enroll_year", maintain_order=True)
          .unique(subset=["program", "source_id"], keep="first", maintain_order=True)
          .collect())

# ======== BIRTH YEAR (choices 12, 13, 14, 15)
# the file's yob if the bank can hold that cohort; else the year that gives the program's median age at enrollment
usable = pl.col("yob").is_between(COHORT_MIN, COHORT_MAX).fill_null(False)
median_age = (people.filter(usable).group_by("program")
              .agg((pl.col("enroll_year") - pl.col("yob")).median().round().alias("median_age")))
people = (people.join(median_age, on="program", how="left", validate="m:1")
          .with_columns(birth_year_filled=~usable)
          .with_columns(birth_year=pl.when(usable).then(pl.col("yob"))
                        .otherwise(pl.col("enroll_year") - pl.col("median_age")).cast(pl.Int32))
          .with_columns(age_flag=(pl.col("enroll_year") - pl.col("birth_year")).is_between(AGE_MIN, AGE_MAX).not_()
                        & ~pl.col("birth_year_filled")))

# ======== STED LOS ANGELES: two trials, one control group (choice 6)
# LA ran three arms (C control, O on-the-job training, P paid work experience). Each is its own trial, LA-OJT (O + C)
# and LA-PWE (P + C), so the LA control is listed in both and is the same person (one pik, below)
la = pl.col("program").eq("STED") & pl.col("site").eq("LA")
trials = pl.concat([
    people.filter(~la),
    people.filter(la & pl.col("arm").is_in(["O", "C"])).with_columns(site=pl.lit("LA-OJT")),
    people.filter(la & pl.col("arm").is_in(["P", "C"])).with_columns(site=pl.lit("LA-PWE")),
])

# ======== LIST 1 (birth_year_filled and age_flag are choice 15)
list1 = (trials.select("source_id", "program", "site", "enroll_year", "treated", "birth_year", "birth_year_filled", "age_flag")
         .sort("program", "site", "source_id"))

# ======== LIST 2: THE FAKE PIK, ONE PER PERSON (choice 16)
# a person is a (program, source_id); people in different programs are different people. Within a cohort the number
# is a seeded shuffle of the people, 1 up
rng = random.Random(SEED)
persons = list1.select("program", "source_id", "birth_year").unique(subset=["program", "source_id"]).sort("program", "source_id")
persons = (persons.with_columns(draw=pl.Series([rng.random() for _ in range(persons.height)]))
           .with_columns(n=pl.col("draw").rank("ordinal").over("birth_year"))
           .with_columns(pik=pl.col("birth_year").cast(pl.String).str.zfill(4) + pl.col("n").cast(pl.String).str.zfill(5)))
list2 = (list1.join(persons.select("program", "source_id", "pik"), on=["program", "source_id"], how="left", validate="m:1")
         .select("pik", *list1.columns))

# ======== CHECKS
# the only person listed twice is STED's Los Angeles control; everyone else once
twice = list1.group_by("program", "source_id").len().filter(pl.col("len") > 1)
la_controls = list1.filter(pl.col("site").is_in(["LA-OJT", "LA-PWE"]) & (pl.col("treated") == 0)).select("source_id").unique().height
if twice.height != la_controls or twice["len"].max() > 2 or twice["program"].n_unique() > 1:
    raise ValueError("a person is listed twice who is not STED's Los Angeles control")
if list1.select("program", "site", "source_id").is_duplicated().any():
    raise ValueError("a person is listed twice in the same trial")
if list2["pik"].null_count() or list2.height != list1.height:
    raise ValueError("the join to the piks dropped or added rows")
if persons["pik"].n_unique() != persons.height or not persons["pik"].str.contains(r"^\d{9}$").all():
    raise ValueError("a pik is repeated or is not nine digits")
if list2.group_by("pik").agg(people=pl.struct("program", "source_id").n_unique()).filter(pl.col("people") > 1).height:
    raise ValueError("one pik belongs to two people")
if sted.select((pl.col("enroll_year") != pl.col("rayear")).sum()).collect().item():
    raise ValueError("STED's radate and rayear disagree")

# ======== WRITE
list1.write_parquet(DERIVED / "participants_deidentified.parquet")
list2.write_parquet(DERIVED / "participants.parquet")

for name, df in (("List 1", list1), ("List 2", list2)):
    print(name, df.height, "rows")
    counts = df.group_by("program").agg(pl.len().alias("rows"), pl.col("treated").sum().alias("treated"),
                                        pl.col("birth_year_filled").sum().alias("birth_year_filled"),
                                        pl.col("age_flag").sum().alias("age_flag")).sort("program")
    print("  program, rows, treated, birth_year_filled, age_flag")
    for row in counts.rows():
        print("  ", *row)

'''
The participant lists, from the de-identified program files.

    List 1  data/derived/participants_deidentified.parquet   one row per person per trial, everyone, with in_window
    List 2  data/derived/participants.parquet                List 1 cut to in_window, with a fake pik first

Columns: source_id, program, site, enroll_year (event year 0), treated (1/0), arm (STED LA only), birth_year, birth_year_raw (the file's
value), birth_year_filled, age_flag, in_window. The fake pik is the birth year then a seeded shuffle number in the cohort.

Year Up PTC's flag is in a file that is not de-identified (YearUp/YUU - Engagements.csv): only the two keys, the flag,
the site and the cohort label are read (choice 46).

Run: WF_DEIDENTIFIED=".../workforce_training/data/raw" python code/build/synthetic_db/make_participants.py
'''
import random
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))     # code/build
from filepaths import DEIDENTIFIED, PARTICIPANTS, PARTICIPANTS_DEIDENTIFIED

# ======== SETTINGS
SEED = 20261219                          # choice 16: the pik shuffle
COHORT_MIN, COHORT_MAX = 1900, 2017      # choice 12: birth cohorts the databank holds
AGE_MIN, AGE_MAX = 16, 80                # choice 14: age at enrollment outside these is flagged
WA_SITES = {"1": "PS", "2": "SN", "3": "TE", "4": "MS"}          # choice 7: Per Scholas, St Nicks, Towards Employment, Madison
SEIS_SITES = {"1": "JVS", "2": "PS", "3": "WRTP", "4": "QP"}     # choice 7: JVS Boston, Per Scholas NYC, WRTP, Project QUEST
# choice 26: each program's sample window, enrollment years (first, last)
WINDOWS = {"ERA": (2002, 2004), "SEIS": (2003, 2008), "WorkAdvance": (2011, 2013),
           "STED": (2011, 2016), "PACE": (2013, 2014), "PTC": (2017, 2019)}
# choice 38: the PTC trial is the RCT flag at these site-cohorts (OI's yearup_data_check)
PTC_COHORTS = [("BAL", "July 2018"), ("BAL", "January 2019"), ("BELLV", "January 2019"), ("BELLV", "July 2019"),
               ("BELLV", "January 2020"), ("BMCC", "July 2019"), ("BMCC", "January 2020")]
KEEP = ["source_id", "program", "site", "enroll_year", "treated", "arm", "yob"]

for folder in ("ERA", "STED", "WorkAdvance", "SEIS", "PACE", "YearUp"):
    if not (DEIDENTIFIED / folder).is_dir():
        raise FileNotFoundError(f"{DEIDENTIFIED / folder} -- set WF_DEIDENTIFIED to the folder that holds the program folders")


def read(path, columns):
    # every column as text, so ids keep their leading zeros
    return pl.scan_csv(DEIDENTIFIED / path, infer_schema=False).select(columns)


YOB = pl.col("yob").cast(pl.Float64, strict=False).cast(pl.Int32)    # blank or text -> null

# ======== THE PROGRAMS (choice 1): source_id, program, site, enroll_year, treated, yob
# treated rules choice 3, enroll_year choice 8 (PACE 9, PTC 39), sites choice 7; nobody is dropped on later status (choice 11)
# ERA: year of radate; treated = P1 or P2, control = C
era = read("ERA/era_deidentified_nov2025.csv", ["id", "racode", "radate", "site", "yob"]).select(
    source_id="id", program=pl.lit("ERA"), site="site",
    enroll_year=pl.col("radate").str.to_date("%Y-%m-%d").dt.year().cast(pl.Int32),
    treated=pl.col("racode").replace_strict({"P1": 1, "P2": 1, "C": 0}, return_dtype=pl.Int8),
    yob=YOB)

# STED: year of radate; treated = O or P, control = C. Los Angeles is one trial, site LA, with its arm: P is Paid Work
# Experience, O On-the-Job Training; its control is shared (choice 6)
sted = read("STED/sted_deidentified_april2026.csv", ["oi_id", "racode", "radate", "rayear", "site", "yob"]).select(
    source_id="oi_id", program=pl.lit("STED"), site="site",
    enroll_year=pl.col("radate").str.to_date("%d%b%Y").dt.year().cast(pl.Int32),
    treated=pl.col("racode").replace_strict({"O": 1, "P": 1, "C": 0}, return_dtype=pl.Int8),
    arm=pl.when(pl.col("site") == "LA").then(pl.col("racode").replace_strict({"P": "PWE", "O": "OJT", "C": None})),
    yob=YOB, rayear=pl.col("rayear").cast(pl.Int32))

# WorkAdvance: random_year; treated = E, control = C
workadvance = read("WorkAdvance/workadvance_deidentified_may2024.csv", ["row_id", "racode", "random_year", "site", "yob"]).select(
    source_id="row_id", program=pl.lit("WorkAdvance"), site=pl.col("site").replace_strict(WA_SITES),
    enroll_year=pl.col("random_year").cast(pl.Int32),
    treated=pl.col("racode").replace_strict({"E": 1, "C": 0}, return_dtype=pl.Int8),
    yob=YOB)

# SEIS: year of enrolldate; treated = status 1, control = 0
seis = read("SEIS/seis_deidentified_jul2025.csv", ["studyid", "status", "enrolldate", "site", "yob"]).select(
    source_id="studyid", program=pl.lit("SEIS"), site=pl.col("site").replace_strict(SEIS_SITES),
    enroll_year=pl.col("enrolldate").str.to_date("%m/%d/%Y").dt.year().cast(pl.Int32),
    treated=pl.col("status").replace_strict({"1": 1, "0": 0}, return_dtype=pl.Int8),
    yob=YOB)

# PACE: the cohort label ("July 2015") is the graduation date of a one-year program, so enrollment = its year minus one
pace = read("PACE/yearup_pace_deidentified_jan2020.csv", ["contact_id", "pace_group", "cohort", "site", "yob"]).select(
    source_id="contact_id", program=pl.lit("PACE"), site="site",
    enroll_year=pl.col("cohort").str.extract(r"^[A-Za-z]+ (\d{4})$").cast(pl.Int32) - 1,
    treated=pl.col("pace_group").replace_strict({"PACE - Treatment": 1, "PACE - Control": 0}, return_dtype=pl.Int8),
    yob=YOB)

# PTC: flag, site and cohort label from the engagements file, matched to the de-identified Year Up file on pace_id
# (six digits) and engagement_id, which gives contact_id and yob. Enrollment as PACE.
engagements = (pl.scan_csv(DEIDENTIFIED / "YearUp/YUU - Engagements.csv", infer_schema=False)
               .select("PACE_ID", "Engagement_ID", "IES_RCT_Group", "Site", "Cohort")
               .filter(pl.col("IES_RCT_Group").is_in(["IES RCT - Treatment", "IES RCT - Control"]))
               .filter(pl.struct("Site", "Cohort").is_in([{"Site": s, "Cohort": c} for s, c in PTC_COHORTS]))
               .with_columns(pace_id=pl.col("PACE_ID").str.zfill(6))
               .collect())
yearup = (read("YearUp/yearup_deidentified_sep2025.csv", ["contact_id", "pace_id", "engagement_id", "yob"])
          .with_columns(pace_id=pl.col("pace_id").str.zfill(6)).collect())
ptc_matched = engagements.join(yearup, left_on=["pace_id", "Engagement_ID"], right_on=["pace_id", "engagement_id"],
                               how="left", validate="1:1")
ptc = ptc_matched.filter(pl.col("contact_id").is_not_null()).lazy().select(
    source_id="contact_id", program=pl.lit("PTC"), site="Site",
    enroll_year=pl.col("Cohort").str.extract(r"^[A-Za-z]+ (\d{4})$").cast(pl.Int32) - 1,
    treated=pl.col("IES_RCT_Group").replace_strict({"IES RCT - Treatment": 1, "IES RCT - Control": 0}, return_dtype=pl.Int8),
    yob=YOB)

# ======== ONE ROW PER SOURCE ID IN A PROGRAM (choices 4, 5): the earliest enrollment year, the first row on a tie
people = (pl.concat([era, sted, workadvance, seis, pace, ptc], how="diagonal").select(KEEP)
          .sort("enroll_year", maintain_order=True)
          .unique(subset=["program", "source_id"], keep="first", maintain_order=True)
          .collect())

# ======== BIRTH YEAR (choices 12-15): a yob in COHORT_MIN-COHORT_MAX that gives an age of AGE_MIN-AGE_MAX is used;
# anything else gets the year that gives the program's median age over its valid rows
in_range = pl.col("yob").is_between(COHORT_MIN, COHORT_MAX).fill_null(False)
age_flag = in_range & ~(pl.col("enroll_year") - pl.col("yob")).is_between(AGE_MIN, AGE_MAX)
valid = in_range & ~age_flag
median_age = (people.filter(valid).group_by("program")
              .agg((pl.col("enroll_year") - pl.col("yob")).median().round().alias("median_age")))
people = (people.join(median_age, on="program", how="left", validate="m:1")
          .with_columns(birth_year_raw=pl.col("yob"), birth_year_filled=~valid, age_flag=age_flag)
          .with_columns(birth_year=pl.when(valid).then(pl.col("yob"))
                        .otherwise(pl.col("enroll_year") - pl.col("median_age")).cast(pl.Int32)))

# ======== LIST 1 (in_window: choice 26)
in_window = pl.any_horizontal(*[pl.col("program").eq(name) & pl.col("enroll_year").is_between(first, last)
                                for name, (first, last) in WINDOWS.items()])
list1 = (people.with_columns(in_window=in_window)
         .select("source_id", "program", "site", "enroll_year", "treated", "arm", "birth_year", "birth_year_raw", "birth_year_filled",
                 "age_flag", "in_window")
         .sort("program", "site", "source_id"))
sample = list1.filter(pl.col("in_window"))

# ======== LIST 2: the fake pik (choice 16)
rng = random.Random(SEED)
people_in = sample.sort("program", "source_id")
list2 = (people_in.with_columns(draw=pl.Series([rng.random() for _ in range(people_in.height)]))
         .with_columns(n=pl.col("draw").rank("ordinal").over("birth_year"))
         .with_columns(pik=pl.col("birth_year").cast(pl.String).str.zfill(4) + pl.col("n").cast(pl.String).str.zfill(5))
         .select("pik", *sample.columns))

# ======== CHECKS
if list1.select("program", "source_id").is_duplicated().any():
    raise ValueError("a person is listed twice in the same program")
if pace.select("source_id").collect().join(ptc.select("source_id").collect(), on="source_id", how="inner").height:
    raise ValueError("a Year Up contact is in both PACE and PTC")
if list2["pik"].n_unique() != list2.height or not list2["pik"].str.contains(r"^\d{9}$").all():
    raise ValueError("a pik is repeated or is not nine digits")
if sted.select((pl.col("enroll_year") != pl.col("rayear")).sum()).collect().item():
    raise ValueError("STED's radate and rayear disagree")

# ======== WRITE
PARTICIPANTS.parent.mkdir(parents=True, exist_ok=True)
list1.write_parquet(PARTICIPANTS_DEIDENTIFIED)
list2.write_parquet(PARTICIPANTS)

print("List 1", list1.height, "rows; List 2", list2.height, "rows")
print("program window rows in_window removed (by enroll_year) treated_in_window birth_year_filled age_flag")
for name, (first, last) in WINDOWS.items():
    n = list1.filter(pl.col("program") == name)
    removed = n.filter(~pl.col("in_window")).group_by("enroll_year").len().sort("enroll_year").rows()
    print(name, f"{first}-{last}", n.height, n["in_window"].sum(), removed, n.filter(pl.col("in_window"))["treated"].sum(),
          n["birth_year_filled"].sum(), n["age_flag"].sum())
print("PTC match: flag rows", ptc_matched.height, "matched", ptc_matched["contact_id"].is_not_null().sum(),
      "unmatched", ptc_matched["contact_id"].is_null().sum(), "distinct contacts", ptc_matched["contact_id"].n_unique())

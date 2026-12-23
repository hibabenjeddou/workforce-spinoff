# workforce-spinoff

Spin-off analyses of the workforce RCTs, built on the OI build. The first pass produces two things:

1. A PDF of the main results: a summary-stats table of the RCT participants, and the treatment-minus-control
   impact on adults' income.
2. A plain-language document explaining how the code puts those results together.

The only input taken from the workforce project is the list of participants: pik, RCT, site, enrollment year,
and treatment status. Everything else is pulled from the databank by the build.

```
build (Python)  ->  data/derived  ->  analysis  ->  results/  ->  paper/ (LaTeX)  ->  PDF
```

## Layout

```
code/
  build/              metafile.py runs everything: the synthetic inputs (once), then wages.py (ours, started from income.py); the
                      oi-build copies are income.py, demographics.py, utilities.py and db_schema.py; filepaths.py
                      names every path
    synthetic_db/     make_participants.py (the participant lists) and make_databank.py (the synthetic bank):
                      the synthetic inputs, never run inside
  analysis/           tables.py writes Table 1 and Table 2, figure1.py the Figure 1 panels, to results/
generators/           a colleague's generator scripts, kept as committed; the pipeline does not call them
  REQUEST.md          the user's requests, one line each, with what came of them
  DECISIONS.md        every choice, one numbered line each: who decided it and where it is used
data/
  raw/                the databank (synthetic on the outside) and the participant list    gitignored
  derived/            what the build writes                                                gitignored
results/              the tables and figures the analysis writes (figures too)             gitignored
paper/                the LaTeX that assembles results/ into the PDF; the .tex is tracked,
                      build artifacts (.aux, .log, .out, .pdf) are not
tests/                tests for code written here
.claude/              CLAUDE.md, to be filled in; skills/project-code-rules (tracked) and skills/ire-coding
                      (kept local, gitignored)
```

Every copied file starts with a line saying it came from oi-build. The oi-build repo is never edited, but our copies
may be changed or cut to fit the project; each change is marked under that line and has a row in `DECISIONS.md`. Disclosure (release from inside Census) is not part of this
stage: the build runs on a synthetic databank on the outside.

## Rules for the outside

- Only synthetic data is ever committed or referenced. No raw tax variable names, values or counts appear in
  code comments, docs, commit messages or issues.
- `results/` and `data/` never enter version control.

## Decisions so far

What we have settled for the code written so far. Anything not listed here is still open, as are the choices marked OPEN in `code/DECISIONS.md`. The numbered
record is `code/DECISIONS.md`, with the user's requests in `code/REQUEST.md`; the code carries `# choice N` on the lines
that use a choice. The rules for writing code here are in `.claude/skills/project-code-rules/SKILL.md`.

### Which RCTs are in

Six randomized trials: the five whose de-identified files carry the assignment, and Year Up PTC, whose flag is in a file that
is not de-identified (read narrowly, see below):

- ERA
- STED
- WorkAdvance
- SEIS
- Year Up PACE
- Year Up PTC

Out of scope for the first pass: Merit America, GCCF, MLT, Year Up's Mini experiment, BottomLine and ActivateWork. The scope is
the six programs in the Workforce Spinoffs PDF. Year Up Mini has no control group (regular versus augmented
treatment); the other five are too recent to observe participants' kids. Their open questions are in the Later section of
`code/DECISIONS.md`.

### The participant list: `code/build/synthetic_db/make_participants.py`

The script reads the de-identified program files and writes two lists to `data/derived/` (both gitignored). It only
reads the source files. It is outside-only code: it never goes to Census, where the real participant list already
exists.

**The two lists**

- `participants_deidentified.parquet` (List 1) is the de-identified data and nothing synthetic: everyone, one row per person
  per trial, with an `in_window` flag (below). The Year Up PTC flag, site and cohort come from a file that is not
  de-identified, but nothing read from it is an identifier.
- `participants.parquet` (List 2) is List 1 cut to the people inside their program's sample window, plus one synthetic column,
  a fake `pik`. This is the file the rest of the build uses; the synthetic databank plants these people among its
  background population.
- The pik is the only synthetic field. Gender, race, age and earnings are not on either list: they live in the synthetic
  databank and are read back by pik in `demographics.py` and `income.py`.

**Columns in List 1** (List 2 adds `pik` as the first)

| Column | Meaning |
|---|---|
| `source_id` | the de-identified id, kept as text exactly as in the file (never passed through a number) |
| `program` | ERA, STED, WorkAdvance, SEIS, PACE or PTC |
| `site` | the program's site code (see sites below) |
| `enroll_year` | event year 0: the calendar year of random assignment |
| `treated` | 1 if assigned to the program, 0 if control |
| `birth_year` | the file's year of birth where it is valid, or a filled value (see birth year below) |
| `birth_year_raw` | the file's value as given, kept |
| `birth_year_filled` | True where `birth_year` was filled in |
| `age_flag` | True where the file's year gives an age at enrollment under 16 or over 80 |
| `in_window` | True where `enroll_year` is inside the program's sample window |

**Who counts as one person**

- A person is a `source_id` within a program. The same id in two programs is two people, because cross-program overlap
  cannot be checked in de-identified data.
- A `source_id` that appears more than once in a program (ERA, PACE, PTC) is kept once: the row with the earliest enrollment
  year, the first in the file on a tie. There is no other special handling of duplicates.
- A check stops the run if a Year Up contact is in both PACE and PTC (none is).

**Treatment status**

| Program | Treated (1) | Control (0) |
|---|---|---|
| ERA | either program arm (P1 or P2) | C |
| STED | O or P | C |
| WorkAdvance | E | C |
| SEIS | status 1 | status 0 |
| PACE | "PACE - Treatment" | "PACE - Control" |
| PTC | "IES RCT - Treatment" | "IES RCT - Control" |

Assignment status is never filtered on what happened later. Everyone assigned stays in, whatever their later status
(alumni, fired, waitlisted): the comparison is by assignment, not by who took part.

**Sites**

- Source codes are kept. WorkAdvance sites 1-4 are named PS, SN, TE, MS and SEIS sites 1-4 are named JVS, PS, WRTP, QP,
  following the OI summary-stats repo.
- ERA keeps the site codes in the data. LP is LA Reach for Success and LE is LA Enhanced Job Club, as in the paper's table.
- A program's trial is its program plus site, which matches the paper's program by site by cohort cells.

**STED Los Angeles: one trial**

- Los Angeles ran three arms: control, on-the-job training (O), paid work experience (P). It is one trial, site `LA`: treated
  is O or P, and the control group is listed once. This matches the paper's table, which pools Los Angeles, and no person is
  on two rows any more.

**Enrollment year (event year 0)**

| Program | Source |
|---|---|
| ERA | year of the random-assignment date |
| STED | year of the random-assignment date (checked against the file's own year column) |
| WorkAdvance | the file's random-assignment year |
| SEIS | year of the enrollment date; every value falls in 2003-2008, the reports' window |
| PACE | the cohort label's year minus one, for every cohort (e.g. "July 2015" becomes 2014) |
| PTC | the cohort label's year minus one, as PACE (the PTC report's calendar supports it) |

- PACE: the file has a cohort label, not the date of the lottery. The rule rests on the PACE reports, which describe the
  PACE period as "1/14-7/15 completion cohorts", a program of about 12 months, and intake from January 2013 to September 2014.
  The Year Up cohort labels (PACE and PTC) are graduation dates of a one-year program, so enrollment is the label minus
  one year. Documented in the script.
- No year is dropped from List 1. The windows below set `in_window`, and List 2 keeps only the people in window.

**Sample windows**

| Program | Window (enrollment year) | Outside the window |
|---|---|---|
| ERA | 2002-2004 | 5,127 (2000: 438, 2001: 4,689) |
| SEIS | 2003-2008 | 0 |
| WorkAdvance | 2011-2013 | 0 |
| STED | 2011-2016 | 0 |
| PACE | 2013-2014 | 0 |
| PTC | 2017-2019 | 0 |

- The ERA cut at 2002 stands for two reasons: wages begin in 1999, so 2000 and 2001 enrollees lack a full -3 to -1
  pre-window, and it mirrors the workforce project, which drops ERA years before 2002.
- WorkAdvance is 2011-2013, not the 2012-2013 of the one-line PDF summary: the 2014 WorkAdvance report says enrollment ran
  from June 2011 to June 2013.
- Each window is the evaluation's own cohorts as the source records them. PTC's is 2017-2019: its report's calendar
  (Exhibit B-7) puts the first classes at August 2017, so people derived as 2017 stay in.

**Year Up PTC**

- The flag is in the engagements file, which is not de-identified. Only five of its columns are read: the two keys, the RCT
  flag, the site and the cohort label. No name, address or other identifier is read, and none reaches either list.
- The trial is the flag at seven site-cohorts (BAL, BELLV, BMCC; OI's list). Its rows are matched to the de-identified Year Up
  file on the six-digit id and the engagement id: 621 flag rows, 621 matched, 0 unmatched, 553 people (the report has 552).

**Birth year**

- The file's year of birth is used when it is valid: a year the databank can hold (1900-2017) and an age at enrollment of
  16 to 80.
- Anything else is treated as missing. `birth_year` is filled so the person's age at enrollment equals their program's
  median age (the median over the program's valid rows), and `birth_year_filled` is True. We fill rather than drop so arm
  sizes stay intact.
- Impossible ages are flagged, never dropped: `age_flag` is True when the file's year gives an age under 16 or over 80, and
  the file's value stays in `birth_year_raw`. It catches 5 people, all ERA (four aged 0 to 14 enrolled in 2002, one aged 87
  enrolled in 2000, outside the window).
- All six sources give a year of birth, so no within-age-band draw was needed.

**The fake pik (List 2)**

- Nine characters: the 4-digit birth year, then a 5-digit number. The later `make_databank` script reads the birth cohort
  off the first four characters and plants the person in that cohort.
- The number is a seeded shuffle within the cohort, so the order of the source files does not show in it.
- Every pik is 190000000 or above. oi-build's generator stops at 11799, so the two never collide.
- Everyone is one person with one pik.

**How it runs**

- Polars (written for 1.44.2), lazy and lean: it scans, selects only the columns it needs, and reads every column as text so
  identifiers keep their exact characters.
- Seed 20261219 (the pik shuffle is the only random draw).
- A few plain checks stop the run with an error: nobody is on two rows, no Year Up contact is in both PACE and PTC, every pik
  is unique and nine digits, no pik belongs to two people, and STED's two year fields agree.
- The de-identified files live in the shared Dropbox, not in this repo. `filepaths.DEIDENTIFIED` is `data/raw/` unless the
  `WF_DEIDENTIFIED` environment variable points at the folder that holds the program folders. Nothing is copied.

### The synthetic databank: `code/build/synthetic_db/make_databank.py`

Started from `generators/generate_data.py`, the oi-build databank generator. It writes a general synthetic population
in the databank's own layout, `data/raw/partitioned/{cohort}/db_cohort{cohort}_taxyear{yr}.parquet` and
`data/raw/stacked/{yr}/`, with the people of List 2 planted among it. No treatment or enrollment year is in the bank:
those come from List 2.

- Every birth cohort from 1900 to 2017 holds 100 background people (`BACKGROUND_PER_COHORT`) and that cohort's
  participants, who keep their List 2 pik. Background piks are the birth year then 90000 up, a block above every
  participant's number.
- Everyone is drawn the same way: demographics with missing values and answers that differ across the 2000 census, the
  2010 census and the ACS; addresses; AGI by age; W-2 wages (78% of AGI, 12% of adult rows without a W-2), only in
  1999-2025; the rest of the return, including `wages_max`, `fica_wages` and `wage_sal`. People in cohorts before 1940 can
  die, and have no rows after; a participant is alive in their enrollment year. One row per tax year of the calendar
  (1969, 1974, 1979, 1984, 1989, 1994, 1995, then 1998-2025) from birth on. Seed 20261220.
- Parents, spouses and claiming are there behind `FAMILY`, off until the kids step.
- The fake treatment effect: each treated person's wages rise by their site's RCT estimate from the paper's table, in 2021
  dollars, taken into each year's dollars, from event year 1 on (year 0 is untreated). PTC uses the pooled 3,448 for all
  sites. The amount is divided by 0.88 (the share of rows with a W-2) so that the mean with no W-2 counted as zero recovers
  the estimate. The effect goes in before the W-2 columns built on wages are drawn, so they carry it.

### The wages step: `code/build/wages.py`

Started from `income.py`, which stays as copied. For each participant in the bank it sets the tax year =
`enroll_year` + `event_year`, keeps tax years 1999 to 2025 up to the bank's death date, and writes one row per person per
event year to `data/derived/wages_panel.parquet`. Earnings follow the paper's section II.B.

- Event years: the build keeps -5 to 12 (`event_window=[-5, 12]` on the wages line of `metafile.py`). Figure 1 panels A
  and B show -4 to 10 (2010 to 2024, year 0 shown as 2014); C and D are in calendar years. The pre-period is -3 to -1, the
  outcome years 2 to 5.

- The wage column is one constant, `WAGE_COL = "wages"`, and the wages years are `WAGES_START = 1999` to `WAGES_END = 2025`.
  `wages` is the person's own W-2 wages, summed over employers.
- Every year 1999 to 2025 counts: a year with no W-2 is 0 (`wages_missing` marks it), whether or not the bank has a row.
- Years after a death have no row.
- Wages are also written in 2025 dollars, top-coded at $200,000 a year (`wages_real`), as in the paper. The CPI-U
  table is fixed in `cpi.py`; nothing is fetched.

### Folders and paths

- `results/` holds both the tables and the figures the analysis writes (there is no separate figures folder). `paper/`
  holds the LaTeX: `results.tex` assembles `results/` into the PDF, and `how_it_works.tex` is the plain-language document.
- `filepaths.py` points both `results` and `figures` at `results/`. A debug run writes under `results/debug/` and
  `data/derived/debug/`.
- `results/`, `data/raw/` and `data/derived/` are gitignored, with a `.gitkeep` so the empty folders exist. In `paper/`, the
  `.tex` files are tracked and the build artifacts (`.aux`, `.out`, `.pdf`, `.log`) are not.
- The ire-coding skill lives in `.claude/skills/ire-coding/` and is gitignored: it describes the real databank and carries
  a colleague's personal paths, so it stays local. Other skills added under `.claude/skills/` are tracked.

### Commits

Short one-line messages, no co-author trailer. Commit only when asked, and do not push unless asked.

### What the analysis shows (paper/results.pdf)

- **Table 1:** the participants by program, treated and control, then All: N, % female, race, age, pre-program earnings
  (mean W-2 over the pre-period).
- **Table 2:** mean W-2 over the outcome years, treated minus control per program-site cell, weighted by number treated.
- **Figure 1:** the paper's four panels: Year Up PACE levels (A) and effect (B) in event time, Per Scholas (C) and LA Paid Work
  Experience (D) in calendar years. Raw means with 95% intervals, the same people in every year. The paper's DML series are
  not drawn.

## Running it

```bash
pip install -r code/build/requirements.txt
export WF_DEIDENTIFIED=".../workforce_training/data/raw"
python code/build/metafile.py
```

The metafile's `SYNTHETIC` setting: `"if missing"` makes the participant lists and the synthetic bank the first time (each
person once, since `data/` is not in git), `"remake"` makes them again after a change in `synthetic_db/`, `None` inside.
The two scripts in `synthetic_db/` also run on their own. Every path starts at the project root, so this runs from any
folder.

## Status

Scaffolded from oi-build (`templates/new_project.py`). The build metafile has one line (wages). The analysis scripts are
not written yet.

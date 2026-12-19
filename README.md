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
  build/              Python scripts: metafile.py runs income.py and demographics.py (oi-build copies, with
                      utilities.py, db_schema.py, build_plan.py); filepaths.py and make_participants.py
                      are ours
  analysis/           scripts for the summary table and the impact figure; to be written
  REQUEST.md          the user's requests, in their words, each marked built or not
  DECISIONS.md        every choice, numbered, with who decided it and where it is used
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

Every copied file starts with a line saying it came from oi-build. We do not edit copies; if a script needs
a change, the change is marked under that line. Disclosure (release from inside Census) is not part of this
stage: the build runs on a synthetic databank on the outside.

## Rules for the outside

- Only synthetic data is ever committed or referenced. No raw tax variable names, values or counts appear in
  code comments, docs, commit messages or issues.
- `results/` and `data/` never enter version control.

## Decisions so far

What we have settled for the code written up to now. Anything not listed here is still open (see the end). The numbered
record is `code/DECISIONS.md`, with the user's requests in `code/REQUEST.md`; the code carries `# choice N` on the lines
that use a choice. The rules for writing code here are in `.claude/skills/project-code-rules/SKILL.md`.

### Which RCTs are in

Five randomized trials, the ones that are clearly randomized and whose de-identified files carry the assignment:

- ERA
- STED
- WorkAdvance
- SEIS
- Year Up PACE

Held back as pending, not in the lists yet: Merit America (in GCCF), MLT, Year Up's PTC and Mini experiments, BottomLine and
ActivateWork. Reasons differ: the randomization is undocumented, the flag is not in the de-identified file, the data is
not synced, or (Merit, MLT) enrollment is too recent for the follow-up years the outcome needs.

### The participant list: `code/build/make_participants.py`

The script reads the de-identified program files and writes two lists to `data/derived/` (both gitignored). It only
reads the source files. It is outside-only code: it never goes to Census, where the real participant list already
exists.

**The two lists**

- `participants_deidentified.parquet` (List 1) is the de-identified data and nothing synthetic. One row per person per trial.
- `participants.parquet` (List 2) is List 1 plus one synthetic column, a fake `pik`. This is the file the rest of the build uses.
- The pik is the only synthetic field. Gender, race, age and earnings are not on either list: they live in the synthetic
  databank and are read back by pik in `demographics.py` and `income.py`.

**Columns in List 1** (List 2 adds `pik` as the first)

| Column | Meaning |
|---|---|
| `source_id` | the de-identified id, kept as text exactly as in the file (never passed through a number) |
| `program` | ERA, STED, WorkAdvance, SEIS or PACE |
| `site` | the program's site code (see sites below) |
| `enroll_year` | event year 0: the calendar year of random assignment |
| `treated` | 1 if assigned to the program, 0 if control |
| `birth_year` | the file's year of birth, or a filled value (see birth year below) |
| `birth_year_filled` | True where `birth_year` was filled in |
| `age_flag` | True where age at enrollment is under 16 or over 80 |

**Who counts as one person**

- A person is a `source_id` within a program. The same id in two programs is two people, because cross-program overlap
  cannot be checked in de-identified data.
- A `source_id` that appears more than once in a program (ERA, PACE) is kept once: the row with the earliest enrollment
  year, the first in the file on a tie. There is no other special handling of duplicates.
- The one exception is STED Los Angeles (below).

**Treatment status**

| Program | Treated (1) | Control (0) |
|---|---|---|
| ERA | either program arm (P1 or P2) | C |
| STED | O or P | C |
| WorkAdvance | E | C |
| SEIS | status 1 | status 0 |
| PACE | "PACE - Treatment" | "PACE - Control" |

Assignment status is never filtered on what happened later. Everyone assigned stays in, whatever their later status
(alumni, fired, waitlisted): the comparison is by assignment, not by who took part.

**Sites**

- Source codes are kept. WorkAdvance sites 1-4 are named PS, SN, TE, MS and SEIS sites 1-4 are named JVS, PS, WRTP, QP,
  following the OI summary-stats repo.
- ERA keeps the site code in the data (LP) even though OI's summary table labels it differently.
- A program's trial is its program plus site, which matches the paper's program by site by cohort cells.

**STED Los Angeles: two trials, one control group**

- Los Angeles ran three arms: control, on-the-job training (O), paid work experience (P). It is split into two trials,
  site `LA-OJT` (O versus control) and site `LA-PWE` (P versus control), the way OI's summary-stats repo does it.
- The control group is listed under both trials but is the same people, with one pik each. It is the only place a person
  is on two rows. `program` stays "STED".

**Enrollment year (event year 0)**

| Program | Source |
|---|---|
| ERA | year of the random-assignment date |
| STED | year of the random-assignment date (checked against the file's own year column) |
| WorkAdvance | the file's random-assignment year |
| SEIS | year of the enrollment date; every value falls in 2003-2008, the reports' window |
| PACE | the cohort label's year minus one, for every cohort (e.g. "July 2015" becomes 2014) |

- PACE: the file has a cohort label, not the date of the lottery. The rule rests on the PACE reports, which describe the
  PACE period as "1/14-7/15 completion cohorts", a program of about 12 months, and intake from January 2013 to September 2014.
  That the label is a completion month is inferred from the report, not confirmed in the file, and the roughly 12-month
  lead for July cohorts is an assumption. Documented in the script.
- No ERA years are dropped. OI's own ERA count script drops years before 2002 without saying why; we keep them and carry the
  year so they can be filtered later.

**Birth year**

- The file's year of birth is used whenever it is a year the databank can hold (1900-2017).
- Where it is missing or outside that range, `birth_year` is filled so the person's age at enrollment equals their
  program's median age (the median is taken over the rows with a usable year, within the program), and
  `birth_year_filled` is True. We fill rather than drop so arm sizes stay intact.
- Implausible ages are flagged, never dropped: `age_flag` is True when age at enrollment is under 16 or over 80. It is
  set only for rows with a real year of birth, so a filled row is never flagged.
- Under-18s stay in. Only the age at enrollment is used, to place them in a cohort.
- All five files give an exact year of birth, so no within-age-band draw was needed.

**The fake pik (List 2)**

- Nine characters: the 4-digit birth year, then a 5-digit number. The later `make_databank` script reads the birth cohort
  off the first four characters and plants the person in that cohort.
- The number is a seeded shuffle within the cohort, so the order of the source files does not show in it.
- Every pik is 190000000 or above. oi-build's generator stops at 11799, so the two never collide.
- Everyone is one person with one pik, including STED's Los Angeles control group on its two rows.

**How it runs**

- Polars (written for 1.44.2), lazy and lean: it scans, selects only the columns it needs, and reads every column as text so
  identifiers keep their exact characters.
- Seed 20261219 (the pik shuffle is the only random draw).
- A few plain checks stop the run with an error: nobody is on two rows except the STED Los Angeles control, no one is in
  the same trial twice, every pik is unique and nine digits, no pik belongs to two people, and STED's two year fields agree.
- The de-identified files live in the shared Dropbox, not in this repo. The script reads `data/raw/{Program}/` unless the
  `WF_DEIDENTIFIED` environment variable points at the folder that holds the program folders. Nothing is copied.

### Folders and paths

- `results/` holds both the tables and the figures the analysis writes (there is no separate figures folder). `paper/`
  will hold the LaTeX that assembles `results/` into the PDF; it is empty for now.
- `filepaths.py` points both `results` and `figures` at `results/`. A debug run writes under `results/debug/` and
  `data/derived/debug/`.
- `results/`, `data/raw/` and `data/derived/` are gitignored, with a `.gitkeep` so the empty folders exist. In `paper/`, the
  `.tex` files are tracked and the build artifacts (`.aux`, `.out`, `.pdf`, `.log`) are not.
- The ire-coding skill lives in `.claude/skills/ire-coding/` and is gitignored: it describes the real databank and carries
  a colleague's personal paths, so it stays local. Other skills added under `.claude/skills/` are tracked.

### Commits

Short one-line messages, no co-author trailer. Commit only when asked, and do not push unless asked.

### Still open

- Whether the pending RCTs (Merit, MLT, PTC and Mini, BottomLine, ActivateWork) join, and how Merit's treatment arms are defined.
- The confirmations the lists rest on: that SEIS's enrollment date is the assignment date, and that PACE's cohort label is
  a completion month.
- Everything after the lists: the synthetic databank (size per cohort, income and the baked-in treatment effect), the
  `metafile.py` run lines (cohorts, income years, AGI versus W-2 earnings, real dollars), the analysis scripts, the PDF and the
  plain-language document.

## Running it

```bash
pip install -r code/build/requirements.txt
python code/build/make_participants.py   # de-identified files -> data/derived/participants*.parquet (outside only)
python code/build/metafile.py            # data/raw -> data/derived
```

## Status

Scaffolded from oi-build (`templates/new_project.py`). The build and analysis metafiles have no lines yet:
the cohorts, income years, and specifications are open choices to be settled before they are written.

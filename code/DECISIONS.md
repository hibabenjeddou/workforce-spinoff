# DECISIONS

Every choice in the project: what was chosen, who decided it, and where it is used. A choice is any value the user did not give
that could change a number in the results. The number is fixed: a choice is never renumbered, and a dropped one stays as a
row marked withdrawn. The code carries the number (`# choice 7`) on the line that uses it.

"Decided by" is the user and where they said it (R-numbers are in `code/REQUEST.md`), or OPEN: my pick, not yet answered.
An OPEN choice is listed again every time work on it is reported, and is only closed by the user.

## The participant list (`code/build/make_participants.py`)

| # | choice | value | decided by | used in |
|---|---|---|---|---|
| 1 | which RCTs are in the lists | ERA, STED, WorkAdvance, SEIS, PACE | user (R4: "only keep the obvious de-identified rcts"); the five are named by me, no objection | make_participants.py: the five program blocks |
| 2 | RCTs held pending, not in the lists | Merit America (GCCF), MLT, Year Up PTC and Mini, BottomLine, ActivateWork | user (R4: "the others keep pending") | not in the script |
| 3 | treatment status per program | ERA P1 or P2 is treated, C is control; STED O or P treated, C control; WorkAdvance E treated, C control; SEIS status 1 treated, 0 control; PACE "PACE - Treatment" treated, "PACE - Control" control | OPEN: my pick, following OI's summary-stats repo and the files' own codes | make_participants.py: each program block, `treated` |
| 4 | who is one person | a person is a source id within a program; the same id in two programs is two people | OPEN: my pick, because overlap across programs cannot be checked | make_participants.py: STACK and LIST 2 sections |
| 5 | an id that appears more than once in a program | one row per id, no other special handling; the row with the earliest enrollment year is kept, the first in the file on a tie | user for one row per id with no special handling (R12, R8); the earliest-year tie-break is OPEN: my pick | make_participants.py: STACK section |
| 6 | STED Los Angeles | two trials, LA-OJT (O and control) and LA-PWE (P and control), the control group listed under both and one person with one pik; `program` stays STED and the trial is in `site` | user for the shared control being in two trials with a single pik (R12); the split and the site names are OPEN: my pick, following OI | make_participants.py: STED LOS ANGELES section |
| 7 | site codes | the source code; WorkAdvance 1-4 named PS, SN, TE, MS; SEIS 1-4 named JVS, PS, WRTP, QP; ERA keeps LP | OPEN: my pick, names from OI's summary-stats repo | make_participants.py: WA_SITES, SEIS_SITES, the blocks |
| 8 | enrollment year: ERA, STED, WorkAdvance, SEIS | ERA and STED: year of the assignment date; WorkAdvance: its random-assignment year; SEIS: year of `enrolldate` | user (R12; SEIS checked in R10) | make_participants.py: each program block, `enroll_year` |
| 9 | enrollment year: PACE | the cohort label's year minus one, for every cohort; the label is read as a completion month (inferred from the reports, not confirmed in the file) | user (R12; basis checked in R11) | make_participants.py: the PACE block |
| 10 | ERA years before 2002 | kept; the year is carried so they can be filtered later | OPEN: my pick (OI's own ERA count script drops them and gives no reason) | make_participants.py: the ERA block has no year filter |
| 11 | who stays in | everyone assigned, whatever their later status; nobody is filtered on what happened after assignment | OPEN: my pick | make_participants.py: no filter on status |
| 12 | birth year used | the file's year of birth when it is a year the databank can hold, 1900 to 2017 | user for using the file's year of birth (R12); the 1900-2017 range is OPEN: my pick, taken from the oi-build generator's cohorts | make_participants.py: COHORT_MIN, COHORT_MAX |
| 13 | birth year when missing or out of range | the year that gives the program's median age at enrollment, the median taken over that program's rows with a usable year and rounded | user for the median-age placement of impossible birth years (R7) and for PACE's missing ones (R12); extending it to missing years in ERA and STED, and to the rounding, is OPEN: my pick | make_participants.py: BIRTH YEAR section |
| 14 | implausible ages | flagged, never dropped: age at enrollment under 16 or over 80; under-18s otherwise stay in | user (R12) | make_participants.py: AGE_MIN, AGE_MAX |
| 15 | extra columns on the lists | `birth_year_filled` and `age_flag` are written to both lists, which the user's column list did not include | OPEN: my pick, needed to flag rather than drop | make_participants.py: LIST 1 |
| 16 | the fake pik | nine characters: the four-digit birth year, then a five-digit number that is a seeded shuffle within the cohort; seed 20261219 | user for a pik that encodes the birth cohort and for seeding every draw (R12); the format and the seed value are OPEN: my pick | make_participants.py: LIST 2 section, SEED |

## The repo

| # | choice | value | decided by | used in |
|---|---|---|---|---|
| 17 | data kept out of git | `data/raw/` and `data/derived/` are gitignored, so the participant lists are never committed | user (R2, R9) | .gitignore |
| 18 | output folders | `results/` holds tables and figures, `paper/` holds the LaTeX, replacing `output/` | user (R13) | filepaths.py, .gitignore, the READMEs |
| 19 | the ire-coding skill | kept local, gitignored; other skills added later are tracked | user (R16) | .gitignore |
| 20 | commits | one short line, no co-author trailer, only when asked, no push unless asked | user (R15, R14) | every commit |

# DECISIONS

Every choice in the project, one line each: the choice, who decided it (user and request number, or OPEN: my pick, not yet
answered), and where it is used. Numbers are fixed; a dropped choice stays, marked withdrawn. The code carries the number
(`# choice 7`) on the line that uses it.

## The participant lists (`synthetic_db/make_participants.py`)

1. RCTs in the lists: ERA, STED, WorkAdvance, SEIS, Year Up PACE, Year Up PTC. User (R4, R25). Program blocks.
2. Out of scope for now: Merit America, GCCF, MLT, Year Up Mini, BottomLine, ActivateWork (see Later). User (R4, R28).
3. Treated: ERA P1/P2, STED O/P, WorkAdvance E, SEIS 1, PACE "PACE - Treatment"; the rest control. OPEN: my pick. Program blocks.
4. One person = one source id within a program. OPEN: my pick. STACK, LIST 2.
5. Repeated id in a program: keep the earliest enrollment year, first in file on a tie. User (R8, R12); tie-break OPEN. STACK.
6. STED LA: one site, arms pooled for the tables; column `arm` (P = PWE, O = OJT, control null); Figure 1 uses PWE and the LA control. User (R25, R35). STED block.
7. Site codes: source codes; WorkAdvance PS/SN/TE/MS, SEIS JVS/PS/WRTP/QP, ERA keeps LP. OPEN: my pick. WA_SITES, SEIS_SITES.
8. Enrollment year: assignment year (ERA, STED), random-assignment year (WorkAdvance), year of enrolldate (SEIS). User (R10, R12). Program blocks.
9. Enrollment year, PACE: cohort label year minus one (labels are graduation dates). User (R12, R28). PACE block.
10. ERA before 2002: kept in List 1 with in_window False, out of List 2 (5,127 people; no full pre-window). User (R24, R25). WINDOWS.
11. Everyone assigned stays in; no filter on later status. OPEN: my pick.
12. Birth year: the file's, if within 1900-2017 and age at enrollment 16-80; the bank holds the same cohorts. User (R12, R29); the range OPEN. BIRTH YEAR, make_databank.py COHORTS.
13. Birth year missing or invalid: the program's median age at enrollment, rounded. User (R7, R12, R29); ERA/STED and rounding OPEN. BIRTH YEAR.
14. Ages under 16 or over 80 flagged (age_flag), raw kept in birth_year_raw, treated as missing: 5 people, all ERA. User (R12, R29). AGE_MIN, AGE_MAX.
15. Extra List 1 columns: birth_year_raw, birth_year_filled, age_flag, in_window. OPEN: my pick. LIST 1.
16. Fake pik: four-digit birth year plus a seeded five-digit shuffle within cohort; seed 20261219. User (R12); format OPEN. LIST 2, SEED.

## The repo

17. data/raw and data/derived git-ignored. User (R2). .gitignore.
18. results/ for tables and figures, paper/ for the LaTeX. User (R13). filepaths.py.
19. The ire-coding skill stays local and git-ignored. User. .gitignore.
20. Commits: one short line, no trailer, only when asked; no push unless asked. User.

## The synthetic bank and the event study

21. Synthetic participants are the de-identified rows with a fake pik, not made-up people. User (R22, R23).
22. The bank is a general synthetic population: 100 background people per birth cohort, 1900-2017, with the List 2 participants planted among them. User (R41). make_databank.py BACKGROUND_PER_COHORT.
23. Income data long, one row per person per tax year; event year worked out in the build. User (R22, R23).
24. Outcome: W-2 wages; AGI out of scope. User (R24). wages.py.
25. Pre-program earnings: mean over event years -3 to -1, covered for everyone. User (R24, R28). tables.py.
26. Windows: ERA 2002-04, SEIS 2003-08, WorkAdvance 2011-13, STED 2011-16, PACE 2013-14, PTC 2017-19; one program per person. User (R24, R25, R28). WINDOWS.
27. Event study: event year 0 = enrollment; raw means in levels and raw treated minus control; no normalization or regression. User (R24, R28, R35). Analysis.
28. Stacked panel long, keyed by (pik, event_year). User (R24). wages.py.
29. Bank calendar: 1969, 1974, ..., 1994, 1995, then 1998-2025. User (R24). db_schema.py YEARS.
30. W-2 wages cover 1999-2025 (WAGES_START, WAGES_END); the bank has wages only in those years. User (R24). wages.py, make_databank.py.
31. Each tax year maps to its own event year; every participant in the bank has a row for each event year in the window whose tax year is 1999-2025, with or without a bank row (the paper's II.B). User (R24, R42); a participant with no bank record at all is out, OPEN: my pick. wages.py.
32. Wages column: `wages`, W-2 wages summed over employers (the paper's II.B); one constant WAGE_COL. User (R25, R42). wages.py.
33. wages.py is a new module started from income.py; the copy stays as copied. OPEN: my pick.
34. A year with no W-2, null wages or no bank row, counts as 0 (wages_missing marks it) (the paper's II.B). User (R25, R42). wages.py.
35. Dollars: 2025, CPI-U fixed table (cpi.py); annual wages top-coded at $200,000 before averaging. User (R35). cpi.py, wages.py, metafile.py.
36. Panel keeps event years -5 to 12, enough for every Figure 1 year of every person (C and D are calendar years). User (R28, R35); +12 OPEN. metafile.py.
37. Figure 1 as the paper's: A PACE in event time, year 0 shown as 2014, 2010-2024; B its treated minus control; C SEIS Per Scholas, calendar 2001-2015; D LA PWE, calendar 2009-2024; shaded years 2014, 2005, 2013; raw means, 95% CI (1.96 SE); no DML series. User (R35, R40). figure1.py.
38. Year Up PTC: RCT-flag rows at OI's seven site-cohorts, matched to the de-identified file (621 of 621; 553 people). User (R25); site-cohort set and dedupe OPEN. PTC block.
39. Enrollment year, PTC: cohort label year minus one, as PACE. User (R28). PTC block.
40. Planted effect: each site's RCT estimate (2021 dollars) to each tax year's dollars, added to treated wages from event year 1. User (R25, R35). make_databank.py, effects.py.
41. ERA LP is LA Reach for Success, LE is LA Enhanced Job Club; codes kept. User (R25).
42. Outcome window: mean W-2 over event years 2 to 5. User (R28). tables.py.
43. Bank draws: the oi-build generator's (generators/generate_data.py): demographics with missing values and answers that differ across the 2000 census, 2010 census and ACS, addresses, AGI by age, wages 78% of AGI with 12% of adult rows without a W-2, the rest of the return, deaths in cohorts before 1940; seed 20261220. User (R41); the draws OPEN. make_databank.py.
44. Planted effect divided by 0.88 (share with a W-2) so the mean with zeros recovers it. OPEN: my pick. make_databank.py.
45. Bank written in the databank's layout: data/raw/partitioned/{cohort}/db_cohort{cohort}_taxyear{yr}.parquet and data/raw/stacked/{yr}/. User (R41). make_databank.py.
46. From the non-de-identified Year Up file only the two keys, PTC flag, site and cohort label are read; no identifiers. User (R25). PTC block.
47. Real databank column names stay as in db_schema.py. User.
48. Unused code cut from our utilities.py and filepaths.py copies; utilities keeps the parent-link constants, SOURCE_WIDTH and dob, which the bank uses. User (R41). `# changed for this project`.
49. code/build layout: synthetic_db/ for the synthetic inputs, one metafile (SYNTHETIC setting), every path in filepaths.py; db_schema.py holds the full bank schema; the pipeline does not call generators/. User (R31-R34, R41).

## The analysis (`code/analysis/tables.py`)

50. Table 1: per program treated and control side by side, then one All column; N, % female, race, age, pre-program earnings. User (R36, R37).
51. Gender, race, Hispanic origin from the bank via demographics.py, most common value. User (R36); most_common OPEN. metafile.py.
52. Race groups: Hispanic first, then white, Black, other. OPEN: my pick. RACE.
53. Table 2: treated minus control per program-site cell (37 cells, PTC one, LA pooled), weighted by number treated (as the workforce-training repo's clean_disclosures.py); no All row. User (R36, R37). tables.py.
54. Age at enrollment: enroll_year minus the bank's birth year. OPEN: my pick. wages.py, tables.py.
55. Analysis in Python, run by the metafile after the build, not in debug. User (R35). metafile.py.
56. STED's gap above its planted effect comes from the STED file's own age imbalance (treated 0.26 years older, 0.62 at LA); not adjusted for. User (R38).
57. Zero-effect check, run once and not kept (every planted effect zero, same seed): recovered minus zero-effect vs planted, 2025 dollars: ERA 279/280, SEIS 4,000/4,018, WorkAdvance 4,596/4,649, STED 1,097/1,103, PACE 9,567/9,595, PTC 4,085/4,097, all within about 1%. User (R38, R41).
58. Results PDF: paper/results.tex puts Tables 1, 2 and Figure 1 together; the metafile runs pdflatex. User (R40). metafile.py.
59. Background piks: the birth year, then 90000 up, a block above every participant's number; every pik is checked unique. User (R41); the block start OPEN. make_databank.py BACKGROUND_FIRST.
60. Parents, spouses and claiming are in the bank behind FAMILY, off until the kids step. User (R41). make_databank.py FAMILY.
61. Every participant is alive in their enrollment year; a death the generator draws at or before it is not used. OPEN: my pick. make_databank.py birth_and_death.
62. The W-2 columns built on wages (wages_max, w2_form_count, fica_wages, wage_sal) are drawn after the planting, so they carry the effect. User (R41). make_databank.py.
63. Tax years after the bank's death date have no row; the year of death counts. User (R42); OPEN: the paper is silent on deaths. wages.py.

## Known differences to close later

- The paper's cell estimates add strata fixed effects within a site (its footnote 17).

## Later (out of scope for the first pass)

- Year Up Mini: no control group (regular vs augmented); flag `Mini_Experiment_Group` in the PTC engagements file.
- Merit America, GCCF, MLT, BottomLine, ActivateWork: too recent to observe the participants' kids. Open: Merit/GCCF group codes and assignment date; MLT `ra_code`; BottomLine data missing; ActivateWork has no assignment field.
- The kids step: FAMILY on in the bank, then parent-based percentile ranks and the link to kids.
- A tax-return earnings measure (wage_sal, equal to wages in the bank) only matters if a robustness check ever wants it.

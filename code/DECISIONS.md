# DECISIONS

One line per choice: what, who decided (user and request, or OPEN: my pick), where. Code tags it `# choice N`. Numbers
are never reused; a gap is a removed row.

## Participant lists (`synthetic_db/make_participants.py`)

1. RCTs: ERA, STED, WorkAdvance, SEIS, Year Up PACE, Year Up PTC. User (R4, R25).
2. Out of scope: Merit America, GCCF, MLT, Year Up Mini, BottomLine, ActivateWork. User (R4, R28).
3. Treated: ERA P1/P2, STED O/P, WorkAdvance E, SEIS 1, PACE "PACE - Treatment"; the rest control. OPEN.
4. One person = one source id within a program. OPEN.
5. Repeated id in a program: earliest enrollment year, first in file on a tie. User (R8, R12); tie-break OPEN.
6. STED LA: one site, arms pooled; `arm` column (PWE, OJT, control null). User (R25, R35).
7. Site codes as in the source; WorkAdvance PS/SN/TE/MS, SEIS JVS/PS/WRTP/QP. OPEN.
8. Enrollment year: assignment year (ERA, STED, WorkAdvance), enrollment-date year (SEIS). User (R10, R12).
9. Enrollment year, PACE: cohort label year minus one. User (R12, R28).
10. ERA before 2002: in List 1 with in_window False, out of List 2. User (R24, R25).
11. Everyone assigned stays in. OPEN.
12. Birth year: the file's, if 1900-2017 and age at enrollment 16-80; the bank holds the same cohorts. User (R12, R29); range OPEN.
13. Birth year missing or invalid: the program's median age at enrollment, rounded. User (R7, R12, R29); rounding OPEN.
14. Age under 16 or over 80: age_flag set, raw value in birth_year_raw, treated as missing. User (R12, R29).
15. Extra List 1 columns: birth_year_raw, birth_year_filled, age_flag, in_window. OPEN.
16. Fake pik: birth year plus a seeded five-digit shuffle within cohort; seed 20261219. User (R12); format OPEN.
26. Windows: ERA 2002-04, SEIS 2003-08, WorkAdvance 2011-13, STED 2011-16, PACE 2013-14, PTC 2017-19. User (R24, R25, R28).
38. PTC: RCT flag at OI's seven site-cohorts, matched to the de-identified Year Up file. User (R25); site-cohorts OPEN.
39. Enrollment year, PTC: as PACE. User (R28).
46. From the non-de-identified Year Up file, only the two keys, PTC flag, site and cohort label are read. User (R25).

## Synthetic bank (`synthetic_db/make_databank.py`)

21. Participants are the de-identified rows with a fake pik. User (R22, R23).
22. 100 background people per birth cohort, 1900-2017, with the participants among them. User (R41).
23. One row per person per tax year. User (R22, R23).
29. Tax years: 1969, 1974, ..., 1994, 1995, 1998-2025. User (R24).
40. Planted effect: the site's RCT estimate (2021 dollars, in each year's dollars), added to treated wages from event year 1. User (R25, R35).
41. ERA LP = LA Reach for Success, LE = LA Enhanced Job Club. User (R25).
43. Draws: the oi-build generator's; seed 20261220. User (R41); draws OPEN.
44. Planted effect divided by 0.88, the share of rows with a W-2. OPEN.
45. Written in the databank's layout (partitioned/, stacked/). User (R41).
59. Background piks: birth year, then 90000 up. User (R41); start OPEN.
60. Parents, spouses and claiming behind FAMILY, off. User (R41).
61. Participants are alive in their enrollment year. OPEN.

## Wages (`wages.py`)

24. Outcome: W-2 wages. User (R24).
30. W-2 wages cover 1999-2025. User (R24).
31. A row for every event year in the window with a tax year in 1999-2025 (paper II.B). User (R24, R42); a participant missing from the bank is out, OPEN.
32. `wages`: W-2 wages summed over employers (paper II.B). User (R25, R42).
34. A year with no W-2 is 0, marked by wages_missing (paper II.B). User (R25, R42).
35. 2025 dollars (CPI-U, fixed table); annual wages top-coded at $200,000. User (R35).
36. Event years -5 to 12. User (R28, R35); +12 OPEN.
63. No row after the bank's death year. User (R42); OPEN: the paper is silent on deaths.

## Analysis (`code/analysis/`)

25. Pre-period: mean W-2 over event years -3 to -1. User (R24, R28).
27. Event year 0 = enrollment; raw means, treated minus control; no normalization or regression. User (R24, R28, R35).
37. Figure 1 as the paper's: A PACE, year 0 shown as 2014, 2010-2024; B treated minus control; C SEIS Per Scholas, 2001-2015; D LA PWE and LA control, 2009-2024; 95% CI; no DML series. User (R35, R40).
42. Outcome: mean W-2 over event years 2 to 5. User (R28).
50. Table 1: treated and control per program, then All; N, % female, race, age, pre-program earnings. User (R36, R37).
51. Gender, race, Hispanic origin: a person's most common value in the bank. User (R36); most_common OPEN.
52. Race groups: Hispanic, then white, Black, other. OPEN.
53. Table 2: treated minus control per program-site cell (37), weighted by number treated; no All row. User (R36, R37).
54. Age at enrollment: enroll_year minus the bank's birth year. OPEN.
58. paper/results.tex assembles the results PDF. User (R40).

## Known gaps

- The paper's cell estimates add strata fixed effects within a site (footnote 17).

## Later

- Year Up Mini: no control group.
- Merit America, GCCF, MLT, BottomLine, ActivateWork: too recent to observe the participants' kids.
- The kids step: FAMILY on, parent-based percentile ranks, the link to kids.
- A tax-return earnings measure (wage_sal) only matters if a robustness check wants it.

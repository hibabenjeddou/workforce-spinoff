# REQUEST

The user's requests that bear on the code and the repo, one line each, in order, with what came of them. Numbers are fixed.

- R1: plan the synthetic bank, the participant list, the build and the analysis for a PDF of results and a plain-language doc for Matt. Built so far: lists, bank, wages, Tables 1 and 2.
- R2: keep data git-ignored; go through all the raw data to find the RCTs. Done (choice 17).
- R3: first build only the participant list from the de-identified data. Done (R12).
- R4: keep only the obvious de-identified RCTs, pool where they pool. Done (choices 1, 2).
- R6: the list feeds only cohort placement into the bank; demographics and earnings come from the bank. Done.
- R7: impossible birth years go to the median age. Done (choice 13).
- R8: no special handling for repeated ids. Done (choice 5).
- R10: check SEIS enrolldate, the PACE year rule and the age columns (read-only). Done (choices 8, 12).
- R11: find PACE's randomization timing in the report (read-only). Done (choice 9).
- R12: write make_participants.py: List 1 de-identified, List 2 with a fake pik; lean Polars conventions. Done.
- R13: add the ire-coding skill; replace output/ with results/ and paper/. Done (choices 18, 19).
- R17: summarize the decisions so far in the README. Done.
- R18: add the project-code-rules skill, REQUEST.md and DECISIONS.md. Done.
- R21: real participants with fake piks, or fully fake people? Decided (choice 21).
- R22: no background people; long data. Decided (choices 22, 23).
- R23: keep parents/spouses and wages for later; add pre-period gaps. Done (choice 25, Later).
- R24: the wages event study spec: windows, event years, calendar, wages from 1999. Done (choices 24-31).
- R25: ERA flag not drop, WorkAdvance from 2011, STED LA pooled, add PTC, WAGE_COL, missing wages, planted effects. Done (choices 10, 26, 32-34, 38-41).
- R28: outcome window 2-5, no normalization, scope six programs, Year Up labels are graduation dates. Done (choices 2, 9, 27, 39, 42).
- R29: impossible birth years use the median-age fallback. Done (choices 12-14).
- R31: reorganize code/build; cut comments. Done (choice 49).
- R32: cut comments that state what everyone here knows. Done.
- R33: rename synthetic/ to synthetic_db/; report the paper's Figure 1. Done.
- R34: one metafile for build and analysis; the synthetic inputs once per person. Done (choice 49).
- R35: match the paper: 2025 dollars and top-code, Figure 1 one trial per panel, LA arm column, raw means; analysis in Python. Done (choices 6, 35, 37).
- R36: Table 1 (participants, with race) and Table 2 (effects) as LaTeX. Done (choices 50-55).
- R37: Table 2 by cell weighted by number treated, no All row; Table 1 All as one column. Done (choices 50, 53).
- R38: STED explanation; a placebo check; checkpoint commit. Done (choices 56, 57); the placebo code and the planted column were dropped to keep it lean, and real demographics in the bank were dropped.
- R39: from now on one line per decision and per request. Done.
- R40: Figure 1 panels copied exactly from the paper, and the results PDF in paper/. Done (choices 6, 36, 37, 58); the DML series cannot be drawn.
- R41: one synthetic generator: the oi-build generator as the bank, our participants and planted effects on top; generators/ left as committed. Done (choices 22, 30, 43, 45, 48, 49, 57, 59-62).
- R42: earnings per the paper's II.B: every year 1999-2025 in the window counts, no W-2 is $0; years after a death out (open); wage_sal accepted as is. Done (choices 31, 32, 34, 63).

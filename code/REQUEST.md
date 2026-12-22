# REQUEST

The user's requests that bear on the code and the repo, in their words, in the order they were made. Each is marked built or
not built. Questions that were answered in chat and left no code behind are not listed. Messages pasted from a longer brief keep
their own line breaks. Numbers are fixed: a request is never renumbered.

## R1

```text
This repo (workforce-spinoff) builds two things for Matt, entirely on synthetic
("outside") data:

  1. A PDF of results: a summary-stats table describing the RCT participants
     (count, gender, age, pre-program earnings) and a figure showing the
     treatment-vs-control effect on adults' income.
  2. A short written doc explaining, in plain language, how the code produces
     those results.

We now have the real inputs synced locally:
  - The de-identified workforce program data that was sent to us (in the OI
    Dropbox, under data/raw) — this is our source for who was in each RCT, their
    site, enrollment year, and treatment status.
  - The original RCT evaluation reports (in the workforce_training/program_reports
    folder) — background on each program.

Don't write or change any code yet. I want a PLAN first.

Please do this:
  1. Look at the de-identified data: what files, what each row is, what columns
     exist (list the column names), how treatment/control and site/program are
     recorded, and how many people per program and site. Show structure and
     counts only — no raw data values.
  2. Skim the program_reports enough to know which programs/RCTs we have and
     anything the data alone doesn't tell us (like typical participant age).
  3. Read the repo so you understand how it's set up: the code/build scripts
     (income.py, demographics.py came from the OI build), filepaths.py, and the
     data/output folder layout.

Then report back IN CHAT, in simple human-readable language, your plan for:
  - How we build a synthetic "databank" (the fake tax-style panel the build
    reads) that includes fake PIKs for each participant, placed in the right
    birth cohorts based on their age at enrollment, one RCT per person.
  - How we turn the de-identified data into the participant list (PIK ->
    treatment status + program + site + enrollment year).
  - How the build (income, demographics) and new analysis scripts would produce
    the summary table and the impact figure.
  - What open decisions or missing pieces you'd need me to settle before coding
    (e.g. how/whether to bake a treatment effect into the fake income, how to map
    age to birth cohort, bank size).

Keep it a plan, not code. Number the steps. Flag anything you're unsure about.
```

- [ ] Not built: the synthetic databank, the analysis scripts, the PDF and the plain-language document. Built: the participant list (R12).

## R2

```text
First, don't write any code yet. 1. keep the data git-ignored. I'm thinking we shouldn't just copy the databank as is it depends if we need more/less. 2. yes, all 7. I'm concerned about the big programs you haven't looked at. 3. I will find codebooks. 4. makes sense! 5. copy it. 6. we'll discuss this later. 7. for later also 8. later 9. yes add. 10. stata and python, dpeending on which one's the best for the job. though i do love polars. 11. call it. 12. will do! i also synced programs and notes and documentation. we need to go through this process one step by step. what is our very first step? i think it should be looking at the raw data and seeing what info we have available. also dont skim anything, you have to go through everything and see which ones are rcts
```

- [x] Built: data/derived is git-ignored (choice 17). The remaining numbered answers refer to the plan in chat; the ones that touch the list are in DECISIONS.md.

## R3

```text
yes all very valid, but for now, just keep the things to keep in mind for the participant list without the added data from the syntehtic data, just that first list
```

- [x] Built: make_participants.py (R12).

## R4

```text
only keep the obvious de-identified rcts, the others keep pending. if they pool we pool as well. but there seems to be so many rules/decisions they took. can you list them back, and compare to what we would've done.
```

- [x] Built: the five obvious RCTs are in, the others are pending (choices 1, 2). The comparison with OI's rules was given in chat and is summarised in README.md.

## R6

```text
So the practical rule for the build: the only thing the participant list feeds into the databank is cohort placement (via age at enrollment). Gender, race, earnings, and the actual age variable are all read back out of the synthetic databank by PIK. how does this change any of the rules/decisions that we were unsure about
```

- [x] Built: the list carries only the cohort placement, treatment status and enrollment year into the databank; gender, race, age and earnings are not on it.

## R7

```text
placed at the median age, okay now report, very simply and clearly, all decisions going into make this participant list now (from the de-identified data only)
```

- [x] Built: impossible birth years are placed at the program's median age (choice 13).

## R8

```text
for simplicity, don't take into account people who appear twice for now. for your checks, explain the problem for each first. don't write any code. the participant list would be in data derived and should be committed and pushed
```

- [x] Built: repeated ids are not specially handled (choice 5).

## R10

```text
Scratchpad task — read-only. Nothing gets written, committed, or changed. Don't
touch the repo files, .gitignore, or create the participant list. Open the
de-identified program files only to count. Report back in chat with counts and
column names only — no raw data values or rows.

Three things to settle, one clear verdict each.

SEIS — is enrolldate usable as the assignment year?
- Parse enrolldate as a date, take its year, and show the distribution (count per year).
- Also list any other date-like column that could be the random-assignment date.
- Verdict: if the years all sit inside 2003–2008 → "ADOPT: use year(enrolldate)."
  If any fall outside → "FLAG," and show how many and which years.

PACE — does our assignment-year rule hold?
- Take the cohort labels (e.g. "January 2015"). Apply this rule: January cohorts →
  previous year; cap every resulting year at 2014. Show the distribution of the
  resulting assignment years (count per year), and list any cohort label the rule
  can't handle.
- Verdict: if the results all land inside the report's window (Jan 2013 – Aug/Sep
  2014, i.e. years 2013–2014) → "ADOPT the rule." If any spill → "ADJUST," and show
  which labels caused it.

Age — close the last open check, for WorkAdvance and PACE only:
- Report whether each has an exact age or birth-year column (ERA, STED, SEIS are
  already confirmed yes). Give the column name and the count of non-missing values —
  not the values themselves.

End with a short per-file summary line: file → finding → ADOPT / FLAG / ADJUST.
```

- [x] Done in chat. SEIS and the age columns settled; see choices 8 and 12.

## R11

```text
Scratchpad task — read-only. Nothing gets written, committed, or changed in the
repo or the data. Report back in chat.

Goal: settle PACE's enrollment-year rule by finding when each PACE (Year Up) cohort
was actually randomized.

In the program_reports folder, open the PACE / Year Up evaluation report (and the
data-check file that lists questions for Year Up, if it says anything about timing).
Look only for randomization timing — ignore everything else.

Find, if the report states it:
- The random-assignment (lottery) date or period for each cohort. We have four:
  January 2014, July 2014, January 2015, July 2015.
- Or any table/timeline linking a cohort's start to when its lottery ran.
- Confirm the overall randomization window (we think Jan 2013 – Aug/Sep 2014).

Then decide:
- If the report pins down the assignment year per cohort → report the mapping
  (cohort label → assignment year), cite the page, and say "ADOPT (from report)."
- If it only gives the overall window and doesn't break it down by cohort → say
  "NOT PINNED," and we fall back to "subtract one year from every cohort label"
  (Jan 2014→2013, Jul 2014→2013, Jan 2015→2014, Jul 2015→2014), documented with the
  caveat that it assumes a ~12-month lead for July cohorts.

Keep it bounded: just the PACE report (and the Year Up data-check file). Don't pull
any participant data. Short
```

- [x] Done in chat. PACE rule settled; see choice 9.

## R12

```text
Write make_participants.py in code/build/, in Polars. This is outside test code (it
never goes to Census), but adopt the lean, non-ceremony conventions below.

It reads the de-identified program files from data/raw/ and produces TWO lists.

LIST 1 -- from the de-identified data only, no synthetic anything.
-> data/derived/participants_deidentified.parquet. One row per participant:
  source_id    the de-identified id, kept as a string
  program      RCT name
  site
  enroll_year  event year 0 (rules below)
  treated      0/1
  birth_year   (rules below)
This is the faithful extract. It mirrors the real participant-list input that already
exists inside, minus the real PIK the de-identified data doesn't carry.

LIST 2 -- List 1 plus the one synthetic addition: a fake PIK.
-> data/derived/participants.parquet. This is the file the rest of the build consumes.
  pik    a fake string PIK, constructed to encode the person's birth cohort so
         make_databank (a later script) can plant it in the matching cohort. One
         program per person; STED LA's shared control gets a single PIK.
Do NOT put fake gender/race/income on this list -- those live in the synthetic databank
and are read by PIK in demographics.py / income.py. The PIK is the only synthetic field.

RULES for List 1 (apply exactly)
- Duplicates: one row per source id, no special-casing, EXCEPT STED LA's shared control
  (in two trials) -> a single person/PIK.
- SEIS enroll_year: year(enrolldate). (Verified all in 2003-2008.)
- PACE enroll_year: subtract one year from every cohort label (e.g. "July 2015" -> 2014);
  comment the ~12-month completion-to-start basis and that the cohort field's meaning is
  inferred, not confirmed.
- Other programs: enroll_year from their assignment/radate field.
- birth_year: use the file's exact yob where present (all five have it); PACE's 32
  missing-yob rows use the median-age fallback; where only an age band exists, draw a
  birth year randomly within the band (seeded).
- Flag, don't drop, implausible rows: age at enrollment under 16 or over 80.

CONVENTIONS (concise, not over-engineered)
- Polars, lazy and lean: scan, select only needed columns, filter early.
- All identifiers are strings (source_id and pik). Never cast an id through int/float;
  preserve exact text and leading zeros.
- Seed every random draw (within-band ages, PIK assignment); note the seed and the
  Polars version in a comment.
- A few targeted asserts, not a framework: one row per person in each list, no
  unmatched or duplicated keys. Plain ValueError/FileNotFoundError, no broad try/except,
  no generic config or validation helpers.
- Light comments: what each step computes, the date rules, how to run. Match the
  sectioned style in code/build/metafile.py; no CLI/argparse.
- Read-only on the source files; write only the two outputs; commit only the script,
  data stays git-ignored.

Report back: the script, both list schemas (column -> meaning), the row count per program
for each list, and any rule that needed a judgment call. Don't commit yet; show me first.
```

- [x] Built: code/build/make_participants.py. Judgment calls are the OPEN rows in DECISIONS.md.

## R13

```text
Two changes to the repo. Read-only on the data; show me the diff before committing.

1. Add the ire-coding skill.
   In ~/Downloads there's the ire-coding skill -- a folder or a zip (named something
   like ire-coding.zip) containing SKILL.md plus references/ and assets/. Move it into
   this repo at .claude/skills/ire-coding/ (unzip if needed; SKILL.md should end up at
   .claude/skills/ire-coding/SKILL.md). Don't edit its contents.

2. Restructure the output folders.
   Remove the output/ folder and its results/ and figures/ subfolders. Replace them
   with two separate top-level folders:
     results/   the tables and figures the analysis writes (figures go here too -- no
                separate figures/ folder)
     paper/     the LaTeX that assembles results/ into the PDF (empty for now; the
                results .tex will live here)
   Then update every reference:
     - code/build/filepaths.py: point results at results/ and figures at results/
       (drop the output/ parent and the figures/ subfolder).
     - .gitignore: drop output/; keep results/ ignored (it's generated), and ignore
       paper build artifacts (*.aux, *.log, *.out, *.pdf) while keeping paper/*.tex
       tracked.
     - README.md, code/README.md, code/analysis/README.md, tests/README.md: update the
       layout diagram and any output/ paths to the new results/ and paper/.
   Keep a .gitkeep in results/ and paper/ so the empty folders are tracked.

Confirm the build skeleton still imports cleanly (python code/build/metafile.py), then
show me the diff. Don't commit until I say.
```

- [x] Built: the skill is in place and kept local (choice 19); results/ and paper/ replace output/ (choice 18); the skill is not committed. metafile.py still imports cleanly.

## R17

```text
before that, in the readme, can you report the decisions that we've made for the code we've written up until now. keep it concise but keep the details, make it human readable and not compact (when reading over i want to see clear sections)
```

- [x] Built: the Decisions so far section of README.md.

## R18

```text
also, look at the oi-build repo, and find the skill md file that has like code instructions. give me xcerpts to make sure you got it before adding it here. it should also add in requests.md and decisions.md.
```

- [x] Built: .claude/skills/project-code-rules/SKILL.md, and code/REQUEST.md and code/DECISIONS.md (this file and its twin).

## R21

```text
nope nevermind! used the preview button and now i can see. okay now for the data generation, how should we go about it? i propose we assign random piks to each person or this option (Generate program participant data
Two options: do this completely fake (just match the treat/control counts by site x enroll year, which we should have on the outside), or take the deidentified RCT data and assign a fake PIK (/implicitly a birth cohort). what do you think?
```

- [ ] Answered in chat. Recorded as choice 21.

## R22

```text
a few notes: all information in the outside folder in the dropbox is that, on the outside, aka not sensitive, so no need to worry. would we need background people for our analysis as of yet? our goal is to link participant list (parents) to their kids later, so my guess is we don't need them? we would write code that links program participants to their wages. Do we want a long or wide dataset? Based on tax year or year relative to enrollment? since this is our goal, background people might not be necessary.
```

- [ ] Answered in chat. Recorded as choices 22 and 23. Nothing built yet.

## R23

```text
i agree with your decisions, i would make them also. however, i would definitely keep in mind the percentile rank based on parents as an option to add later (so we could add parents/spouses later) and also add wages later, though the latter is more urgent after we finish the task. add pre-period gaps also, this is very important.
```

- [ ] Recorded as choices 21-24, the two later items, and choice 25 (pre-period gaps, OPEN). Nothing built yet.

## R24

```text
Settled spec for the wages event study -- build income.py and the impact figure against
this, and record it in the repo's build docs. These are the current decisions; treat
them as the baseline.

OUTCOME
- Wages (W-2 wages). AGI is out of scope for now.

SAMPLE (enrollment windows, from the workforce paper)
- ERA: 2002-2004. (ERA ran 1999-2004, but we use 2002 onward, matching the workforce
  project. It's also required: wages begin ~1999, so pre-2002 ERA cohorts have no usable
  pre-period.)
- SEIS: 2003-2008. WorkAdvance: 2012-2013. STED: 2011-2016. YearUp PACE: 2013-2014.
  YearUp PTC: 2018-2019.
- One program per person.
- So the earliest enrollment in the effective sample is 2002 (ERA); everything else is
  2003 or later.

EVENT STUDY
- Index every outcome by year relative to enrollment: enrollment year = event year 0.
- Effect = treatment minus control at each event year.
- Normalize at event year -1.
- Headline pre-window: -3 to -1. On wages this is fully covered for the whole sample
  (a 2002 enrollee's -3 to -1 is 1999-2001, all present).
- Longer pre-trends (-4, -5) are robustness only. On wages they fall below the ~1999
  start for the 2002-2003 ERA/SEIS cohorts, so those early points are thin or empty --
  show them that way, don't pad them.
- Build the stacked panel in long format, keyed by (pik, event_year).

DATA COVERAGE CONTEXT
- Databank year calendar: 1969, 1974, 1979, 1984, 1989, 1994, 1995, then every year
  1998-2024. It is NOT a continuous annual panel before 1998.
- Assume W-2 wages begin in 1999. Treat this as a parameter, not a fixed fact -- it is the binding constraint for the wages window.

BUILD IMPLICATIONS
- Make both the year calendar and the wages-start year parameterized constants, and have
  the synthetic bank reproduce both, so the code is exercised against the real boundaries
  rather than a clean panel.
- Compute event year by mapping each available tax year to its event year per person. Do
  not assume contiguous years or derive event year by plain subtraction over a full range;
  a year the bank doesn't have is simply an absent row, never a mislabeled one.

Report back: the income.py plan, the parameters you exposed, and anything that needs a
value you don't have. Don't commit until I review.
```

Sent with `Workforce Spinoffs.pdf`: a one-page summary of the programs and a table of the 37 program-by-site cells with RCT and DML estimates.

- [ ] Recorded as choices 10, 24, 25 and 26-37. Not built: the wages step, the stacked panel, the impact figure, make_databank. Open items are in DECISIONS.md.

## R25

```text
Answers by number.
1. ERA before 2002: keep List 1 faithful, don't drop; add an in_window flag; apply the windows when building List 2 so List 2 and the bank hold only the sample; report how many people each window removes per program (so Matt sees ERA loses ~5,100).
2. WorkAdvance 2011: keep them; the "2012-13" came from a one-line PDF summary; check the WorkAdvance report for when random assignment started; if 2011, set window 2011-2013; don't drop real participants on a summary label.
3. STED LA: agreed, pool into one trial, treated = O or P, control once (matches paper table; removes shared-control case).
4. Year Up PTC: include it; the non-de-identified file is in the outside research folder too so it's usable; read only what's needed: the PTC flag plus the fields List 1 carries (source id, site, enrollment date, treatment, yob); don't carry names, SSNs, addresses or other direct identifiers into either list; if PTC rows have to be matched to de-identified records, report how they match and how many don't; sample window 2018-2019.
5. Wages column: use `wages` for now as one named constant (WAGE_COL) so swapping is a one-line change.
6. Missing wages: two cases separate -- bank row that year but null wages -> count 0 (like income.py); no bank row that year -> drop that person-year (not in the data, not zero).
7. Figure: yes, one pooled figure with fixed effects for the randomization strata (program x site x enrollment year) plus one figure per program.
8. Fake treatment effect: use each site's RCT estimate from the PDF table as effect size, constant from event year 1 onward (year 0 untreated), no extra noise beyond the generator's normal wage variation, so the pipeline roughly recovers the paper's numbers (built-in check); PTC's pooled "access to PTC" estimate for all PTC sites.
Also: OUTCOME_WINDOW = (2, 5) and REAL_DOLLARS = 2021 weren't in the spec -- keep both but mark them as proposed in DECISIONS.md for Matt; participants-only synthetic bank is fine; record the ERA site-code finding (LP = Reach for Success, LE = Enhanced Job Club).
Then go ahead with wages.py and the bank. Don't commit until I review.
```

- [ ] Recorded in DECISIONS.md rows 2, 6, 10, 26, 30, 32, 34, 35, 37 (changed) and 38-41 (new). Built: make_participants.py (windows, in_window, STED LA pooled, PTC), make_databank.py, wages.py.

## R28

```text
Yes, update DECISIONS.md. Record these as the current decisions, replacing the old rows
(no "changed from" notes):

- Outcome window: event years 2-5, the paper's baseline (draft footnote and the
  disclosure-table labels). Year-2-only measures are later diagnostics, not our headline.
- No normalization. The figure shows treatment and control mean wages by event year in
  levels, plus the raw treatment-minus-control gap by event year, as the paper does. The
  pre-period gap is the balance check. The -3 to -1 window is the pre-program earnings
  measure in the summary table.
- The headline sample is balanced by construction over -3 to 5. After the ERA 2002+ cut,
  every enrollee has wages back to -3 (wages start 1999) and forward to 5 (the bank ends
  in 2024).
- The -5 to 5 robustness figure uses a balanced subsample: enrollees from 2004 on, so
  every cohort has every event year.
- Scope: ERA, SEIS, WorkAdvance, STED, Year Up PACE and Year Up PTC only, the programs in
  the Workforce Spinoffs PDF. Merit America, GCCF, MLT, Year Up Mini, BottomLine and
  ActivateWork are out of scope for the first pass. Put their open questions in a
  separate "later" section, not as blockers. (MLT also has no usable 2-5 years: its
  2022-2024 cohorts can't reach event year 3 before the bank ends in 2024.)
- Year Up cohort labels: treat PTC's like PACE's, as completion months, so enrollment
  year = label year minus one. Define each program's sample window by the evaluation's
  own cohorts as the source records them, so PTC enrollees derived as 2017 stay in.
```

- [x] Recorded in DECISIONS.md rows 2, 9, 25, 26, 27, 30, 32, 36, 37, 39, 40, 42, 47 and the Later section. Built: the PTC window is 2017-2019.

## R29

```text
1. ERA age-0 enrollee: treat an impossible birth year like a missing one. Keep the raw
   value and the flag in List 1, but in the build apply the same median-age fallback as
   PACE's missing-yob rows. That keeps them in and makes the headline sample fully
   balanced, so remove the exception from row 36. Report how many people the 16-80 flag
   catches in total and which programs they're in.

2. Pooled figure: keep the strata fixed effects (program x site x enrollment year).
   Per-program figures are raw gaps. The pooled figure adjusts for strata because
   treatment shares differ across sites and cohorts. Record that in row 37.

Also:
- Row 40: say how the 1,688 is weighted (people-weighted across sites) and that the
  paper's 1,336 likely uses a different weighting, so the gap is expected.
- Where did the WorkAdvance 2011 check land? Did the report confirm random assignment
  started in 2011?

Don't commit yet.
```

- [x] Built: impossible birth years use the median-age fallback, birth_year_raw added to List 1 (rows 12-15, 36). Row 37 recorded. Row 40 recorded with the weighting stated as it is: the 1,336 uses the same weights, so the expected-gap explanation did not hold.


## R31

```text
i disagree with 1, as i will be using them in a few minutes. for 2, yes go ahead and drop it. for 3, agreed. 4, agreed yes do it. for 5, agreed also, but usnure where to put effects.py would go or what its purpose would be 6, agreed. 7, also agreed. for 8, agreed yes. 9, agreed also. also cut down comments so they're simple and concise, but also keep the important details.
```

- [x] Built: row 49. income.py, demographics.py and the debug/PBS code stay where they are. EFFECTS stays in make_databank.py.

## R32

```text
some intros comment wise also say too much unnecessary stuff like i already know how many characters a pik would need and i already know this is on the outside, every person who works here knows it too. flag for other similar things and delete.
```

- [x] Built: the intros and comments of the files touched in R31 are cut (row 49).

## R33

```text
two things for you to do, change synthetic (the folder name) to synthetic_db, and open the workforce paper (the draft in the workforce-training clone, or the PDF if it's
in Dropbox), find Figure 1, and report what it plots.
```

- [x] Built: the folder is code/build/synthetic_db/. Figure 1 reported in chat.

## R34

```text
wait i know i said you can a run_all.py but why not just keep it in the metafile? or maybe we can have one big metafile for eevrything (build + analysis) and have a run all option there?
```

```text
yes sure! but wouldnt we need to run synthetic jsut once then never again per person? also, i downloaded the paper.
```

- [x] Built: run_all.py is gone; the metafile's SYNTHETIC setting makes the synthetic inputs once ("if missing"), again on "remake", never inside (row 49). The analysis section waits on the Python-or-Stata question.

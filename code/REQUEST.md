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

- [x] Built: the five obvious RCTs are in, the others are pending (choices 1, 2). The LA control is split into two trials, as OI does (choice 6). The comparison with OI's rules was given in chat and is summarised in README.md.

## R5

```text
but like only for the participant list lmao not the synthetic bank additions
```

- [x] Built: the rules cover the participant list only.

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

- [x] Built: repeated ids are not specially handled (choice 5). The commit-and-push part was reversed in R9 and R16.

## R9

```text
okay fair we can keep it in git ignored. for the problems we have, what do the ppl in workforce repo do
```

- [x] Built: the lists stay git-ignored (choice 17). The question about what OI does was answered in chat.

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

## R14

```text
its own
```

- [x] Built: each change is its own commit.

## R15

```text
yes scan them first. do not end the co-authored by line, just end with a succint commit the way i do it.
```

- [x] Built: the skill was scanned and the commits rewritten with one-line messages and no trailer (choice 20).

## R16

```text
no keep it local only. i will add other md skills later those i would want to push, but not these ones.
```

- [x] Built: .claude/skills/ire-coding/ is git-ignored and in no commit (choice 19).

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

## R19

```text
trimmed ONLY for th epurpose to adjusting it to our project.
```

- [x] Built: the skill is trimmed to this project's paths, Python only, with the Stata and scaffolding sections dropped.

## R20

```text
yes, also add the coding rules we added in ire-coding about keeping it like this "The skill explicitly bans generic config layers, broad try/except, and "speculative validation frameworks." So "concise and not over-engineered" and "inside-ready" are the same goal."
```

- [x] Built: the skill's section 4 keeps the rules against generic config helpers, broad try/except and speculative validation, and adds that short and plain is the same goal as inside-ready.

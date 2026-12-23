---
name: project-code-rules
description: Rules for writing or changing code in workforce-spinoff. Every choice goes to the user and into a numbered one-line entry of code/DECISIONS.md, each request is one line in code/REQUEST.md, and code stays short and plain. Use when writing or editing any script here (make_participants.py, metafile.py lines, analysis scripts), when adding a build step, or when a value the user did not give is about to go into the code.
---

# Code rules for workforce-spinoff

Adapted from the oi-new-project skill in oi-build. What is kept is the rules, the two record files and the way choices
are put to the user. What is dropped is project scaffolding (`new_project.py`), the Stata analysis and disclosure
sections, and the example-matching tables, none of which apply here. The paths are ours.

```
code/
  REQUEST.md       the user's requests, one line each, numbered R1, R2, ..., with what came of each
  DECISIONS.md     every choice in the project, one line each: what was chosen, by whom, and where it is used
  build/           make_participants.py, metafile.py, filepaths.py, and the oi-build copies
  analysis/        scripts that turn data/derived into results/
results/           tables and figures the analysis writes
paper/             the LaTeX that assembles results/
```

## 1. Rules

- **When something is unclear, ask.** Do not guess, and do not settle a doubt in the code and mention it afterwards. Ask when
  an item reads two ways, when two items contradict each other, when a value is about to be filled in that nobody gave, and
  when a result surprises you. Ask in one numbered round, with the options and your pick, and wait. Do not ask what the
  brief, a docstring or the code already answers.
- **You do not make the project's choices.** A choice is any value the user did not give. Find it, put it to the user with
  its options, and use what they say. A default, whether a module's or an earlier script's, is an option to offer, not an
  answer. The one way to go ahead without an answer is when the user says to, and then the choice stays marked open.
- **No choice is buried.** Every choice is a numbered line in `code/DECISIONS.md` (one line, no tables or paragraphs), and every line of code that carries one says
  so (`# choice 7`). A value in the code with no instruction behind it and no choice number is a bug.
- **What counts as a choice.** A value the user did not give that could change a number in the results: who is in the
  participant list or the sample, how a measure is built, what a join keeps (`how=`), what is filled in or dropped
  (`fill_null`, `strict=False`, a default), each filter, control, fixed effect and estimator option. One number may cover the
  arguments that make up one decision. Not choices: what a module fixes (the keys its Columns name), run settings (`DEBUG`,
  `JOB`, `PREVIEW`), output paths, and labels and descriptions, which you draft and list in your report.
- **Nothing the user said is dropped.** Each request goes into `code/REQUEST.md` as one line summing it up, never copied
  verbatim. Each is built, or put back to them as a choice or as something you could not do.
- **Our copies can change to fit this project; the oi-build repo is never touched.** The oi-build copies (`income.py`, `demographics.py`, `utilities.py`, `db_schema.py`)
  start with a "copied from" line. Do not edit the oi-build repo. If a copy needs a change for this
  project, make it in our copy, mark it `# changed for this project: <what>` under the "copied from" line, add a row to
  `code/DECISIONS.md`, and tell the user. Cutting what the project does not use is such a change. If the change belongs in
  oi-build for everyone, say so and leave it for them to ask.
- **The user's files are theirs.** Read them, but do not move, rename, edit or delete one unless asked, and list every file
  you changed when you report.
- **Commit and push only when asked.** Commit messages are one short line, with no co-author trailer.
- **Every path is in `filepaths.py`.** The data in `DATA_DIR`, the outputs in `DERIVED` and `RESULTS`. A script names a file
  inside one of those folders, never a path of its own. The de-identified source files sit in the shared Dropbox:
  `DEIDENTIFIED`, from `WF_DEIDENTIFIED`.
- **What stays out of version control.** Only synthetic data is ever committed or referenced. No raw tax variable names,
  values or counts in code comments, READMEs, `REQUEST.md`, `DECISIONS.md`, commit messages or issues. `data/` and `results/`
  never enter version control. The two participant lists are built from real de-identified files, so they stay git-ignored too.
- **Code is as short and simple as the task allows.** No defensive branch for an input that cannot occur, no `try`/`except`
  around what should fail loudly, no helper for a second use that does not exist yet. An unexpected case raises. A comment
  says why, never what, and a comment that restates the line under it is deleted. The short comment on each argument of a
  `run(...)` line stays, as do the written-out arguments and the docstring. This does not apply to the copied modules.
- **Everything a person reads is written the way a person writes.** Comments, docstrings, READMEs, `DECISIONS.md`, console
  output, questions to the user, and the report at the end. Write as a colleague who knows the work would, for a reader who
  was not in this conversation: plain and direct. Say what you know flatly. Say what you did not check once, where it
  matters, with what would settle it. No narrating the work, no closing line that repeats what was just said, no flourish
  of three where one is the point.
- **Over-engineering is a bug here, not a style point.** Section 5 lists what is out: config layers, broad exception handlers,
  validation frameworks, temporary-output machinery.

## 2. Find every choice

The obvious choices are the ones the user is asked about. Most hide in the code you are about to write or copy. Go through:

- **Every option of every module the build will run.** Each option the user's answers do not set is a choice. The module's
  default and the value an earlier line used are two options, not the answer.
- **Every line you copy from another script.** Each value on it was chosen for another question.
- **Every new script or module:** its inputs, its rules, and what it does with a case it does not expect. It raises, unless
  the user chooses otherwise.
- **Every silent fill, drop or default** in code written for this project: `fill_null`, `strict=False`, a join's `how=`, a
  `filter`, a median fallback, a cutoff.

## 3. Return the choices to the user

Put the choices to the user before writing the code. Number them, and for each give: what it decides, the options (the
default and an earlier value among them, each marked as such), what each option does to the sample or the estimate, and which
you would pick and why. They answer by number; "your pick for 3-9" is an answer for details that do not decide who is in
the sample or how a measure is built. A choice that does decide those is answered one by one.

Send the choices in one message, then stop and wait. Go ahead without an answer only when the user tells you to. Then use
your pick, but mark the choice open (`# choice 7 OPEN` and an OPEN row in `DECISIONS.md`) and list it again when you report.
Never close an open choice yourself.

A choice that turns up later, such as a join that loses rows you did not expect, is a new numbered choice, put to the user the
same way. A number is never reused or renumbered; a dropped choice stays as a row marked withdrawn. When the user changes an
answer, change its row (same number, new value), search for the number, change every line that carries it, and rerun from
the earliest step the choice reaches.

`DECISIONS.md` is a table:

```markdown
| # | choice | value | decided by | used in |
|---|---|---|---|---|
| 1 | birth year when missing | the program's median age at enrollment | user (answer to 4) | make_participants.py |
| 2 | STED Los Angeles | two trials, one shared control | OPEN: my pick, not yet answered | make_participants.py |
```

"Decided by" is the user and where they said it (their brief, or their answer to a numbered choice), or OPEN.

## 4. Write the build

- `metafile.py` has one `run("module", ...)` per step, with every argument written out and a short comment on what it is for.
  An argument set by a choice carries its number (`ages=[30, 34],  # choice 7: income at 30-34`).
- Outputs go under `paths.build`. Name each file a later line reads once, at the top of the build, and pass it by that name.
- Every input a line reads is an argument on that line. No module reads another's output unless its line says so.
- The order follows what each line reads.
- Keep each module's output its own file. Where the analysis needs two together, merge them in the analysis, on the keys the
  modules' Columns name, so the merge is in code the reviewer reads.
- **A step no copied module covers** gets a module of its own in `code/build/`, never in oi-build. Start from the closest
  copy and keep the build's conventions: a docstring like the copied modules' (Objective, Options, Sample, Columns, Validation
  checks) whose first line says it was written for this project and which module it started from; a
  `run(output: Path, <options>, sample_frame: Path | None = None)` that writes `output` and returns what it wrote; and a
  `validate()` for what its inputs could break, which raises and never repairs. Every rule in it that the user did not give is a
  choice. Check one case by hand on a small input, and say in your report what you checked and that no test covers it.
- `make_participants.py` is outside-only and not a metafile module: a flat, sectioned script, read-only on its sources. Its
  rules still go in `DECISIONS.md`.
- Run small first: set `DEBUG` to a pik suffix, run `python code/build/metafile.py`, and read the card printed after each
  module. A card that surprises you (fewer rows than people in the frame, a column mostly empty) is a finding to tell the user,
  often a choice to put to them, not something to fix quietly. Then set `DEBUG = None` and run in full. A debug run writes under
  `results/debug/` and `data/derived/debug/`.
- Analysis scripts are written after the build and follow the same rules: every number in the PDF traces to a file in
  `results/`, and every line set by a choice carries its number.

## 5. Keep it simple and inside-ready

The code written here is meant to run again inside Census, with a real databank, where it is moved in small pieces and read by
someone checking it. Short, plain code that does the one thing it was asked is also the code that moves cleanly and can be
checked there. "Concise and not over-engineered" and "inside-ready" are the same goal. In practice:

- **No generic configuration layers, no elaborate CLIs.** Settings are visible constants at the top of the script, as in
  `metafile.py`. No config loader, no argparse, no settings object a later script might want.
- **No broad `try`/`except`.** Let the ordinary library error stop the run. Catching an exception to carry on hides the problem
  the run was meant to show.
- **No speculative validation frameworks.** Add a targeted assertion or a plain `ValueError` for a concrete data risk, such as a
  join that could duplicate rows or an id that could repeat. Do not build a general checker for inputs that have not shown
  that risk.
- **No temporary-output machinery** (checkpoints, caches, resume logic) unless the requested step needs it.
- **Sectioned and direct.** Visible settings, short section comments in the style of `metafile.py`, direct Polars operations, the
  fewest useful moving parts. Prefer short scan, select, filter, write sequences: select only the columns needed, filter early,
  scan lazily.
- **Identifiers are text.** Keep an id as a string end to end and never pass it through an integer or a float, so leading zeros and
  exact characters survive.
- **Keep the final files lean.** Do not store a variable that can be recovered from the ones kept, such as an age beside both of
  the years it comes from.
- **Comments are about computation, definitions and how to run the script.** Transfer and confidentiality guidance goes in the
  documentation, not in the code.
- **Plain ASCII in code files.** Code that goes inside Census may be typed in by hand, and non-ASCII characters cannot be typed.
  Use `--`, `->`, `>=`, straight quotes and `...` in comments, docstrings and error messages. Check a file with
  `grep -nP '[^\x00-\x7F]' <file>`.
- **Bounded changes.** Keep each change small enough to move and test on its own. When fixing an error, say what caused it before
  the fix.
- **Check on synthetic data first,** in proportion to the change, and say what you checked.

## 6. Before you report back

1. The build ran in full with `DEBUG = None`, and `data/derived/` holds each file the analysis reads.
2. Every item in `code/REQUEST.md` is built, or listed as not built and why.
3. Every `choice N` in the code is a row in `code/DECISIONS.md`, and every row is used where it says. Search both ways.
4. Every value in each `run(...)` line has a choice tag, or is fixed by the module, a run setting or a label. Read them once,
   line by line.
5. Every copy you changed carries `# changed for this project` under its "copied from" line and has a row in `DECISIONS.md`.
6. Nothing in `code/` reaches into the oi-build repo: no `sys.path` entry or import pointing at it.
7. Every module you wrote was checked by hand on one case, and the report says what you checked.
8. Nothing of the user's was written over, and every file of theirs you changed is one they asked you to change.
9. None of the mistakes in section 8 is repeated.

Tell the user which modules run, which you wrote and which copies you changed, what you drafted for them to edit (labels,
descriptions), and anything you could not settle. List every OPEN choice with its number, your pick and the other options,
every one, however small.

## 7. When to stop

Stop, say what you hit, and ask, when:

- the databank or the de-identified source folder cannot be read;
- the user has not answered a choice;
- a result contradicts the brief and you cannot tell which is wrong;
- the same step still fails after two repair attempts. Give the error text.

## 8. Mistakes made here, and how not to repeat them

A mistake of yours that the user catches and you correct later does not go in `code/DECISIONS.md` or `code/REQUEST.md`: those
hold the project's choices and the user's requests, not your errors. It goes here, as what happened and what to do instead.
Add to this list when it happens again.

1. **A co-author trailer on commits.** The commits ended with a `Co-Authored-By` line, and the user's style is one short line.
   Two unpushed commits had to be reset and redone. *Instead:* before any commit, read the user's commit preference (memory,
   CLAUDE.md), write one short line, show it, and commit only when asked.
2. **Printing tables to the Windows console.** A Polars table with box characters raised `UnicodeEncodeError` on the cp1252
   console. *Instead:* print plain ASCII lines from our scripts, and run a library that draws its own tables with
   `PYTHONIOENCODING=utf-8`.
3. **Reading more into a source than it says.** A disclosure-plan line about an adult-count window was taken as proof that W-2
   wages begin in 1999, a code comment was taken as a fact about what the real databank holds, and a plot window from another
   figure was applied to the wrong years. *Instead:* say only what the source says, quote it, and mark everything else
   "assumed, confirm with <who>" the first time it appears, not after the user asks.
4. **Taking a rule from a reference repo without checking the paper.** STED Los Angeles was split into two trials with a shared
   control because OI's summary-stats code does it, while the paper's table pools it. *Instead:* check a rule from another repo
   against the paper's table or report before proposing it, and when they differ, put both to the user up front.
5. **Setting a window from a summary label.** WorkAdvance's window came from a one-line PDF summary, while the program's report
   gives the enrollment dates; PTC's report likewise puts its first classes a year before the label suggested. *Instead:* set
   each window from the program's own report, name the page, keep every real participant in List 1 and let `in_window` do the
   cut.
6. **Adding a file you did not write to a repo that gets pushed.** The ire-coding skill carries a colleague's personal paths and
   descriptions of the real databank, and was in commits before it was kept local. *Instead:* read any file you did not write,
   and scan it for personal paths, real-data descriptions and raw values, before it goes near a commit.
7. **Reading "copies stay as copied" as "copies cannot be edited".** The rule is that the oi-build repo is never touched; our
   copies may be changed or cut to fit the project. I left 268 unused lines of ACS, crosswalk and Atlas code in `utilities.py`
   and called the copies off limits. *Instead:* when asked to check for length, check the copies too, cut what nothing here
   uses, mark each change `# changed for this project` and add a row to `DECISIONS.md`.
4. **Building machinery for a one-off check.** A placebo check got its own setting, folders and function refactors of the
   bank and table scripts; the user only wanted the result. *Instead:* run a one-off check from the scratchpad, leave the
   project code as it was, and record the result as one DECISIONS line.

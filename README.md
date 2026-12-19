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
                      utilities.py, db_schema.py, build_plan.py); filepaths.py is ours
  analysis/           scripts for the summary table and the impact figure; to be written
data/
  raw/                the databank (synthetic on the outside) and the participant list    gitignored
  derived/            what the build writes                                                gitignored
results/              the tables and figures the analysis writes (figures too)             gitignored
paper/                the LaTeX that assembles results/ into the PDF; the .tex is tracked,
                      build artifacts (.aux, .log, .out, .pdf) are not
tests/                tests for code written here
.claude/              CLAUDE.md, to be filled in; skills/ire-coding
```

Every copied file starts with a line saying it came from oi-build. We do not edit copies; if a script needs
a change, the change is marked under that line. Disclosure (release from inside Census) is not part of this
stage: the build runs on a synthetic databank on the outside.

## Rules for the outside

- Only synthetic data is ever committed or referenced. No raw tax variable names, values or counts appear in
  code comments, docs, commit messages or issues.
- `results/` and `data/` never enter version control.

## Running it

```bash
pip install -r code/build/requirements.txt
python code/build/metafile.py        # data/raw -> data/derived
```

## Status

Scaffolded from oi-build (`templates/new_project.py`). The build and analysis metafiles have no lines yet:
the cohorts, income years, and specifications are open choices to be settled before they are written.

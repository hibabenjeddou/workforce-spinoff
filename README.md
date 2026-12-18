# workforce-spinoff

Spin-off analyses of the workforce RCTs, built on the OI build. The first pass produces two things:

1. A PDF of the main results: a summary-stats table of the RCT participants, and the treatment-minus-control
   impact on adults' income.
2. A plain-language document explaining how the code puts those results together.

The only input taken from the workforce project is the list of participants: pik, RCT, site, enrollment year,
and treatment status. Everything else is pulled from the databank by the build.

```
build (Python)  ->  hand-off (.dta)  ->  analysis and disclosure (Stata)  ->  paper output (LaTeX)
```

## Layout

```
code/
  README.md, Makefile     how to run it (copied from oi-build's reference project)
  build/
    metafile.py           the build: one run("module", ...) line per step, every argument written out
    modules/              copied from oi-build: sample_frame, income, demographics, underlying_data_checks,
                          and what they import (utilities, db_schema, build_plan); filepaths.py is ours
  analysis/
    metafile.py           runs each analysis do-file in its own Stata session, then disclose_check.do
    modules/              ours: one do-file per table or figure, named for what it releases
    programs/             copied from oi-build: reg_disclose, sum_disclose, staggered_disclose,
                          distribution_graph_disclose, disclose_check, nomiss, run_stata.py; filepaths.do is ours
data/                     the databank the build reads (gitignored; synthetic on the outside)
output/                   build/, release/, support/ (gitignored)
```

Every copied file starts with a line saying it came from oi-build. We do not edit copies; if a module needs
a change, the change is marked under that line.

## Rules for the outside

- Only synthetic data is ever committed or referenced. No raw tax variable names, values or counts appear in
  code comments, docs, commit messages or issues.
- `output/` and `data/` never enter version control.
- `output/support/` is for the disclosure officer and is never released.

## Running it

```bash
pip install -r code/build/requirements.txt
python code/build/metafile.py        # the build, parquet under output/build/, .dta beside each handed-off file
python code/analysis/metafile.py     # the analysis, needs Stata
```

## Status

Scaffolded from oi-build (`templates/new_project.py`). The build and analysis metafiles have no lines yet:
the cohorts, income years, and specifications are open choices to be settled before they are written.

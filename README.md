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
  build/              Python: metafile.py, and modules/ (oi-build copies: income, demographics; filepaths.py is ours)
  analysis/           Stata: metafile.py, modules/ (one do-file per table or figure), programs/ (oi-build
                      disclosure commands: sum_disclose, reg_disclose, disclose_check, nomiss; filepaths.do is ours)
data/
  raw/                the databank (synthetic on the outside) and the participant list    gitignored
  derived/            what the build writes: parquet, and the .dta the analysis reads     gitignored
output/
  results/            released tables (analysis.xlsx, a tab per module)
  figures/            released figures
  support/            unrounded values and true counts for the disclosure officer; never released
tests/                tests for code written here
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
python code/build/metafile.py        # data/raw -> data/derived
python code/analysis/metafile.py     # data/derived -> output/, needs Stata
```

## Status

Scaffolded from oi-build (`templates/new_project.py`). The build and analysis metafiles have no lines yet:
the cohorts, income years, and specifications are open choices to be settled before they are written.

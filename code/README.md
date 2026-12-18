# workforce-spinoff

The build and the analysis, and everything they run. In the oi-build repo, this folder is the reference
project: `templates/new_project.py` copies it into a project's own folder, with the build modules that
project names and the Stata commands, so a project runs only its own copies and draws on no code from
anywhere else. Only the data sit outside, at the path set in `build/modules/filepaths.py`.

```
code/
  README.md           this file
  Makefile            optional: the build, then the analysis
  build/
    metafile.py       the build: which modules run, in order, with every argument written out
    modules/          the modules, filepaths.py (where the data are, and where the build writes), and
                      what the modules share (utilities.py, db_schema.py, build_plan.py)
  analysis/
    metafile.py       the analysis: which modules run, in order, each in a Stata session of its own,
                      then disclose_check.do; here, or each as a PBS job
    disclose_check.do the checks, once, after every module
    modules/          the analysis: one do-file per table or figure, each writing its own tab of the
                      release workbook, named for what it releases, and each setting up Stata itself
    programs/         filepaths.do (the same folders, for Stata), and the commands: reg_disclose,
                      sum_disclose, distribution_graph_disclose, disclose_map, nomiss; run_stata.py,
                      which runs a do-file and fails when it fails; and metafile_template.py, an
                      analysis metafile to copy out where only programs/ was copied
output/               what the code writes (kept out of version control)
  build/              the build's outputs, and the .dta files the analysis reads
  release/            analysis.xlsx, a tab per module, and analysis_<tab>.png per graph: the output request
  support/            analysis_support.xlsx, the same tabs, and the files beside it: submitted as support,
                      never released
```

## Running it

One step at a time, from the root (the folder holding `code/`):

```bash
python code/build/metafile.py
```

```bash
python code/analysis/metafile.py
```

The analysis runs each module in a Stata session of its own, then `disclose_check.do`. With
`JOB = "submit"` each is a PBS job, run one after another (they all write the one release workbook, so
never at the same time), and the first that fails stops the rest. To run one module by hand, start Stata
in the root and `do code/analysis/modules/<module>.do`: its first two lines set it up.

Or both with make, from `code/` (`make -C code` from the root): `make` runs whatever is out of date,
`make -j4` runs build lines that don't need each other at once, and `make build`, `make analysis` and
`make plan` do one part. Set `PYTHON=` to the Python with the build's packages if it is not `python`.

## Changing it

- **The build**: edit the `run(...)` lines in `build/metafile.py`. In a project, a module that is not in
  `build/modules/` yet needs copying: `python <oi-build>/templates/new_project.py <project> --add
  <module>`.
- **The data**: `DATA_DIR` in `build/modules/filepaths.py`.
- **The analysis**: edit the do-files in `analysis/modules/`, or add one per table or figure, named for
  what it releases (`movers_spec.do`, not `table1.do`), and an `analyze(...)` line for each in
  `analysis/metafile.py`. Start each module with the two setup lines the examples start with (the
  adopath, and `programs/filepaths.do`).
  Helpers shared across modules go in `analysis/programs/`. Name in each `reg_disclose` the regressors you mean to release, and write every
  comparison that could meet a missing value as `nomiss: generate ...`.

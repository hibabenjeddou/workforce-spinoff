'''
Analysis: the analysis modules, in order, each in a Stata session of its own, then disclose_check once
after all of them. It runs them on this machine or, with JOB = "submit", as PBS jobs, one after another.

    python code/analysis/metafile.py

Each line runs one do-file through programs/run_stata.py, from the project's root: a module of modules/,
which sets up Stata itself (its first two lines put programs/ on the adopath and run filepaths.do), and
last disclose_check.do. The jobs run in turn and never at the same time, because every module writes its
own tab of the same release and support workbooks (output/release/analysis.xlsx), and disclose_check reads
them all. A module that stops with an error stops the run, and no line after it runs. Each line's Stata
log is in output/analysis/<name>.log.

Add a line for each module you write; comment one out to skip it. mem= and cpus= are what each job asks
PBS for, and are ignored when JOB is None.
'''

# ======== IMPORTS
import os
import sys
from pathlib import Path

# the analysis's paths are relative to the project's root, so start there, wherever this was run from
os.chdir(Path(__file__).resolve().parents[2])
sys.path.insert(0, str(Path(__file__).resolve().parent / "programs"))

from run_stata import submit

# ======== SETTINGS
JOB = None                           # None runs every line here; "submit" sends each to PBS as its own job


def analyze(dofile: str, job: str | None = None, mem: str = "8G", cpus: int = 2):
    """One do-file of code/analysis, run here or as a PBS job, its log at output/analysis/<name>.log."""
    submit(f"code/analysis/{dofile}", [], log=f"output/analysis/{Path(dofile).stem}.log", job=job, mem=mem, cpus=cpus)


# ======== THE ANALYSIS: one do-file per table or figure, each writing its tab of the release workbook
# no modules yet: add analyze("modules/<name>.do", job=JOB, mem="8G", cpus=2) for each table or figure, in run order

# ======== THE CHECKS: once, after every module, over the support workbook they all wrote
analyze("disclose_check.do", job=JOB, mem="4G", cpus=1)

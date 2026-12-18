# copied from oi-build (master zip of 2026-12-11, no commit hash): code/analysis/programs/metafile_template.py
'''
metafile_template: an analysis metafile to copy and fill in -- each do-file in a Stata session of its own,
in order, then the disclosure checks once, on this machine or (JOB = "submit") as PBS jobs one after another.

    1. Copy this file out of programs/, to your project's root or beside programs/ (code/analysis/), as
       metafile.py. It finds programs/ from either place.
    2. Start every do-file it runs with the two lines that set Stata up, since each runs in a session of
       its own and nothing another one set is there:

           adopath ++ "`c(pwd)'/code/analysis/programs"
           do "code/analysis/programs/filepaths.do"

       and anything every do-file needs (global disclose_entity pik) in programs/filepaths.do.
    3. Write the checks as a do-file of their own, the same two lines and then disclose_check (with any
       options), and run it last.
    4. Add an analyze(...) line below for each do-file, in order, and run it:

           python code/analysis/metafile.py

Paths are from the project's root: the folder holding code/ (or, where programs/ is not under a code/
folder, the folder this is run in). The do-files may be anywhere in it -- a Stata data step first, if the
data are made in Stata. They never run at the same time, because each writes its tab of the same release
and support workbooks and the checks read them all. A do-file that stops with an error stops the run: no
line after it runs. Each line's Stata log is output/analysis/<name>.log. mem= and cpus= are what its job
asks PBS for, and are ignored when JOB is None.
'''

# ======== IMPORTS
import os
import sys
from pathlib import Path

# programs/: this file's own folder, or programs/ beside it, or code/analysis/programs under a folder above it
HERE = Path(__file__).resolve().parent
PROGRAMS = next((p for p in (HERE, HERE / "programs", *(d / "code/analysis/programs" for d in (HERE, *HERE.parents)))
                 if (p / "run_stata.py").exists()), None)
if PROGRAMS is None:
    raise SystemExit("no programs/ folder found beside this file or under a code/analysis/ above it")
sys.path.insert(0, str(PROGRAMS))

from run_stata import ROOT, submit  # noqa: E402

os.chdir(ROOT)

# ======== SETTINGS
JOB = None                           # None runs every line here; "submit" sends each to PBS as its own job


def analyze(dofile: str, mem: str = "8G", cpus: int = 2):
    """A do-file, from the project's root: run here, or as a PBS job (JOB), its log at output/analysis/."""
    submit(dofile, [], log=f"output/analysis/{Path(dofile).stem}.log", job=JOB, mem=mem, cpus=cpus)


# ======== THE ANALYSIS: a line per do-file, in order. Replace these examples with your own.
# analyze("code/analysis/make_data.do", mem="16G", cpus=4)
# analyze("code/analysis/modules/table1.do")
# analyze("code/analysis/modules/main_regressions.do", mem="32G", cpus=8)

# ======== THE CHECKS: last, and once, after every do-file above
# analyze("code/analysis/disclose_check.do", mem="4G", cpus=1)

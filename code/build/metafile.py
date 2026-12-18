'''
Build: the data the analysis reads.

    The question    What did the workforce RCTs do to adults' income, and who was in them?
    The build       sample_frame -> income, demographics, then the .dta that the analysis modules read.
                    underlying_data_checks runs once per databank, before the first build.
    The output      output/build/ in this project, one file per line below.

The run(...) lines are not written yet. Each one takes values that decide who is in the sample or how
income is measured (cohorts, ages or years, real dollars, how a missing year is treated), and those are
the project's to choose, not the module defaults'. Write them here, one run() line per module, in run
order, with every argument written out and a comment on each. Where the data are, and where the build
writes, is modules/filepaths.py.

The modules are in modules/: sample_frame, income, demographics, underlying_data_checks. A module that is
not there needs copying from the oi-build repo (python <oi-build>/templates/new_project.py <project>
--add <module>).

Run it from anywhere: python code/build/metafile.py. Or run the build and the analysis together with make,
from code/: see code/Makefile.
'''

# ======== IMPORTS
import os
import sys
from pathlib import Path

# the build's paths are relative to the project's root, so start there, wherever this was run from
ROOT = Path(__file__).resolve().parents[2]
os.chdir(ROOT)
sys.path.insert(0, str(Path(__file__).resolve().parent / "modules"))

from build_plan import Steps
from filepaths import filepaths
from utilities import preview_outputs

# ======== SETTINGS
DEBUG = None                         # None for a full run, or a pik suffix such as "000" for a small debug run
JOB = None                           # None runs every module here; "submit" sends each to PBS as its own job
PREVIEW = True                       # after each module, print what it wrote
PREVIEW_ROWS = 5

steps = Steps()                      # each line runs here, or one at a time for make (modules/build_plan.py)
run, handoff = steps.run, steps.handoff

paths = filepaths(debug=DEBUG)       # output/build, or output/debug/pik_ends_<DEBUG>/build for a debug run
preview_outputs(PREVIEW, PREVIEW_ROWS)

# ======== THE BUILD

# ======== THE HAND-OFF TO STATA
# the analysis modules read .dta, from the full build. Add a handoff(<file>) line for each build file
# an analysis module opens.

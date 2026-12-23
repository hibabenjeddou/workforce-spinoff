'''
Build, then analysis: one run(...) line per build module, in order, each argument written out; then the tables.
Run: python code/build/metafile.py (from any folder; WF_DEIDENTIFIED set when SYNTHETIC makes the lists)
'''
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

from filepaths import DATA_DIR, PARTICIPANTS, filepaths
from utilities import preview_outputs, run

# ======== SETTINGS
SYNTHETIC = "if missing"    # the participant lists and synthetic bank: "if missing" makes them once, "remake" after
                            # changing synthetic_db/, None inside
DEBUG = None                # None for a full run, or a pik suffix such as "000" for a small debug run
JOB = None                  # None runs here; "submit" sends each module to PBS

sys.stdout.reconfigure(encoding="utf-8")     # the preview prints tables a Windows console cannot encode

# ======== THE SYNTHETIC INPUTS (synthetic_db/): both together, since the bank is drawn from the lists
if SYNTHETIC not in (None, "if missing", "remake"):
    raise ValueError(f'SYNTHETIC must be None, "if missing" or "remake", not {SYNTHETIC!r}')
missing = not (PARTICIPANTS.exists() and (DATA_DIR / "partitioned").exists())
if SYNTHETIC == "remake" or (SYNTHETIC == "if missing" and missing):
    for script in ("make_participants.py", "make_databank.py"):
        print(f"======== {script}", flush=True)
        runpy.run_path(str(HERE / "synthetic_db" / script), run_name="__main__")

paths = filepaths(debug=DEBUG)
preview_outputs(True, rows=5)

# ======== THE BUILD
# gender, race and Hispanic origin, one row per person
run("demographics", debug=DEBUG, job=JOB,
    output=paths.build / "demographics.parquet",
    traits=["gender", "race", "hisp"],
    resolve="most_common",          # choice 51: a person's most common recording
    sample_frame=PARTICIPANTS,      # List 2
    )

# W-2 wages by event year, one row per person per event year
run("wages", debug=DEBUG, job=JOB,
    output=paths.build / "wages_panel.parquet",
    sample_frame=PARTICIPANTS,      # List 2
    event_window=[-5, 10],          # choice 36: the paper's Figure 1 range
    real_dollars=2025,              # choice 35: the paper's dollars (CPI-U)
    topcode=200_000,                # choice 35: the paper's top-code on annual wages
    )

# ======== THE ANALYSIS: reads data/derived, writes results/
if DEBUG is None:
    runpy.run_path(str(HERE.parent / "analysis" / "tables.py"), run_name="__main__")

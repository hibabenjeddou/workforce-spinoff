'''
Build: the files the analysis reads, one run(...) line per module, in order, each argument written out.
Run: python code/build/metafile.py (from any folder; needs oi_tools; WF_DEIDENTIFIED set when SYNTHETIC makes the lists)
'''
import runpy
import sys
from pathlib import Path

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
if SYNTHETIC == "remake" or (SYNTHETIC and not (PARTICIPANTS.exists() and (DATA_DIR / "partitioned").exists())):
    for script in ("make_participants.py", "make_databank.py"):
        print(f"======== {script}", flush=True)
        runpy.run_path(str(Path(__file__).resolve().parent / "synthetic_db" / script), run_name="__main__")

paths = filepaths(debug=DEBUG)
preview_outputs(True, rows=5)

# ======== THE BUILD
# W-2 wages by event year, one row per person per event year
run("wages", debug=DEBUG, job=JOB,
    output=paths.build / "wages_panel.parquet",
    sample_frame=PARTICIPANTS,      # List 2
    event_window=[-5, 10],          # choice 36: the paper's Figure 1 range
    real_dollars=2021,              # choice 35: proposed, for Matt
    )

# For a Stata analysis: utilities.parquet_to_dta(<build file>) writes the .dta beside it.

'''
Every folder and file the build reads or writes. Paths start at the project root, so a script runs from anywhere.

filepaths(debug=DEBUG) gives the metafile its output folders; a debug run writes under .../debug/pik_ends_<DEBUG>/
and reads a small cut of the databank.
'''
import os
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]

# ======== read
DATA_DIR = ROOT / "data/raw"               # the databank (partitioned/{cohort}/): here the synthetic one
# the de-identified program files (ERA/, STED/, ...), in the shared Dropbox; only read
DEIDENTIFIED = Path(os.environ.get("WF_DEIDENTIFIED", DATA_DIR))

# ======== write
DERIVED = ROOT / "data/derived"            # the build's outputs
RESULTS = ROOT / "results"                 # the analysis's tables and figures
PAPER = ROOT / "paper"                     # the LaTeX that puts results/ into the results PDF
PARTICIPANTS_DEIDENTIFIED = DERIVED / "participants_deidentified.parquet"   # List 1
PARTICIPANTS = DERIVED / "participants.parquet"                             # List 2, with the fake pik


def filepaths(debug: str | None = None) -> SimpleNamespace:
    from utilities import debug_databank, set_sources     # here: utilities imports this file

    results, derived, databank = RESULTS, DERIVED, DATA_DIR
    if debug:
        results = results / "debug" / f"pik_ends_{debug}"
        derived = derived / "debug" / f"pik_ends_{debug}"
        databank = debug_databank(DATA_DIR, suffix=debug, extract=derived / "databank")
    set_sources(databank=databank)     # every call, so turning DEBUG off puts the modules back on the real bank
    return SimpleNamespace(build=derived, results=results, figures=results)

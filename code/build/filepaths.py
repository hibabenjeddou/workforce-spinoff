'''
Every folder and file the build reads or writes. Paths start at the project root, so a script runs from anywhere.
'''
import os
from pathlib import Path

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

'''
filepaths: every folder the build reads from or writes to, in one place.

Where the build reads: the databank, the ACS releases, the decennial censuses, the crosswalk weights,
the Opportunity Atlas and the county and CZ covariates. They sit outside a project -- the databank is
shared and read-only -- so DATA_DIR is the path to the outside: in the oi-build repo it is the synthetic
data/, and new_project.py sets a project's to the data it is pointed at, as an absolute path. Change it to
point the build somewhere else. The public tables sit beside the databank, in the same folder, unless the
PUBLIC_TABLES_DIR environment variable names another: the folder code/public/metafile.py tables writes.
utilities.SOURCES starts from these, and a module reads them through it without being told where they are.

Where the build writes: everything under output/, relative to the root the metafiles run from.
filepaths(debug=DEBUG) returns the folders:
    output    output/
    build     data/derived/, the build's outputs and the .dta files the analysis reads
    release   output/results/, the tables the analysis releases
    figures   output/figures/, the figures the analysis releases
    support   output/support/, what goes with the request and is never released
A debug run moves all four under output/debug/pik_ends_<DEBUG>/, never over real outputs, and reads a
small cut of the databank: the extract is built here, once, and SOURCES is pointed at it for the rest of
the session, so every module below follows without a line saying so.

The analysis's folders are the same ones, in code/analysis/programs/filepaths.do.
'''
import os
from pathlib import Path
from types import SimpleNamespace

# ======== where the build reads
DATA_DIR = Path("data/raw")            # the databank root (partitioned/{cohort}/) and the participant list
# the public tables: prepared from the pinned public sources by code/public/metafile.py tables. Beside the
# databank unless PUBLIC_TABLES_DIR says otherwise -- in a project, DATA_DIR is the real databank, shared
# and read-only, and the public tables are prepared once and shared too, but are not part of it
PUBLIC_DIR = Path(os.environ["PUBLIC_TABLES_DIR"]) if os.environ.get("PUBLIC_TABLES_DIR") else DATA_DIR
ACS_DIR = PUBLIC_DIR / "neighborhoods"     # the ACS characteristics releases
ACS_METADATA = ACS_DIR / "metadata"        # cached variable lists, one file per release: acs5_{year}.parquet
DECENNIAL_DIR = ACS_DIR / "decennial"      # the decennial censuses behind the years the ACS does not reach
CROSSWALK_DIR = ACS_DIR / "crosswalk"      # weights taking one boundary vintage's geographies onto another's
ATLAS_DIR = PUBLIC_DIR / "atlas"           # Opportunity Atlas, {level}_outcomes.parquet and {level}_covariates.parquet
COVARIATES_DIR = PUBLIC_DIR / "covariates" # county and CZ covariates, one row per place (docs/public_tables_design.md)

# ======== where the build writes
OUTPUT = Path("output")                # what the analysis releases: results/, figures/, support/
DERIVED = Path("data/derived")         # what the build writes: parquet, and the .dta the analysis reads


def filepaths(debug: str | None = None) -> SimpleNamespace:
    # here rather than at the top: utilities reads the constants above, so it imports this file first
    from utilities import debug_databank, set_sources

    output, derived = OUTPUT, DERIVED
    databank = DATA_DIR                  # the real one, unless this is a debug run
    if debug:
        output = output / "debug" / f"pik_ends_{debug}"
        derived = derived / "debug" / f"pik_ends_{debug}"
        databank = debug_databank(DATA_DIR, suffix=debug, extract=derived / "databank")

    # set every time, not only for a debug run: re-running SETTINGS with DEBUG turned back off has to
    # put the modules back on the real databank, or the rest of the session would quietly stay on the
    # extract while writing to the real output folder
    set_sources(databank=databank)
    return SimpleNamespace(output=output, build=derived, release=output / "results",
                           figures=output / "figures", support=output / "support")

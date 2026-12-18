# copied from oi-build (master zip of 2026-12-11, no commit hash): code/build/modules/sample_frame.py
'''
sample_frame

Objective
    Build the analysis sample: one row per person born in the birth cohorts of interest. It is the
    first line of the build, and every line below names the file it writes as sample_frame=, so the
    people a module covers are decided here and read from a file rather than carried along.

    A person only appears in the tax years they filed in, so every year of the requested cohorts'
    folders is read to find everyone; the output is one row per person, not per person-year.

Options (arguments on this module's line in a metafile)
    cohorts            [FIRST, LAST]: the birth cohorts to cover, inclusive (required)

Sample
    This is what builds a frame, so it takes no sample_frame of its own: cohorts= is what limits it.

Columns
    pik, yob

Validation checks
    Only what something upstream of this module could break: the rows come from utilities.scan, which
    reads a folder per cohort.
    - no missing piks, and one row per pik: later lines read this as a list of people. Both are Matt's.
    - every yob is one of the cohorts asked for: catches the wrong column being read as yob.

Output
    the file named by output (output/examples/all_modules/sample_frame.parquet in the metafile), and beside it a copy named
    after the cohorts (sample_frame_{first}_{last}.parquet). The copy is what lets two ranges be built
    one after the other without overwriting each other, so a later line can name either.
'''
from pathlib import Path
import polars as pl
from utilities import PIK, save, scan


# ======== checks

def validate(frame: pl.DataFrame, cohorts: list[int]):
    """Each one fires on a break in this module: the wrong key column, no collapse to one row per
    person, the wrong column read as yob."""
    assert frame[PIK].null_count() == 0, "missing piks"
    assert frame[PIK].n_unique() == frame.height, "duplicate piks"
    assert frame["yob"].is_in(cohorts).all(), "unexpected birth cohort"


# ======== metafile interface

DEMO = {}  # the frame is one row per person, so there is nothing to show per child


def run(output: Path, cohorts: list[int]) -> pl.DataFrame:
    """One row per person born in cohorts, written to output and to a copy named after the range."""
    output, (first, last) = Path(output), cohorts
    if last < first:
        raise ValueError(f"cohorts=[{first}, {last}] is empty: give the first cohort then the last")
    wanted = list(range(first, last + 1))
    # the full schema, so files that do not all hold the same columns still read: a missing one is null
    frame = (scan(wanted).select(PIK, "yob")
             .unique(subset=PIK)
             .sort(PIK)  # keep row order stable across runs for disclosure checks
             .collect(engine="streaming"))  # batched, so a wide range of cohorts need not fit at once
    validate(frame, wanted)

    save(frame, output, {"people": frame.height, "cohorts": frame["yob"].n_unique()})
    # written from the frame, not copied from output: one job per cohort shares that path
    named = output.parent / f"sample_frame_{first}_{last}{output.suffix}"
    if named != output:
        save(frame, named, {"people": frame.height})
    return frame


if __name__ == "__main__":
    raise SystemExit("run this module from a metafile: code/build/metafile.py, or one in templates/examples/")

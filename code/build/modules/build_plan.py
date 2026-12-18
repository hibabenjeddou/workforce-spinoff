# copied from oi-build (master zip of 2026-12-11, no commit hash): code/build/modules/build_plan.py
'''
build_plan: lets make run a metafile one line at a time, and lines that don't need each other at once.

A metafile that takes its run and handoff from Steps (code/build/metafile.py, here and in every project)
reads its command line:

    python code/build/metafile.py                      the whole build, in order, as before
    python code/build/metafile.py --plan steps.mk      a make rule for each line; nothing is run
    python code/build/metafile.py --only <output>      only the line that writes <output>

A line's prerequisites are the outputs of earlier lines that it names among its arguments -- the rule every
metafile already follows: no line reads another's output unless its line says so. So make reads the order
off the lines themselves, and it is never written down a second time. The project's code/Makefile is what
calls these. Paths given to --plan and --only are from the project's root, where the metafile runs. An output with no
extension is a folder (acs_pre2005_construct writes one), and make follows the file .built that the line
writes in it when it finishes: a folder's own time changes whenever anything touches what is in it.
'''
import argparse
from pathlib import Path

from utilities import parquet_to_dta
from utilities import run as run_module


class Steps:
    """The metafile's lines, each run, skipped, or written down as a make rule, as its command line asks."""

    def __init__(self):
        parser = argparse.ArgumentParser(description="Run a build, or one line of it, or plan it for make.")
        parser.add_argument("--plan", type=Path, help="write a make rule for each line to this file, and run nothing")
        parser.add_argument("--only", help="run only the line that writes this output")
        args = parser.parse_args()
        self.plan, self.only = args.plan, args.only
        self.outputs = {}            # what each line so far writes -> the file make follows for it
        if self.plan:
            self.plan.parent.mkdir(parents=True, exist_ok=True)
            self.plan.write_text("# One rule per line of the build, written by its --plan: each waits for the\n"
                                 "# earlier outputs its line names. Included by the Makefile; not edited by hand.\n")

    def run(self, module: str, output: Path, **options):
        """One line of the build: written down as a rule, skipped, or run."""
        if self.plan:
            if options.get("debug"):
                raise SystemExit("make runs full builds: set DEBUG = None")
            inputs = [value for value in options.values() if isinstance(value, Path)]
            return self._rule(module, output, inputs)
        if self.only in (None, followed(output).as_posix()):
            result = run_module(module, output=output, **options)
            if followed(output) != Path(output):
                followed(output).touch()
            return result

    def handoff(self, parquet: Path):
        """The .dta beside a build output, for a Stata analysis to read."""
        dta = parquet.with_suffix(".dta")
        if self.plan:
            return self._rule("hand-off to Stata", dta, [parquet])
        if self.only in (None, dta.as_posix()):
            parquet_to_dta(parquet)
            print(f"for Stata: {dta.as_posix()}")

    def _rule(self, what: str, output: Path, inputs: list[Path]):
        """The make rule for one line: its output waits for the earlier outputs among its inputs."""
        target = followed(output).as_posix()
        if " " in target:
            raise SystemExit(f"make cannot handle a space in a path: {target}")
        prerequisites = [f"$(ROOT)/{self.outputs[p.as_posix()]}" for p in inputs if p.as_posix() in self.outputs]
        self.outputs[Path(output).as_posix()] = target
        with self.plan.open("a") as f:
            f.write(f"\n# {what}\nBUILD_OUTPUTS += $(ROOT)/{target}\n"
                    f"$(ROOT)/{target}: {' '.join(prerequisites)}\n\t$(BUILD) --only {target}\n")


def followed(output: Path) -> Path:
    """The file make follows for an output: the output itself, or for a folder the .built written in it."""
    return Path(output) / ".built" if not Path(output).suffix else Path(output)

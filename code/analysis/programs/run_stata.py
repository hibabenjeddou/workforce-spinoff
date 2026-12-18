# copied from oi-build (master zip of 2026-12-11, no commit hash): code/analysis/programs/run_stata.py
'''
run_stata: run a do-file in Stata's batch mode, and fail when it fails. What a project's code/Makefile runs
Stata with, from its own copy in code/analysis/programs/.

    python code/analysis/programs/run_stata.py code/analysis/modules/commute_regressions.do --log output/analysis/commute_regressions.log

Stata in batch mode exits 0 even when the do-file stops with an error, so this reads the log, and exits 1
with the log's end printed when it holds an error. It runs Stata from the root -- the folder holding code/,
a project's or this repo's, which the do-files expect, or, copied anywhere without one, the folder it is
run in -- and on Windows with its window hidden: started from a shell, a visible batch Stata can sit without
running. Paths are from the folder this is run in. Stata is STATA, if set; else the first install found,
MP before SE before BE (as oi-tools finds it for a PBS job): on Windows in C:\\Program Files\\Stata*, the
newest folder first, and elsewhere stata-mp, stata-se, stata-be or stata on the PATH.

submit() is what code/analysis/metafile.py runs each line with: this, here or as a PBS job.
'''
import argparse
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

# the folder holding code/, a project's or this repo's; else, copied anywhere else, the folder it is run in
ROOT = next((p for p in Path(__file__).resolve().parents if (p / "code").is_dir()), Path.cwd().resolve())
EDITIONS = ("mp", "se", "be")   # the fastest first


def stata() -> str:
    """The Stata executable: STATA if set, else the first install found, MP before SE before BE."""
    if os.environ.get("STATA"):
        return os.environ["STATA"]
    if platform.system() == "Windows":   # Stata's installer puts nothing on the PATH
        folders = sorted(Path(r"C:\Program Files").glob("Stata*"), reverse=True)
        found = [exe for e in EDITIONS for d in folders if (exe := d / f"Stata{e.upper()}-64.exe").exists()]
    else:
        found = [exe for name in (*(f"stata-{e}" for e in EDITIONS), "stata") if (exe := shutil.which(name))]
    if not found:
        raise SystemExit("no Stata found: set STATA to its executable")
    return str(found[0])


def submit(dofile: str, args: list[str], log: str, job: str | None = None, mem: str = "8G", cpus: int = 2):
    """dofile run by this script: here (job=None), or as a PBS job (job="submit") waited on until it ends.
    Either way a do-file that stops with an error stops the caller, so the lines after it never run."""
    command = [dofile, *args, "--log", log]
    name = args[0] if args else Path(dofile).stem
    if job is None:
        done = subprocess.run([sys.executable, __file__, *command], cwd=ROOT, check=False)
        if done.returncode:
            raise SystemExit(f"{name} did not finish: see {log}")
        return
    if job != "submit":
        raise ValueError(f'job is None (run here) or "submit" (a PBS job), not {job!r}')
    if shutil.which("qsub") is None:
        raise SystemExit(f"PBS is not available here (no qsub), so {name} cannot be submitted: "
                         "set JOB = None in the metafile to run the analysis here")
    from oi_tools.pbs import submit_job   # here, so the script runs without oi-tools when nothing is submitted
    submit_job(Path(__file__), command, wait=True, base_job_name=name, mem=mem, cpus=cpus, cwd=ROOT)


def main():
    parser = argparse.ArgumentParser(description="Run a do-file in batch mode; exit 1 if it stops with an error.")
    parser.add_argument("dofile")
    parser.add_argument("args", nargs="*", help="passed on to the do-file")
    parser.add_argument("--log", type=Path, help="where to keep the log (default: the repo root)")
    a = parser.parse_args()
    dofile = Path(a.dofile).resolve().relative_to(ROOT).as_posix()   # from the root: no spaces for Stata to parse
    # batch mode writes the log in the working folder, named after the do-file -- or after the last
    # argument, when that one is a path, or after all of them together when the last is not
    names = [Path(dofile).stem] + ([Path(a.args[-1]).name, Path(" ".join(a.args)).name] if a.args else [])
    for name in names:
        (ROOT / f"{name}.log").unlink(missing_ok=True)

    hidden = None
    if platform.system() == "Windows":
        hidden = subprocess.STARTUPINFO()
        hidden.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        hidden.wShowWindow = 0
    flag = "/e" if platform.system() == "Windows" else "-b"
    subprocess.run([stata(), flag, "do", dofile, *a.args], cwd=ROOT, startupinfo=hidden, check=False)

    log = next((ROOT / f"{name}.log" for name in names if (ROOT / f"{name}.log").exists()), None)
    if log is None:
        raise SystemExit(f"Stata wrote no log for {dofile}")
    text = log.read_text(errors="replace")
    if a.log:
        a.log.parent.mkdir(parents=True, exist_ok=True)
        log = log.replace(a.log)
    errors = re.findall(r"^r\((\d+)\);", text, re.MULTILINE)
    if errors:
        print("\n".join(text.splitlines()[-40:]), file=sys.stderr)
        raise SystemExit(f"{dofile} stopped with r({errors[0]}): see {log.as_posix()}")
    print(f"{dofile} finished: log in {log.as_posix()}")


if __name__ == "__main__":
    main()

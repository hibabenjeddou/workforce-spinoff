'''
Table 1 (the participants) and Table 2 (the effects), as LaTeX in results/. Reads data/derived only.
Run by code/build/metafile.py, or on its own: python code/analysis/tables.py

Table 1  one row per program, treated and control side by side, then All (everyone, no split): N, % female, race
         (% white, % Black, % Hispanic, % other), mean age at enrollment, pre-program earnings (mean W-2 over event
         years -3 to -1). Choices 50-52, 54.
Table 2  one row per program: raw treated minus control in each program-site cell (PTC one cell, LA pooled: 37 cells),
         averaged over the program's cells weighted by number treated. No All row (choice 53).
Dollars: wages_real, 2025 dollars, top-coded at $200,000 a year (choice 35).
'''
import sys
from pathlib import Path

import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "build"))
from filepaths import DERIVED, PARTICIPANTS, RESULTS

# ======== SETTINGS
PROGRAMS = {"ERA": "ERA", "SEIS": "SEIS", "WorkAdvance": "WorkAdvance", "STED": "STED",
            "PACE": "Year Up PACE", "PTC": "Year Up PTC"}           # row order: by enrollment years
PRE, POST = (-3, -1), (2, 5)                                         # choices 25, 42
CELL = pl.when(pl.col("program") == "PTC").then(pl.lit("all")).otherwise(pl.col("site"))   # choice 53: PTC is one cell
# choice 52: race groups. Hispanic origin first, then the race of everyone else
RACE = (pl.when(pl.col("hisp") == "Y").then(pl.lit("hispanic"))
        .when(pl.col("race") == "white").then(pl.lit("white"))
        .when(pl.col("race") == "black").then(pl.lit("black"))
        .when(pl.col("race").is_not_null()).then(pl.lit("other")))

# ======== ONE ROW PER PERSON
panel = pl.read_parquet(DERIVED / "wages_panel.parquet")
people = (pl.read_parquet(PARTICIPANTS).select("pik", "program", "site", "treated")
          .join(pl.read_parquet(DERIVED / "demographics.parquet").select("pik", "gender", "race", "hisp"),
                on="pik", how="left", validate="1:1")
          .join(panel.group_by("pik").agg(age=(pl.col("enroll_year") - pl.col("yob")).first(),
                                           pre=pl.col("wages_real").filter(pl.col("event_year").is_between(*PRE)).mean(),
                                           post=pl.col("wages_real").filter(pl.col("event_year").is_between(*POST)).mean()),
                on="pik", how="left", validate="1:1")
          .with_columns(race_group=RACE, cell=CELL))
assert people["pre"].null_count() == 0 and people["post"].null_count() == 0, "someone lacks the pre or post years"

# ======== TABLE 1
STATS = [pl.len().alias("n"),
         (pl.col("gender").eq("female").mean() * 100).alias("female"),
         *[(pl.col("race_group").eq(g).mean() * 100).alias(g) for g in ("white", "black", "hispanic", "other")],
         pl.col("age").mean().alias("age"), pl.col("pre").mean().alias("pre")]
table1 = {p: {t: people.filter((pl.col("program") == p) & (pl.col("treated") == t)).select(STATS).row(0, named=True)
              for t in (1, 0)}
          for p in PROGRAMS}
table1_all = people.select(STATS).row(0, named=True)

# ======== TABLE 2: raw treated minus control per cell, averaged over cells by number treated
cells = (people.group_by("program", "cell")
         .agg(treated_mean=pl.col("post").filter(pl.col("treated") == 1).mean(),
              control_mean=pl.col("post").filter(pl.col("treated") == 0).mean(),
              n_treated=(pl.col("treated") == 1).sum()))
assert cells.height == 37, f"expected the paper's 37 cells, found {cells.height}"
weighted = lambda c: ((pl.col(c) * pl.col("n_treated")).sum() / pl.col("n_treated").sum()).alias(c.removesuffix("_mean"))
table2 = {r["program"]: r for r in cells.group_by("program").agg(map(weighted, ["treated_mean", "control_mean"]))
          .iter_rows(named=True)}


# ======== LATEX
def whole(x): return f"{x:,.0f}"
def pct(x): return f"{x:.1f}"


def write(name: str, columns: str, header: list[str], body: list[str]):
    lines = [r"\begin{tabular}{" + columns + "}", r"\toprule", *header, r"\midrule", *body, r"\bottomrule", r"\end{tabular}", ""]
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / name).write_text("\n".join(lines), encoding="utf-8")
    print(RESULTS / name, *lines, sep="\n")


T1 = [("n", whole, "N"), ("female", pct, r"\% female"), ("white", pct, r"\% white"), ("black", pct, r"\% Black"),
      ("hispanic", pct, r"\% Hispanic"), ("other", pct, r"\% other"), ("age", pct, "Age"),
      ("pre", whole, "Pre-program earnings")]
write("table1_participants.tex", "l" + "rr" * len(T1),
      [" & " + " & ".join(rf"\multicolumn{{2}}{{c}}{{{h}}}" for _, _, h in T1) + r" \\",
       "".join(rf"\cmidrule(lr){{{2 + 2 * i}-{3 + 2 * i}}}" for i in range(len(T1))),
       "Program & " + " & ".join(["T & C"] * len(T1)) + r" \\"],
      [" & ".join([PROGRAMS[p]] + [fmt(arm[t][key]) for key, fmt, _ in T1 for t in (1, 0)]) + r" \\" for p, arm in table1.items()]
      + [r"\midrule", " & ".join(["All"] + [rf"\multicolumn{{2}}{{c}}{{{fmt(table1_all[key])}}}" for key, fmt, _ in T1]) + r" \\"])

write("table2_effects.tex", "lrrr",
      [r"Program & Treated & Control & Treated $-$ control \\"],
      [" & ".join([PROGRAMS[p], *map(whole, [r["treated"], r["control"], r["treated"] - r["control"]])]) + r" \\"
       for p in PROGRAMS for r in [table2[p]]])

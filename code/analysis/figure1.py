'''
The paper's Figure 1, one PDF per panel in results/ (choice 37). Raw means of W-2 wages with 95% confidence intervals,
2025 dollars, top-coded (choice 35); the same people in every plotted year (checked).

    A  Year Up PACE, nine sites pooled, 2013-2014 enrollment in event time, event year 0 shown as 2014: 2010-2024
    B  the same people, treated minus control
    C  SEIS Per Scholas, calendar years 2001-2015
    D  STED LA Paid Work Experience and the LA control, calendar years 2009-2024

The paper's DML series (DML Control, DML Estimate) are not drawn: the pipeline has no DML estimator.
Run by code/build/metafile.py, or on its own: python code/analysis/figure1.py
'''
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import polars as pl
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, MultipleLocator

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "build"))
from filepaths import DERIVED, PARTICIPANTS, RESULTS

# ======== SETTINGS: the paper's panels (choice 37): who, the x variable, the years shown, the shaded year, the x ticks
PANELS = {
    "A": (pl.col("program") == "PACE",
          pl.col("event_year") + 2014, (2010, 2024), 2014, range(2010, 2025, 2)),
    "C": (pl.col("program").eq("SEIS") & pl.col("site").eq("PS"),
          pl.col("yr"), (2001, 2015), 2005, range(2001, 2016, 2)),
    "D": (pl.col("program").eq("STED") & pl.col("site").eq("LA") & (pl.col("arm").eq("PWE") | pl.col("treated").eq(0)),
          pl.col("yr"), (2009, 2024), 2013, range(2009, 2024, 2)),
}
TREATED, CONTROL, ESTIMATE, BAND = "#2CB1A0", "#F4A62A", "#F7CB16", "#EBEBEB"
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman"], "font.size": 8,
                     "axes.spines.top": False, "axes.spines.right": False})

panel = (pl.read_parquet(DERIVED / "wages_panel.parquet")
         .join(pl.read_parquet(PARTICIPANTS).select("pik", "arm"), on="pik", how="left", validate="m:1"))


def series(who, x, years):
    """Mean, 95% half-width and N by year and arm; every year must hold the arm's full sample."""
    rows = panel.filter(who).with_columns(x=x).filter(pl.col("x").is_between(*years))
    out = (rows.group_by("treated", "x").agg(mean=pl.col("wages_real").mean(), n=pl.len(),
                                             ci=1.96 * pl.col("wages_real").std() / pl.len().sqrt())
           .sort("treated", "x"))
    people = rows.group_by("treated").agg(people=pl.col("pik").n_unique())
    assert out.join(people, on="treated").filter(pl.col("n") != pl.col("people")).is_empty(), "a year lacks some people"
    assert out.height == 2 * (years[1] - years[0] + 1), "a year is missing"
    return out


def dollars(zero):
    return FuncFormatter(lambda v, _: zero if v == 0 else ("-" if v < 0 else "") + f"\\${abs(v) / 1000:.0f}K")


def draw(name, ylabel, band, years, ticks, lines, step, zero):
    fig, ax = plt.subplots(figsize=(3.3, 2.3))
    ax.axvspan(band - 0.4, band + 0.4, ymax=0.9, color=BAND, lw=0, zorder=0)
    ax.text(band, 0.92, "Treatment", transform=ax.get_xaxis_transform(), ha="center", va="bottom", style="italic")
    for label, color, s in lines:
        ax.errorbar(s["x"], s["mean"], yerr=s["ci"], color=color, marker="o", ms=4, lw=1.2, elinewidth=0.8, capsize=1.5,
                    label=label)
    ax.set_xlim(years[0] - 0.4, years[1] + 0.4)
    ax.set_xticks(list(ticks))
    ax.yaxis.set_major_locator(MultipleLocator(step))
    ax.yaxis.set_major_formatter(dollars(zero))
    top = max((s["mean"] + s["ci"]).max() for _, _, s in lines)
    bottom = min(0, min((s["mean"] - s["ci"]).min() for _, _, s in lines))
    ax.set_ylim(bottom - 0.05 * (top - bottom), top + 0.15 * (top - bottom))
    ax.set_xlabel("Year")
    ax.set_ylabel(ylabel)
    ax.legend(handles=[Line2D([], [], color=c, marker="o", ls="", ms=4, label=l) for l, c, _ in lines],
              loc="lower right", frameon=False, handletextpad=0.2)
    fig.tight_layout()
    RESULTS.mkdir(parents=True, exist_ok=True)
    fig.savefig(RESULTS / f"figure1_panel{name}.pdf")
    plt.close(fig)
    print(RESULTS / f"figure1_panel{name}.pdf")
    for label, _, s in lines:
        print(" ", label, "N", s["n"][0], "|", " ".join(f"{x}:{m:,.0f}" for x, m in zip(s["x"], s["mean"])))


# ======== PANELS A, C, D: treated and control means
for name, (who, x, years, band, ticks) in PANELS.items():
    s = series(who, x, years)
    treated, control = s.filter(pl.col("treated") == 1), s.filter(pl.col("treated") == 0)
    draw(name, "Mean W-2 Wage Earnings", band, years, ticks, [("RCT Treated", TREATED, treated), ("RCT Control", CONTROL, control)],
         10_000, "0")

    # ======== PANEL B: treated minus control for panel A's people
    if name == "A":
        effect = treated.join(control, on="x", suffix="_c").select(
            "x", "n", mean=pl.col("mean") - pl.col("mean_c"), ci=(pl.col("ci") ** 2 + pl.col("ci_c") ** 2).sqrt())
        draw("B", "Estimated Effect on W-2 Earnings", band, years, ticks, [("RCT Estimate", ESTIMATE, effect)], 5_000, "\\$0")

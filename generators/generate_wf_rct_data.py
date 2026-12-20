import argparse
from pathlib import Path
import random

import polars as pl

from piks_by_cohort import DATA_DIR, scan_cohort

INPUT_DIR = (
    Path.home() / "Library/CloudStorage/Dropbox-OpportunityInsights"
    / "Opportunity Insights Shared Workspace/Research files/outside/workforce_training"
    / "data/derived/general"
)

ENROLLMENT_YEARS = {
    "ERA": (2002, 2004),
    "SEIS": (2003, 2008),
    "WA": (2012, 2013),
    "YU_PACE": (2013, 2014),
    "YU_PTC": (2018, 2019),
    "STED": (2011, 2016),
}

PROGRAM_CODES = {
    "YearUp PTC": "YU_PTC",
    "YearUp PACE": "YU_PACE",
    "WorkAdvance": "WA",
}
SITE_CODES = {
    "SEIS": {"JVS Boston": "JVS", "Per Scholas": "PS", "Project QUEST": "QP"},
    "WA": {
        "Madison Strategies": "MS",
        "Per Scholas": "PS",
        "St Nicks Alliance": "SN",
        "Towards Employment": "TE",
    },
}
CONTROL_GROUPS = {"C", "Control", "PACE - Control", "IES RCT - Control"}
TREATMENT_GROUPS = {"E", "O", "P", "P1", "P2", "Treatment",
                    "PACE - Treatment", "IES RCT - Treatment"}


def read_mean_ages(path):
    ages = pl.read_csv(path).filter(pl.col("program_name") != "YearUp Mini")
    arms = dict.fromkeys(CONTROL_GROUPS, 0) | dict.fromkeys(TREATMENT_GROUPS, 1)
    ages = ages.with_columns(
        pl.col("program_name").replace(PROGRAM_CODES).alias("program"),
        pl.col("group").replace_strict(arms, return_dtype=pl.Int8).alias("treat"),
    ).with_columns(
        pl.struct("program", "site").map_elements(
            lambda row: SITE_CODES.get(row["program"], {}).get(row["site"], row["site"]),
            return_dtype=pl.String,
        ).alias("site")
    )

    # The arm counts for Year Up are pooled. Site/arm weights are unavailable
    # for those counts, so use the unweighted mean of the reported site means.
    return ages.with_columns(
        pl.when(pl.col("program").is_in(["YU_PTC", "YU_PACE"]))
        .then(pl.lit("all")).otherwise(pl.col("site")).alias("site")
    ).group_by("program", "site", "treat").agg(pl.col("mean_age_enroll").mean())


def cohort_piks(data_dir, cohort):
    return (
        scan_cohort(data_dir, cohort)
        .select("pik")
        .drop_nulls()
        .unique()
        .sort("pik")
        .collect()
        .get_column("pik")
        .to_list()
    )


def generate(input_dir: Path = INPUT_DIR, data_dir: Path = DATA_DIR):
    counts = pl.read_csv(input_dir / "wf_rct_samplesize_by_treat.csv").unpivot(
        on=["n_0", "n_1"], index=["program", "site"],
        variable_name="arm", value_name="count",
    ).with_columns(
        pl.col("arm").str.strip_prefix("n_").cast(pl.Int8).alias("treat")
    )
    arms = counts.join(
        read_mean_ages(input_dir / "soo2026_rct_avg_age.csv"),
        on=["program", "site", "treat"], how="left", validate="1:1",
    ).sort("program", "site", "treat")
    missing = arms.filter(pl.col("mean_age_enroll").is_null())
    if missing.height:
        raise ValueError(f"Missing mean enrollment ages for {missing.rows()}")

    enrollment_years = pl.DataFrame([
        {"program": program, "year": year, "offset": year - start, "years": end - start + 1}
        for program, (start, end) in ENROLLMENT_YEARS.items()
        for year in range(start, end + 1)
    ])
    arms = arms.join(enrollment_years, on="program", how="left")
    missing_years = arms.filter(pl.col("year").is_null())
    if missing_years.height:
        raise ValueError(f"Missing enrollment ranges for {missing_years['program'].unique().to_list()}")

    # Allocate each arm's count evenly, giving any remainder to the earliest years.
    arms = arms.with_columns(
        (pl.col("year") - pl.col("mean_age_enroll").round().cast(pl.Int64)).alias("cohort"),
        (pl.col("count") // pl.col("years")
         + (pl.col("offset") < pl.col("count") % pl.col("years")).cast(pl.Int64)).alias("count"),
    ).sort("program", "site", "treat", "cohort")
    arms = arms.filter(pl.col("count") > 0)
    piks = {cohort: cohort_piks(data_dir, cohort) for cohort in arms["cohort"].unique()}
    rng = random.Random(20260101)

    participants = []
    for (_, _, cohort), group in arms.partition_by(
        ["program", "site", "cohort"], as_dict=True, maintain_order=True
    ).items():
        # Split the pool when both arms at a site draw from the same cohort.
        pool = piks[cohort].copy()
        rng.shuffle(pool)
        for index, arm in enumerate(group.iter_rows(named=True)):
            eligible = pool[index::group.height]
            if not eligible:
                raise ValueError(f"No eligible PIKs for {arm}")
            count = arm["count"]
            selected = eligible[:count]
            if count > len(eligible):
                selected += rng.choices(eligible, k=count - len(eligible))
            participants.append(pl.DataFrame({
                "pik": selected,
                "program": arm["program"],
                "site": arm["site"],
                "treat": arm["treat"],
                "cohort": cohort,
            }))

    if not participants:
        return pl.DataFrame(schema={
            "pik": pl.String, "program": pl.String, "site": pl.String,
            "treat": pl.Int64, "cohort": pl.Int64,
        })
    return pl.concat(participants).sort("program", "site", "treat", "pik")


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic workforce RCT participants.")
    parser.add_argument("--input-dir", type=Path, default=INPUT_DIR, help="Directory containing the arm counts and mean ages CSVs")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR, help="Synthetic databank directory")
    parser.add_argument("--output", type=Path, help="Output parquet (default: wf_rct_data.parquet in the databank directory)")
    args = parser.parse_args()
    data = generate(args.input_dir, args.data_dir)
    output = args.output or args.data_dir / "wf_rct_data.parquet"
    output.parent.mkdir(parents=True, exist_ok=True)
    data.write_parquet(output)
    print(f"Wrote {data.height:,} rows to {output}")


if __name__ == "__main__":
    main()

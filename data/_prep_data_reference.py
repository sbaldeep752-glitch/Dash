"""Build the self-contained data/ folder for the WH065 Streamlit dashboard.

Every output file traces to one of the uploaded deliverables. Nothing is invented.
"""
import json
import os
import shutil

import numpy as np
import pandas as pd

SRC_BUNDLE = "bundle"
SRC_VAL = "validation/WH065_validation_deliverables"
XLSX_OPT = "/mnt/user-data/uploads/WH065_Optimization_Results.xlsx"
XLSX_VAL = f"{SRC_VAL}/02_baseline_validation/WH065_PSO_historical_validation.xlsx"
XLSX_ABL = f"{SRC_VAL}/04_ablation_three_way/WH065_ablation_three_way_comparison.xlsx"

OUT = "wh065_dashboard/data"
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- per-row run
# Workbook sheet carries oem_kw / oem_ratio / abs_residual_kw; the CSV carries
# the penalty and gate columns. Merge on timestamp so nothing is lost.
wb = pd.read_excel(XLSX_OPT, "Per-Row Results")
csv = pd.read_csv(f"{SRC_BUNDLE}/02_data/pso_per_row_results.csv")
wb["timestamp"] = pd.to_datetime(wb["timestamp"])
csv["timestamp"] = pd.to_datetime(csv["timestamp"])

extra = [c for c in csv.columns if c not in wb.columns or c == "timestamp"]
per_row = wb.merge(csv[extra], on="timestamp", how="left", validate="one_to_one")
assert len(per_row) == 4292, len(per_row)
assert per_row["net_score_kw"].notna().all()

per_row["residual_kw"] = per_row["actual_kw"] - per_row["pred_current_kw"]
per_row["ws_bin05"] = (np.floor(per_row["ws_corrected"] / 0.5) * 0.5).round(2)
per_row["oem_ratio_pct"] = per_row["oem_ratio"] * 100.0
per_row["date"] = per_row["timestamp"].dt.date.astype(str)
per_row = per_row.sort_values("timestamp").reset_index(drop=True)
per_row.to_parquet(f"{OUT}/pso_per_row.parquet", index=False)
print("pso_per_row.parquet", per_row.shape)

# ------------------------------------------------------- OEM reference curve
oem = (
    per_row.groupby("ws_bin05", as_index=False)
    .agg(oem_kw=("oem_kw", "median"), n=("oem_kw", "size"))
    .sort_values("ws_bin05")
)
oem.to_csv(f"{OUT}/oem_curve.csv", index=False)
print("oem_curve.csv", oem.shape)

# ------------------------------------------------------------- validation set
val_a = pd.read_excel(XLSX_VAL, "PerRow_PoolA")
val_b = pd.read_excel(XLSX_VAL, "PerRow_PoolB")
occ = pd.read_excel(XLSX_VAL, "Occupancy")
cells = pd.read_excel(XLSX_VAL, "Cells_PoolA")
bins = pd.read_excel(XLSX_VAL, "BinTrends")

occ["timestamp"] = pd.to_datetime(occ["timestamp"])
occ_cols = [
    "timestamp", "slice_n",
    "pitch_rec", "pitch_dir", "pitch_seen_rec", "pitch_seen_cur",
    "rpm_rec", "rpm_dir", "rpm_seen_rec", "rpm_seen_cur",
    "yaw_rec", "yaw_dir", "yaw_seen_rec", "yaw_seen_cur",
]

SEEN = ["pitch_seen_rec", "rpm_seen_rec", "yaw_seen_rec"]
CONTRA = ["contradicted", "weak-contra"]


def build_pool(val, label):
    val = val.copy()
    val["timestamp"] = pd.to_datetime(val["timestamp"])
    m = val.merge(occ[occ_cols], on="timestamp", how="left", validate="one_to_one")

    # Direction test: no strong or weak contradiction at row level.
    m["direction_ok"] = ~m["row_verdict"].isin(CONTRA)
    # Precedent test: every axis that was actually moved points at a setpoint
    # the turbine has occupied under matched conditions. NaN = axis not moved.
    m["precedent_ok"] = (m[SEEN].fillna(1) > 0).all(axis=1)
    m["compliant"] = m["direction_ok"] & m["precedent_ok"]
    m["min_sightings"] = m[SEEN].min(axis=1)
    m["axes_supported"] = (
        m[["pitch_verdict", "rpm_verdict", "yaw_verdict"]].eq("supported").sum(axis=1)
    )
    m["axes_contradicted"] = (
        m[["pitch_verdict", "rpm_verdict", "yaw_verdict"]].eq("contradicted").sum(axis=1)
    )
    # Most conservative of the three magnitude estimates on the record.
    m["floor_uplift_kw"] = m[
        ["uplift_kw", "rescored_uplift_kw", "hist_implied_dP_kw"]
    ].min(axis=1)
    m["pool"] = label
    print(
        f"  pool {label}: n={len(m)}  supported={(m.row_verdict == 'supported').sum()}"
        f"  contradicted={(m.row_verdict == 'contradicted').sum()}"
        f"  compliant={m.compliant.sum()} ({m.compliant.mean() * 100:.1f}%)"
    )
    return m


print("validation:")
va = build_pool(val_a, "A")
vb = build_pool(val_b, "B")
pd.concat([va, vb], ignore_index=True).to_parquet(f"{OUT}/validation_perrow.parquet", index=False)
cells.to_csv(f"{OUT}/validation_cells.csv", index=False)
bins.to_csv(f"{OUT}/validation_bintrends.csv", index=False)
print("validation_perrow.parquet", len(va) + len(vb))

# ------------------------------------------------------------- run comparison
rc = pd.read_excel(XLSX_OPT, "Run Comparison", header=3).iloc[:4]
rc = rc.dropna(axis=1, how="all")
rc.to_csv(f"{OUT}/run_comparison.csv", index=False)
print("run_comparison.csv", rc.shape)

abl = pd.read_excel(XLSX_ABL, "ThreeWaySummary")
abl.to_csv(f"{OUT}/ablation_three_way.csv", index=False)
print("ablation_three_way.csv", abl.shape)

# --------------------------------------------------------------- small tables
shutil.copy(f"{SRC_BUNDLE}/02_data/wh065_error_by_sector.csv", f"{OUT}/error_by_sector.csv")
shutil.copy(f"{SRC_BUNDLE}/02_data/wh065_error_by_sector_res70.csv", f"{OUT}/error_by_sector_res70.csv")
shutil.copy(f"{SRC_BUNDLE}/02_data/wh065_pitch_sensitivity_data.csv", f"{OUT}/pitch_sensitivity.csv")
shutil.copy(
    f"{SRC_BUNDLE}/02_data/wh065_boundary_highconfidence_points.csv",
    f"{OUT}/high_confidence_points.csv",
)
shutil.copy(f"{SRC_BUNDLE}/02_data/pso_per_row_results.csv", f"{OUT}/../models/.keep_placeholder") if False else None

manifest = json.load(open("trust_pkg/results/run_manifest.json"))
json.dump(manifest, open(f"{OUT}/run_manifest.json", "w"), indent=2)
print("run_manifest.json ok")

print("\nDone ->", OUT)

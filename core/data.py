"""Cached loaders. Both files were written from the delivered artifacts."""
import numpy as np
import pandas as pd
import streamlit as st

from core.config import DATA


@st.cache_data(show_spinner=False)
def per_row() -> pd.DataFrame:
    df = pd.read_parquet(DATA / "pso_per_row.parquet")
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df


@st.cache_data(show_spinner=False)
def validation(pool: str = "A") -> pd.DataFrame:
    df = pd.read_parquet(DATA / "validation_perrow.parquet")
    df = df[df["pool"] == pool].copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df.reset_index(drop=True)


@st.cache_data(show_spinner=False)
def top_by_wind_bin(min_rows: int = 10, top_n: int = 10) -> pd.DataFrame:
    """Deploy-Valid rows that comply with operating history, ranked by predicted
    uplift, top N per 0.5 m/s wind bin. Bins with fewer than `min_rows`
    complying rows are dropped."""
    run = per_row()
    val = validation("A")
    cols = ["timestamp", "ws_corrected", "actual_kw", "pred_current_kw", "pred_optimized_kw",
            "op_ROT_PitchAngleAvg", "set_ROT_PitchAngleAvg",
            "op_ROT_RotSpeed", "set_ROT_RotSpeed", "op_yaw_error", "set_yaw_error"]
    m = val.merge(run[cols], on="timestamp", how="inner", suffixes=("", "_run"))
    m = m[m["compliant"]].copy()

    m["bin"] = (np.floor(m["ws_corrected_run"] / 0.5) * 0.5).round(2)
    keep = m["bin"].value_counts()
    m = m[m["bin"].isin(keep[keep >= min_rows].index)]
    m = (m.sort_values(["bin", "uplift_kw"], ascending=[True, False])
         .groupby("bin", group_keys=False).head(top_n).reset_index(drop=True))
    return m


def csv_bytes(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")

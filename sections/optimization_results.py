"""Optimization results — summary table, then one table per wind bin."""
import pandas as pd
import streamlit as st

from core import data, theme

TABLE = [
    ("timestamp", "Timestamp", None),
    ("wind", "Wind (m/s)", "%.2f"),
    ("actual", "Actual (kW)", "%.1f"),
    ("model_current", "Model at current (kW)", "%.1f"),
    ("optimised", "Optimised (kW)", "%.1f"),
    ("uplift_kw", "Uplift (kW)", "%+.1f"),
    ("uplift_pct", "Uplift (%)", "%+.2f"),
    ("pitch", "Pitch (°) current → rec", None),
    ("rotor", "Rotor (rpm) current → rec", None),
    ("yaw", "Yaw (°) current → rec", None),
    ("sightings", "History sightings", "%.0f"),
]


def _shape(d: pd.DataFrame) -> pd.DataFrame:
    def move(cur, rec, fmt="{:.2f}", signed=False):
        s = "{:+.2f}" if signed else fmt
        return [f"{s.format(a)} → {s.format(b)}  ({b - a:+.2f})" for a, b in zip(cur, rec)]

    return pd.DataFrame({
        "timestamp": pd.to_datetime(d["timestamp"]).dt.strftime("%Y-%m-%d %H:%M"),
        "wind": d["ws_corrected_run"].values,
        "actual": d["actual_kw"].values,
        "model_current": d["pred_current_kw"].values,
        "optimised": d["pred_optimized_kw"].values,
        "uplift_kw": d["uplift_kw"].values,
        "uplift_pct": d["uplift_pct"].values,
        "pitch": move(d["op_ROT_PitchAngleAvg"], d["set_ROT_PitchAngleAvg"]),
        "rotor": move(d["op_ROT_RotSpeed"], d["set_ROT_RotSpeed"]),
        "yaw": move(d["op_yaw_error"], d["set_yaw_error"], signed=True),
        "sightings": d["min_sightings"].values,
    })


def _config():
    cfg = {}
    for key, label, fmt in TABLE:
        cfg[key] = (st.column_config.NumberColumn(label, format=fmt) if fmt
                    else st.column_config.TextColumn(label))
    return cfg


def render():
    theme.h1("Optimization results")

    val = data.validation("A")
    pop = val[val["compliant"]]

    summary = pd.DataFrame({
        "Measure": ["Rows considered", "Median uplift (kW)", "Median uplift (%)",
                    "Mean uplift (kW)", "Mean uplift (%)"],
        "Value": [f"{len(pop):,}",
                  f"{pop['uplift_kw'].median():.1f}",
                  f"{pop['uplift_pct'].median():.2f}",
                  f"{pop['uplift_kw'].mean():.1f}",
                  f"{pop['uplift_pct'].mean():.2f}"],
    })
    st.dataframe(summary, hide_index=True, **theme.FULL)

    top = data.top_by_wind_bin()
    for b in sorted(top["bin"].unique()):
        theme.h2(f"Wind bin {b:.1f}–{b + 0.5:.1f} m/s")
        shown = _shape(top[top["bin"] == b])
        st.dataframe(shown, hide_index=True, column_config=_config(),
                     height=36 * len(shown) + 42, **theme.FULL)

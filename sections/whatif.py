"""What-if — three controllers, one table, three graphs.

The levers cannot leave the row's own local bounds, and no reachable setting can
out-produce the recommendation. Both properties are exact rather than approximate,
and they hold for the same reason: the sliders and the search share one lattice.

Each axis is discretised into `GRID` values spanning exactly its local window, so
the reachable settings are a finite set of GRID^3 combinations. The recommendation
is the arg-max of the scoring model over that whole set. A slider combination that
beat it would have to lie outside the set it was taken from, which is impossible.

Sweeping the graphs on the same lattice keeps the plotted curve inside the same
guarantee, so no drawn point ever sits above the recommendation line.
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import data, theme
from core.bounds import row_bounds
from core.config import AXIS_LABEL, AXIS_UNIT, C, CONTROLLABLES, FEATURES
from core.model import build_feature_frame, load_twin

GRID = 25
PLACES = 3
Q = 10 ** PLACES


def _axis_grid(b):
    """Reachable settings for one axis.

    Values are quantised to `PLACES` decimals and the window ends are rounded
    *inward*, so every reachable value is both exactly representable in the UI and
    strictly inside the local window. Displayed value, stored value and searched
    value are then the same number — which is what makes the no-better-than-the-
    recommendation guarantee exact rather than approximate.
    """
    if b["collapsed"] or b["hi"] - b["lo"] < 1e-9:
        v = float(np.clip(b["op"], b["env_lo"], b["env_hi"]))
        if abs(v - b["env_hi"]) < 1e-9:
            v = np.floor(v * Q) / Q
        elif abs(v - b["env_lo"]) < 1e-9:
            v = np.ceil(v * Q) / Q
        else:
            v = round(v, PLACES)
        return np.array([float(v)])

    lo = np.ceil(b["lo"] * Q) / Q
    hi = np.floor(b["hi"] * Q) / Q
    if hi <= lo:
        return np.array([float(np.round(np.clip(b["op"], lo, hi) if hi > lo else lo, PLACES))])
    return np.unique(np.round(np.linspace(lo, hi, GRID), PLACES))


@st.cache_data(show_spinner=False)
def _recommendation(ts, model_key: str):
    """Arg-max of the scoring model over every reachable combination."""
    df = data.per_row()
    row = df[df["timestamp"] == ts].iloc[0]
    bnd = row_bounds(row)
    twin = load_twin()

    grids = [_axis_grid(bnd[ax]) for ax in CONTROLLABLES]
    combos = np.stack(np.meshgrid(*grids, indexing="ij"), axis=-1).reshape(-1, len(CONTROLLABLES))
    base = build_feature_frame(
        row, {ax: bnd[ax]["op"] for ax in CONTROLLABLES}).to_numpy("float64")
    X = np.repeat(base, len(combos), axis=0)
    for j, ax in enumerate(CONTROLLABLES):
        X[:, FEATURES.index(ax)] = combos[:, j]

    preds = twin.predict(pd.DataFrame(X, columns=FEATURES))
    best = int(np.argmax(preds))
    return ({ax: float(combos[best, j]) for j, ax in enumerate(CONTROLLABLES)},
            float(preds[best]), float(preds.max()))


def _key(ax, ts):
    return f"wf::{ax}::{pd.Timestamp(ts):%Y%m%d%H%M}"


def render():
    theme.h1("What-if")

    df = data.per_row()
    twin = load_twin()

    stamps = df["timestamp"].dt.strftime("%Y-%m-%d %H:%M").tolist()
    chosen_ts = st.sidebar.selectbox("Moment", stamps, key="wf_ts")
    row = df[df["timestamp"].dt.strftime("%Y-%m-%d %H:%M") == chosen_ts].iloc[0]
    ts = pd.Timestamp(row["timestamp"])

    bnd = row_bounds(row)
    grids = {ax: _axis_grid(bnd[ax]) for ax in CONTROLLABLES}
    rec, p_rec, _ = _recommendation(ts, twin.kind)

    # ------------------------------------------------------------- controllers
    left, right = st.columns([1, 2.05], gap="large")
    with left:
        if st.button("Recommendation", key=f"wf_rec::{ts:%Y%m%d%H%M}", **theme.FULL):
            for ax in CONTROLLABLES:
                st.session_state[_key(ax, ts)] = float(rec[ax])
            st.rerun()
        if st.button("Current", key=f"wf_cur::{ts:%Y%m%d%H%M}", **theme.FULL):
            for ax in CONTROLLABLES:
                g = grids[ax]
                st.session_state[_key(ax, ts)] = float(
                    g[int(np.argmin(np.abs(g - bnd[ax]["op"])))])
            st.rerun()

        chosen = {}
        for ax in CONTROLLABLES:
            g, k = grids[ax], _key(ax, ts)
            opts = [float(v) for v in g]
            if k not in st.session_state or st.session_state[k] not in opts:
                st.session_state[k] = opts[int(np.argmin(np.abs(g - bnd[ax]["op"])))]
            if len(opts) == 1:
                chosen[ax] = opts[0]
                st.select_slider(f"{AXIS_LABEL[ax]} ({AXIS_UNIT[ax]})", options=opts,
                                 key=k, disabled=True)
            else:
                chosen[ax] = float(st.select_slider(
                    f"{AXIS_LABEL[ax]} ({AXIS_UNIT[ax]})", options=opts, key=k))

    p_now = float(twin.predict(build_feature_frame(row, chosen))[0])
    p_cur = float(twin.predict(
        build_feature_frame(row, {ax: bnd[ax]["op"] for ax in CONTROLLABLES}))[0])

    n_reachable = int(np.prod([len(grids[ax]) for ax in CONTROLLABLES]))

    # ------------------------------------------------------------------- power
    with right:
        theme.h3("Predicted power")
        m_cur, m_opt, m_wif = st.columns(3)
        m_cur.metric("Current", f"{p_cur:,.1f} kW")
        m_opt.metric("Optimized", f"{p_rec:,.1f} kW", f"{p_rec - p_cur:+,.1f} kW")
        m_wif.metric("What-if", f"{p_now:,.1f} kW", f"{p_now - p_cur:+,.1f} kW")
        cap = (f"Deltas are vs current, same row. Optimized is the best of {n_reachable:,} "
               f"reachable settings, so the what-if value cannot exceed it. All three "
               f"scored by {twin.label}.")
        if p_rec < p_cur - 1e-6:
            cap += (" — On this row the best reachable setting scores *below* the measured one: "
                    "the current setpoint lies outside the local window, so no improvement is "
                    "available here.")
        st.caption(cap)

        st.dataframe(pd.DataFrame({
            "Axis": [AXIS_LABEL[ax] for ax in CONTROLLABLES],
            "Current": [bnd[ax]["op"] for ax in CONTROLLABLES],
            "Chosen": [chosen[ax] for ax in CONTROLLABLES],
            "Window": [f"{bnd[ax]['lo']:.3f} … {bnd[ax]['hi']:.3f}" for ax in CONTROLLABLES],
        }), hide_index=True, **theme.FULL, column_config={
            "Current": st.column_config.NumberColumn(format="%.3f"),
            "Chosen": st.column_config.NumberColumn(format="%.3f"),
        })

    # ------------------------------------------------------------------- graphs
    cols = st.columns(3)
    for col, ax in zip(cols, CONTROLLABLES):
        g = grids[ax]
        with col:
            if len(g) == 1:
                continue
            sweep = pd.concat([build_feature_frame(row, {**chosen, ax: float(v)}) for v in g],
                              ignore_index=True)
            preds = twin.predict(sweep)

            fig = go.Figure()
            fig.add_trace(go.Scatter(x=g, y=preds, mode="lines", name="model",
                                     line=dict(color=C["rescored"], width=2, shape="hv")))
            fig.add_hline(y=p_rec, line=dict(color=C["claimed"], width=1.2, dash="dash"))
            fig.add_vline(x=rec[ax], line=dict(color=C["claimed"], width=1.2, dash="dash"),
                          annotation_text="rec", annotation_font_size=9)
            fig.add_vline(x=bnd[ax]["op"], line=dict(color=C["measured"], width=1.2),
                          annotation_text="current", annotation_font_size=9)
            fig.add_trace(go.Scatter(x=[chosen[ax]], y=[p_now], mode="markers", name="chosen",
                                     marker=dict(size=11, color=C["violet"], symbol="diamond",
                                                 line=dict(width=1, color=C["ink"]))))
            fig.update_layout(title=f"{AXIS_LABEL[ax]} ({AXIS_UNIT[ax]})", height=340,
                              xaxis_title=f"{AXIS_LABEL[ax].lower()} ({AXIS_UNIT[ax]})",
                              yaxis_title="predicted power (kW)",
                              legend=dict(font=dict(size=9)))
            st.plotly_chart(fig, **theme.FULL)

"""Optimization results — summary, then two linked charts over the same rows.

Power vs wind and power vs time show the identical row set, so a point exists in
both. Selecting in either chart highlights the same rows in the other and opens a
one-row detail panel with that row's settings, current → recommended.

Three power series are drawn. `uplift_kw` is defined model-at-current →
model-at-optimized, so that pair is what the gap between the two bright series
means. Measured power is plotted underneath in recessive grey as a reality
check — the actual-vs-model gap is calibration bias, not uplift, and reading it
as achievable gain is the mistake this layout is arranged to prevent.
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import data, theme
from core.config import C

# Series identity is fixed, never cycled. Validated against surface #0D1A20:
# all pairs CVD ΔE >= 20.1, normal-vision ΔE >= 22.3, contrast >= 3:1.
SERIES = {
    "actual": ("Measured", C["dim"]),
    "current": ("Model at current", C["rescored"]),
    "optimized": ("Model at optimized", C["claimed"]),
}

# one-row detail panel: (column, label, format)
DETAIL = [
    ("timestamp", "Timestamp", None),
    ("wind", "Wind (m/s)", "%.2f"),
    ("actual", "Measured (kW)", "%.1f"),
    ("current", "Model at current (kW)", "%.1f"),
    ("optimized", "Model at optimized (kW)", "%.1f"),
    ("uplift_kw", "Uplift (kW)", "%+.1f"),
    ("uplift_pct", "Uplift (%)", "%+.2f"),
    ("pitch", "Pitch (°) current → rec", None),
    ("rotor", "Rotor (rpm) current → rec", None),
    ("yaw", "Yaw (°) current → rec", None),
    ("sightings", "History sightings", "%.0f"),
]


def _frame(top: pd.DataFrame) -> pd.DataFrame:
    """Flatten to the columns both charts and the detail panel read."""
    def move(cur, rec, signed=False):
        f = "{:+.2f}" if signed else "{:.2f}"
        return [f"{f.format(a)} → {f.format(b)}  ({b - a:+.2f})" for a, b in zip(cur, rec)]

    ts = pd.to_datetime(top["timestamp"])
    out = pd.DataFrame({
        "ts": ts.values,
        "timestamp": ts.dt.strftime("%Y-%m-%d %H:%M").values,
        "wind": top["ws_corrected_run"].values,
        "actual": top["actual_kw"].values,
        "current": top["pred_current_kw"].values,
        "optimized": top["pred_optimized_kw"].values,
        "uplift_kw": top["uplift_kw"].values,
        "uplift_pct": top["uplift_pct"].values,
        "pitch": move(top["op_ROT_PitchAngleAvg"], top["set_ROT_PitchAngleAvg"]),
        "rotor": move(top["op_ROT_RotSpeed"], top["set_ROT_RotSpeed"]),
        "yaw": move(top["op_yaw_error"], top["set_yaw_error"], signed=True),
        "sightings": top["min_sightings"].values,
    })
    return out.sort_values("ts").reset_index(drop=True)


def _hover(d: pd.DataFrame) -> np.ndarray:
    """Shared hover payload — both charts show wind *and* time, so hovering
    either one tells you everything the other would have."""
    return np.stack([d["timestamp"], d["wind"], d["actual"], d["current"],
                     d["optimized"], d["uplift_kw"], d["uplift_pct"]], axis=-1)


HOVER = ("<b>%{customdata[0]}</b><br>"
         "wind %{customdata[1]:.2f} m/s<br>"
         "<br>measured %{customdata[2]:.1f} kW<br>"
         "at current %{customdata[3]:.1f} kW<br>"
         "at optimized %{customdata[4]:.1f} kW<br>"
         "uplift %{customdata[5]:+.1f} kW (%{customdata[6]:+.2f}%)"
         "<extra></extra>")


def _figure(d: pd.DataFrame, xcol: str, sel: list[int], title: str, xtitle: str, drag):
    """One chart. `sel` rows get a bright ring; unselected dim when a selection
    is active, so the linked highlight is visible without changing series color.

    Returns (figure, data_curves). Only the three data traces carry a
    row-aligned `point_index`; the connector line and the highlight ring do not,
    so the caller must ignore selections from any other curve or it would map a
    click onto the wrong row.
    """
    cd = _hover(d)
    fig = go.Figure()
    data_curves = []

    if xcol == "ts":
        fig.add_trace(go.Scatter(
            x=d[xcol], y=d["optimized"], mode="lines", showlegend=False, hoverinfo="skip",
            line=dict(color=C["line"], width=1), connectgaps=False))

    for key in ("actual", "current", "optimized"):
        data_curves.append(len(fig.data))
        label, color = SERIES[key]
        base = 0.35 if sel else 1.0
        opacity = np.where(d.index.isin(sel), 1.0, base) if sel else None
        fig.add_trace(go.Scatter(
            x=d[xcol], y=d[key], mode="markers", name=label, customdata=cd,
            hovertemplate=HOVER, legendgroup=key,
            marker=dict(size=9, color=color, opacity=opacity,
                        line=dict(width=1.4, color=C["bg"])),
        ))

    if sel:
        s = d.loc[sel]
        for key in ("actual", "current", "optimized"):
            fig.add_trace(go.Scatter(
                x=s[xcol], y=s[key], mode="markers", showlegend=False,
                hoverinfo="skip", marker=dict(size=17, color="rgba(0,0,0,0)", symbol="circle",
                                              line=dict(width=1.8, color=C["ink"]))))

    fig.update_layout(title=title, height=380, xaxis_title=xtitle,
                      yaxis_title="power (kW)", hovermode="closest",
                      clickmode="event+select", dragmode=drag,
                      legend=dict(font=dict(size=10)))
    return fig, data_curves


def render():
    theme.h1("Optimization results")

    val = data.validation("A")
    pop = val[val["compliant"]]

    st.dataframe(pd.DataFrame({
        "Measure": ["Rows considered", "Median uplift (kW)", "Median uplift (%)",
                    "Mean uplift (kW)", "Mean uplift (%)"],
        "Value": [f"{len(pop):,}",
                  f"{pop['uplift_kw'].median():.1f}",
                  f"{pop['uplift_pct'].median():.2f}",
                  f"{pop['uplift_kw'].mean():.1f}",
                  f"{pop['uplift_pct'].mean():.2f}"],
    }), hide_index=True, **theme.FULL)

    d = _frame(data.top_by_wind_bin())

    theme.h2("Power vs wind · power vs time")

    # -------------------------------------------------------------- pick controls
    # `nonce` is appended to both chart keys. Bumping it gives Streamlit fresh
    # widget keys, which is the only reliable way to drop Plotly's own retained
    # selection box — clearing our list alone would be re-populated from the old
    # widget state on the next rerun.
    nonce = st.session_state.setdefault("or_nonce", 0)

    bar, _sp = st.columns([2.4, 1])
    with bar:
        cmode, cclear = st.columns([2, 1])
        # `or_mode` is deliberately NOT nonce-keyed: resetting must not throw away
        # the chosen pick mode, and a nonce-keyed radio would be read before the
        # fresh key exists.
        mode = cmode.radio("Pick mode", ["Point", "Box"], horizontal=True, key="or_mode",
                           help="Point clicks one row at a time. Box drags a region.")
        cclear.write("")
        if cclear.button("Reset selection", key="or_clear", **theme.FULL):
            st.session_state["or_sel"] = []
            st.session_state["or_nonce"] = nonce + 1
            st.rerun()

    # Changing mode drops the old selection and remints the chart keys, so a box
    # region cannot linger once you switch to single-point picking.
    if st.session_state.get("or_last_mode") not in (None, mode):
        st.session_state["or_sel"] = []
        st.session_state["or_nonce"] = nonce = nonce + 1
    st.session_state["or_last_mode"] = mode

    kw = f"or_wind::{nonce}"
    kt = f"or_time::{nonce}"

    # ------------------------------------------------------------------ selection
    # Either chart may drive. Read both and union, so a click in one lights up the
    # other on the same rerun.
    #
    # Curve layout differs between the charts (vs-time carries a leading connector
    # line) and gains ring traces once a selection exists, so a bare point_index is
    # ambiguous. Accept a point only from the three row-aligned data curves.
    n_data = len(SERIES)

    def picked(state, has_line: bool):
        pts = getattr(state, "selection", {}).get("points", []) if state else []
        first = 1 if has_line else 0
        keep = range(first, first + n_data)
        return [p["point_index"] for p in pts
                if p.get("point_index") is not None and p.get("curve_number") in keep]

    prev = st.session_state.get("or_sel", [])
    ev_w = st.session_state.get(kw)
    ev_t = st.session_state.get(kt)
    now = sorted(set(picked(ev_w, False)) | set(picked(ev_t, True)))
    sel = now if now else ([] if (ev_w or ev_t) else prev)
    sel = [i for i in sel if 0 <= i < len(d)]
    # Point mode is one row at a time; the three series stack at one x, so a single
    # click can report the same row from more than one curve.
    if mode == "Point" and len(sel) > 1:
        sel = sel[:1] if not prev else [i for i in sel if i not in prev][:1] or sel[:1]
    st.session_state["or_sel"] = sel

    st.caption(f"Top {len(d):,} deploy-Valid rows that comply with operating history, "
               "ranked by predicted uplift within each 0.5 m/s wind bin. Both charts show "
               "the same rows — hover either for the full picture, "
               f"{'click a point' if mode == 'Point' else 'drag a box'} to link the "
               "highlight and open the row detail below.")

    drag = "select" if mode == "Box" else False
    smode = ("points", "box") if mode == "Box" else ("points",)
    fig_w, _ = _figure(d, "wind", sel, "Power vs wind", "wind speed (m/s)", drag)
    fig_t, _ = _figure(d, "ts", sel, "Power vs time", "timestamp", drag)

    left, right = st.columns(2, gap="medium")
    with left:
        st.plotly_chart(fig_w, key=kw, on_select="rerun",
                        selection_mode=smode, **theme.FULL)
    with right:
        st.plotly_chart(fig_t, key=kt, on_select="rerun",
                        selection_mode=smode, **theme.FULL)

    # --------------------------------------------------------------- row detail
    if sel:
        theme.h2(f"Selected row{'s' if len(sel) > 1 else ''}")
        shown = d.loc[sel, [k for k, _, _ in DETAIL]]
        st.dataframe(shown, hide_index=True, height=36 * len(shown) + 42, **theme.FULL,
                     column_config={
                         k: (st.column_config.NumberColumn(lab, format=f)
                             if f else st.column_config.TextColumn(lab))
                         for k, lab, f in DETAIL})
    else:
        st.caption(f"{'Click a point' if mode == 'Point' else 'Drag a box'} in either chart "
                   "to see that row's settings, current → recommended.")

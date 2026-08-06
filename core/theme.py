"""Visual language. Headings, tables, figures — nothing else."""
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

from core.config import C

FONTS = ("https://fonts.googleapis.com/css2?"
         "family=IBM+Plex+Mono:wght@400;500;600&"
         "family=IBM+Plex+Sans:wght@400;500;600&"
         "family=IBM+Plex+Sans+Condensed:wght@500;600;700&display=swap")

SANS = "'IBM Plex Sans', 'Segoe UI', system-ui, sans-serif"
COND = "'IBM Plex Sans Condensed', 'IBM Plex Sans', system-ui, sans-serif"
MONO = "'IBM Plex Mono', ui-monospace, 'SF Mono', Menlo, monospace"


def _streamlit_minor():
    try:
        p = st.__version__.split(".")
        return int(p[0]), int("".join(c for c in p[1] if c.isdigit()) or 0)
    except Exception:
        return (1, 36)


FULL = {"width": "stretch"} if _streamlit_minor() >= (1, 43) else {"use_container_width": True}

CSS = f"""
<style>
@import url('{FONTS}');
html, body, [class*="css"], .stApp {{ font-family: {SANS}; }}
.stApp {{ background: {C['bg']}; color: {C['ink']}; }}
.block-container {{ padding-top: 1.5rem; padding-bottom: 3.5rem; max-width: 1500px; }}

.mast {{ display: flex; align-items: baseline; gap: .9rem; flex-wrap: wrap;
    border-bottom: 1px solid {C['line']}; padding-bottom: .65rem; margin-bottom: 1.5rem; }}
.mast .tag {{ font-family: {MONO}; font-size: 1.4rem; font-weight: 600;
    letter-spacing: .06em; color: {C['ink']}; }}
.mast .sub {{ font-family: {COND}; font-size: .82rem; letter-spacing: .11em;
    text-transform: uppercase; color: {C['muted']}; }}
.mast .framing {{ flex-basis: 100%; font-family: {SANS}; font-size: .78rem;
    line-height: 1.45; color: {C['claimed']}; margin-top: .5rem; }}

h1.dh {{ font-family: {COND}; font-size: 1.75rem; font-weight: 600; letter-spacing: -.005em;
    color: {C['ink']}; margin: 0 0 1.2rem 0; padding: 0; }}
h2.dh {{ font-family: {COND}; font-size: 1.12rem; font-weight: 600; letter-spacing: .01em;
    color: {C['ink']}; margin: 1.9rem 0 .6rem 0; padding: 0 0 .35rem 0;
    border-bottom: 1px solid {C['line']}; }}
h3.dh {{ font-family: {COND}; font-size: .95rem; font-weight: 600; letter-spacing: .04em;
    color: {C['ink']}; margin: 1.2rem 0 .45rem 0; padding: 0; }}

section[data-testid="stSidebar"] {{ background: {C['panel']}; border-right: 1px solid {C['line']}; }}
section[data-testid="stSidebar"] .block-container {{ padding-top: 1.2rem; }}
.stDataFrame, .stDataFrame * {{ font-family: {MONO} !important; font-size: .78rem !important; }}
.stSlider label, .stSelectbox label {{ font-family: {COND}; font-size: .74rem; font-weight: 600;
    letter-spacing: .12em; text-transform: uppercase; color: {C['muted']}; }}
div[data-testid="stSliderTickBarMin"], div[data-testid="stSliderTickBarMax"] {{
    font-family: {MONO}; font-size: .68rem; color: {C['dim']}; }}
#MainMenu, footer, header {{ visibility: hidden; }}
</style>
"""


def install():
    st.markdown(CSS, unsafe_allow_html=True)
    tpl = go.layout.Template()
    tpl.layout = go.Layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="IBM Plex Mono, ui-monospace, monospace", size=11, color=C["muted"]),
        title=dict(font=dict(family="IBM Plex Sans Condensed, sans-serif", size=13,
                             color=C["ink"]), x=0, xanchor="left", pad=dict(b=8)),
        margin=dict(l=58, r=18, t=42, b=46),
        xaxis=dict(gridcolor=C["line_soft"], zerolinecolor=C["line"], linecolor=C["line"],
                   showline=True, ticks="outside", ticklen=3, tickcolor=C["line"],
                   title=dict(font=dict(size=11, color=C["muted"]))),
        yaxis=dict(gridcolor=C["line_soft"], zerolinecolor=C["line"], linecolor=C["line"],
                   showline=True, ticks="outside", ticklen=3, tickcolor=C["line"],
                   title=dict(font=dict(size=11, color=C["muted"]))),
        legend=dict(bgcolor="rgba(0,0,0,0)", borderwidth=0, font=dict(size=10),
                    orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1),
        colorway=[C["rescored"], C["claimed"], C["history"], C["violet"], C["contra"]],
        hoverlabel=dict(bgcolor=C["panel_hi"], bordercolor=C["line"],
                        font=dict(family="IBM Plex Mono, monospace", size=11, color=C["ink"])),
    )
    pio.templates["wh065"] = tpl
    pio.templates.default = "wh065"


FRAMING = ("What-if sensitivity study — not deployable setpoints. On WH065 pitch and yaw are "
           "fully automatic and rotor speed is not a manual setpoint. Uplift is "
           "prediction-vs-prediction (model at measured setpoints vs at candidate setpoints), "
           "not actual-vs-predicted.")


def masthead():
    from core.config import ASSET, ASSET_LONG
    st.markdown(f'<div class="mast"><span class="tag">{ASSET}</span>'
                f'<span class="sub">{ASSET_LONG}</span>'
                f'<span class="framing">{FRAMING}</span></div>', unsafe_allow_html=True)


def h1(text):
    st.markdown(f'<h1 class="dh">{text}</h1>', unsafe_allow_html=True)


def h2(text):
    st.markdown(f'<h2 class="dh">{text}</h2>', unsafe_allow_html=True)


def h3(text):
    st.markdown(f'<h3 class="dh">{text}</h3>', unsafe_allow_html=True)

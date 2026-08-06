"""WH065 — optimization results and what-if.

    streamlit run app.py
"""
from pathlib import Path

import streamlit as st

# Transparent 1x1 PNG, so the browser tab carries no Streamlit mark. Falls back to
# the default icon if the asset is missing rather than failing the page.
_ICON = Path(__file__).resolve().parent / "assets" / "blank.png"

st.set_page_config(page_title="WH065 · optimization results",
                   page_icon=str(_ICON) if _ICON.exists() else None,
                   layout="wide", initial_sidebar_state="expanded")

from core import theme                                     # noqa: E402
from core.config import C                                  # noqa: E402
from sections import optimization_results, whatif          # noqa: E402

SECTIONS = {"Optimization results": optimization_results.render, "What-if": whatif.render}


def main():
    theme.install()
    theme.masthead()
    with st.sidebar:
        pick = st.radio("Section", list(SECTIONS), key="nav", label_visibility="collapsed")
        st.markdown("---")
    SECTIONS[pick]()


if __name__ == "__main__":
    main()

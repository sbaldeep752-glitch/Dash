"""WH065 — optimization results and what-if.

    streamlit run app.py
"""
import streamlit as st

st.set_page_config(page_title="WH065 · optimization results", page_icon="◍",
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

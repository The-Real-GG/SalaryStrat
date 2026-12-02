"""Guards for the design problems found in real use: forced light colours, the sidebar button, the locked chart."""
import json
import tomllib
from pathlib import Path

import pandas as pd

from frontend import charts, theme

ROOT = Path(__file__).resolve().parents[2]


def test_dark_mode_cannot_change_the_look():
    """Streamlit follows the OS / a remembered browser choice. The light AND dark slots must be the same palette."""
    cfg = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text())["theme"]
    assert cfg["light"] == cfg["dark"], "light and dark must define the same colours"
    assert cfg["light"]["sidebar"] == cfg["dark"]["sidebar"]
    assert cfg["light"]["backgroundColor"] == "#e2fffc" and cfg["light"]["textColor"] == "#111111"
    assert cfg["base"] == "light"


def test_stylesheet_never_hides_the_toolbar_that_holds_the_sidebar_open_button():
    css = theme._css()
    hidden = css.split("display: none !important")[0] + css  # crude but sufficient: look at each hiding rule below
    for line in css.splitlines():
        if "display: none !important" in line:
            assert "stToolbar" not in line.split("{")[0], "hiding the toolbar removes the 'open sidebar' button"
    assert "stExpandSidebarButton" in css and "stAppDeployButton" in css and "color-scheme: light" in css
    assert hidden


def test_landing_pages_hide_the_open_sidebar_button_too():
    import streamlit as st
    captured = []
    original = st.markdown
    st.markdown = lambda body, **kw: captured.append(body)
    try:
        theme.hide_sidebar()
    finally:
        st.markdown = original
    assert "stExpandSidebarButton" in captured[0] and "stSidebar" in captured[0]


def test_text_colours_are_forced_dark_everywhere_it_matters():
    css = theme._css()
    for needle in (".ss-grade", ".ss-hero", ".stApp h1", '[data-testid="stExpander"] summary', '[data-testid="stSpinner"]',
                   '[data-testid="stAlert"]'):
        assert needle in css, needle
    assert "color: var(--ink) !important" in css


def test_score_chart_axis_is_locked_to_0_100_and_only_time_can_be_zoomed():
    frame = pd.DataFrame({"created_at": ["2026-11-01T10:00:00Z", "2026-11-02T10:00:00Z"], "composite_score": [40.0, 92.0]})
    spec = json.loads(charts.score_history_chart(frame).to_json())
    y_scales = [layer["encoding"]["y"]["scale"] for layer in spec["layer"]]
    assert all(scale["domain"] == [0, 100] and scale["clamp"] is True for scale in y_scales)     # fixed 0-100, never beyond
    assert spec["params"] and all(p["select"]["encodings"] == ["x"] and p["bind"] == "scales" for p in spec["params"])
    assert spec["config"]["background"] == "transparent"

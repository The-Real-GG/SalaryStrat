"""The Learn page, headless. Needs the one-line registration in streamlit_app.py (see STEP13 notes)."""
from pathlib import Path

import pytest

from backend.app.education.glossary import GLOSSARY
from backend.tests.test_ui import DEMO, app_db, open_app, pick  # noqa: F401

PAGE = "frontend/views/learn.py"
pytestmark = pytest.mark.skipif('"learn"' not in (Path(__file__).resolve().parents[2] / "streamlit_app.py").read_text(),
                                reason="register the Learn page in streamlit_app.py first (see STEP13 notes)")


def _open():
    at = open_app(who=DEMO)
    at.switch_page(PAGE).run()
    assert not at.exception, [e.message for e in at.exception]
    return at


def _text(at):
    import html
    return html.unescape(" ".join(m.value for m in at.markdown))


def test_learn_lists_every_term(app_db):
    at = _open()
    body = _text(at)
    assert all(t.name in body for t in GLOSSARY.values())


def test_search_filters(app_db):
    at = _open()
    at.text_input(key="learn_search").set_value("annual percentage").run()
    assert not at.exception
    body = _text(at)
    assert GLOSSARY["apr"].name in body and GLOSSARY["kelly"].name not in body
    at.text_input(key="learn_search").set_value("zzzzqq").run()
    assert not at.exception


def test_topic_filter(app_db):
    at = _open()
    at.selectbox(key="learn_topic").set_value("Debt").run()
    assert not at.exception
    body = _text(at)
    assert GLOSSARY["apr"].name in body and GLOSSARY["kelly"].name not in body


def test_tip_icon_escapes_html():
    from frontend import theme
    out = theme.tip_icon('<b>x</b> "q"')
    assert "<b>" not in out and "ss-tip" in out

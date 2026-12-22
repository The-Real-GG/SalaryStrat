"""The Learn roadmap and lesson player, headless. Needs the one-line registration in streamlit_app.py (see STEP13/14 notes)."""
from pathlib import Path

import pytest

from backend.app.configuration import database
from backend.app.education import curriculum
from backend.app.models.analysis import LessonProgress
from backend.tests.test_ui import DEMO, app_db, open_app  # noqa: F401

PAGE = "frontend/views/learn.py"
pytestmark = pytest.mark.skipif('"learn"' not in (Path(__file__).resolve().parents[2] / "streamlit_app.py").read_text(),
                                reason="register the Learn page in streamlit_app.py first")
FIRST = curriculum.ORDER[0]


def _open():
    at = open_app(who=DEMO)
    at.switch_page(PAGE).run()
    assert not at.exception, [e.message for e in at.exception]
    return at


def _key(at, qi):
    run = at.session_state["lesson_run"]
    return f"lq_{run['id']}_{run['n']}_{qi}"


def _answer(at, q, qi, right=True):
    """Answer one question (right or deliberately wrong), press Check, and return."""
    key = _key(at, qi)
    if q.kind == "choice":
        want = q.answer if right else (q.answer + 1) % len(q.options)
        at.radio(key=key).set_value(q.options[want])
    elif q.kind == "truefalse":
        at.radio(key=key).set_value("True" if (q.answer == right) else "False")
    elif q.kind == "order":
        items = list(q.options) if right else list(reversed(q.options))
        for item in items:
            idx = list(q.options).index(item)
            at.button(key=f"{key}_{idx}").click().run()
    else:
        at.number_input(key=key).set_value(q.answer if right else q.answer * 3 + 50)
    at.run()
    at.button(key=f"{key}_check").click().run()
    assert not at.exception, [e.message for e in at.exception]


def _play(at, lesson, right=True):
    for _ in lesson.cards:
        at.button(key="lr_cont").click().run()
    for qi, q in enumerate(lesson.questions):
        _answer(at, q, qi, right)
        at.button(key=f"{_key(at, qi)}_next").click().run()
    assert not at.exception, [e.message for e in at.exception]


def test_learn_opens_on_the_roadmap_with_every_unit(app_db):
    at = _open()
    import html
    text = html.unescape(" ".join(m.value for m in at.markdown))
    assert "Level 1" in text and "Beginner" in text and "0 of 55 lessons done" in text
    labels = [e.label for e in at.expander]
    for u in curriculum.UNITS:
        assert any(u.title in lab for lab in labels)
    assert len(at.button) >= len(curriculum.LESSONS)
    assert [t.label for t in at.tabs][:2] == ["Roadmap", "Glossary"]


def test_perfect_lesson_saves_progress_and_xp(app_db):
    at = _open()
    les = curriculum.get(FIRST)
    at.button(key=f"open_{FIRST}").click().run()
    assert at.session_state["lesson_run"]["id"] == FIRST
    _play(at, les)
    body = " ".join(m.value for m in at.markdown) + " ".join(s.value for s in at.success)
    assert "Lesson complete" in body and "+20 XP" in body
    with database.session_scope() as db:
        row = db.query(LessonProgress).one()
        assert (row.lesson_id, row.best_score, row.xp) == (FIRST, 100, 20)
    at.button(key="lr_back").click().run()
    assert "lesson_run" not in at.session_state
    text = " ".join(m.value for m in at.markdown)
    assert "20 / 100 XP" in text and "1 of 55" in text


def test_failing_a_lesson_saves_nothing_and_can_be_retaken(app_db):
    at = _open()
    les = curriculum.get(FIRST)
    at.button(key=f"open_{FIRST}").click().run()
    _play(at, les, right=False)
    assert any("need 60%" in w.value for w in at.warning)
    with database.session_scope() as db:
        assert db.query(LessonProgress).count() == 0
    at.button(key="lr_again").click().run()
    _play(at, les, right=True)
    with database.session_scope() as db:
        assert db.query(LessonProgress).one().best_score == 100


def test_continue_button_goes_to_the_next_unfinished_lesson(app_db):
    at = _open()
    at.button(key=f"open_{FIRST}").click().run()
    _play(at, curriculum.get(FIRST))
    at.button(key="lr_next").click().run()
    assert at.session_state["lesson_run"]["id"] == curriculum.ORDER[1]
    at.button(key="lr_exit").click().run()
    at.button(key="road_continue").click().run()
    assert at.session_state["lesson_run"]["id"] == curriculum.ORDER[1]


def test_every_question_type_can_be_played(app_db):
    """One lesson per question kind, so choice, true/false, order and number inputs are all exercised."""
    wanted = {"order": "paycheck", "number": "net_worth", "truefalse": "net_worth", "choice": "net_worth"}
    for kind, lid in wanted.items():
        assert any(q.kind == kind for q in curriculum.get(lid).questions), (kind, lid)
    at = _open()
    for lid in {"paycheck", "net_worth"}:
        at.button(key=f"open_{lid}").click().run()
        _play(at, curriculum.get(lid))
        assert at.session_state["lesson_run"]["saved"].passed
        at.button(key="lr_back").click().run()


def test_a_wrong_answer_shows_the_explanation(app_db):
    at = _open()
    at.button(key=f"open_{FIRST}").click().run()
    les = curriculum.get(FIRST)
    for _ in les.cards:
        at.button(key="lr_cont").click().run()
    _answer(at, les.questions[0], 0, right=False)
    assert any(les.questions[0].why in e.value for e in at.error)


def test_glossary_tab_still_works_beside_the_roadmap(app_db):
    at = _open()
    at.text_input(key="learn_search").set_value("annual percentage").run()
    assert not at.exception
    assert any("APR" in m.value or "Annual percentage" in m.value for m in at.markdown)


def test_units_start_collapsed_with_expand_and_collapse_all(app_db):
    at = _open()
    units = [e for e in at.expander if any(u.title in e.label for u in curriculum.UNITS)]
    assert len(units) == len(curriculum.UNITS)
    assert not any(e.proto.expanded for e in units)
    assert any("title to open" in c.value for c in at.caption)
    at.button(key="road_expand").click().run()
    assert not at.exception
    units = [e for e in at.expander if any(u.title in e.label for u in curriculum.UNITS)]
    assert all(e.proto.expanded for e in units)
    at.button(key="road_collapse").click().run()
    units = [e for e in at.expander if any(u.title in e.label for u in curriculum.UNITS)]
    assert not any(e.proto.expanded for e in units)


def test_starting_a_lesson_keeps_its_unit_open_afterwards(app_db):
    at = _open()
    at.button(key=f"open_{FIRST}").click().run()
    at.button(key="lr_exit").click().run()
    assert curriculum.unit_of(FIRST).id in at.session_state["road_open"]
    first = [e for e in at.expander if curriculum.UNITS[0].title in e.label][0]
    assert first.proto.expanded


def test_every_question_has_a_calculator_button(app_db):
    at = _open()
    at.button(key=f"open_{FIRST}").click().run()
    for _ in range(3):
        at.button(key="lr_cont").click().run()
    assert any(b.key and b.key.endswith("_calc") for b in at.button)

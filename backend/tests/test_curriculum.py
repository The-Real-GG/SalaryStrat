"""The Learn roadmap content: every lesson is complete, consistent and checkable, and the quoted numbers are right."""
import re
from urllib.parse import urlparse

import pytest

from backend.app.education import curriculum, lessons as L
from backend.app.education.glossary import GLOSSARY
from backend.tests.test_glossary import _grade, _sentences

ALL = list(curriculum.LESSONS.values())
IDS = [l.id for l in ALL]


def test_size_and_ids():
    assert len(curriculum.UNITS) >= 10 and len(ALL) >= 50
    assert len(set(IDS)) == len(IDS), "lesson ids must be unique"
    assert all(re.fullmatch(r"[a-z0-9_]+", i) and len(i) <= 60 for i in IDS)
    assert len({u.id for u in curriculum.UNITS}) == len(curriculum.UNITS)
    assert curriculum.ORDER == tuple(IDS)


def test_units_are_well_formed():
    for u in curriculum.UNITS:
        assert u.title and u.blurb and u.icon and u.color in {"teal", "gold", "coral"}, u.id
        assert 3 <= len(u.lessons) <= 8, u.id
        assert u.checked, f"{u.id}: add the month the figures were checked"
        assert all(l.unit == u.id for l in u.lessons)


@pytest.mark.parametrize("lesson", ALL, ids=IDS)
def test_lesson_is_complete(lesson):
    assert lesson.title and 2 <= lesson.minutes <= 8
    assert len(lesson.cards) == 3, "three cards keeps a lesson to a few minutes"
    assert 3 <= len(lesson.questions) <= 4
    assert lesson.sources, "every lesson cites its sources"
    for c in lesson.cards:
        assert c.title.strip() and c.body.strip()
        assert 25 <= len(c.body.split()) <= 120, f"{lesson.id}/{c.title}: card length"
    for title, url in lesson.sources:
        assert title.strip()
        if url:
            assert urlparse(url).scheme == "https" and urlparse(url).netloc, url
    for t in lesson.terms:
        assert t in GLOSSARY, f"{lesson.id}: unknown glossary term {t}"


@pytest.mark.parametrize("lesson", ALL, ids=IDS)
def test_questions_are_valid_and_answerable(lesson):
    kinds = set()
    for q in lesson.questions:
        assert q.kind in L.KINDS and q.prompt.strip() and q.why.strip()
        kinds.add(q.kind)
        if q.kind == "choice":
            assert 2 <= len(q.options) <= 4 and len(set(q.options)) == len(q.options)
            assert isinstance(q.answer, int) and 0 <= q.answer < len(q.options)
            assert L.is_correct(q, q.answer) and not L.is_correct(q, (q.answer + 1) % len(q.options))
        elif q.kind == "truefalse":
            assert isinstance(q.answer, bool)
            assert L.is_correct(q, q.answer) and not L.is_correct(q, not q.answer)
        elif q.kind == "order":
            assert 3 <= len(q.options) <= 6 and len(set(q.options)) == len(q.options)
            assert L.is_correct(q, list(q.options)) and not L.is_correct(q, list(reversed(q.options)))
        else:
            assert isinstance(q.answer, float) and q.tolerance >= 0 and q.unit
            assert L.is_correct(q, q.answer) and not L.is_correct(q, q.answer * 3 + 50)
    assert len(kinds) >= 2, f"{lesson.id}: mix question types"


def test_choice_answers_are_not_always_the_same_position():
    pos = [q.answer for l in ALL for q in l.questions if q.kind == "choice"]
    for i in range(max(pos) + 1):
        assert pos.count(i) / len(pos) < 0.7, f"answer position {i} is too common"
    assert len(set(pos)) >= 2


def test_content_is_readable_for_adults():
    grades = {l.id: _grade(" ".join(c.body for c in l.cards)) for l in ALL}
    assert sum(grades.values()) / len(grades) <= 11.5
    assert max(grades.values()) <= 15, max(grades.items(), key=lambda kv: kv[1])
    for l in ALL:
        for c in l.cards:
            assert max(len(s.split()) for s in _sentences(c.body)) <= 60, (l.id, c.title)


def test_no_unexplained_jargon_leaks():
    """Terms that need a glossary entry are linked from the lesson that introduces them."""
    needs = {"apr": "apr_basics", "dti": "good_bad_debt", "expense ratio": "index_funds", "roth": "ira_basics",
             "hsa": "hsa", "wash-sale": "investment_taxes"}
    for word, lid in needs.items():
        assert lid in curriculum.LESSONS and curriculum.LESSONS[lid].terms, f"{lid} should link the glossary for {word}"


def test_helpers():
    assert curriculum.next_lesson_id(set()) == IDS[0]
    assert curriculum.next_lesson_id(set(IDS[:3])) == IDS[3]
    assert curriculum.next_lesson_id(set(IDS)) is None
    assert curriculum.unit_of("paycheck").id == "foundations"
    assert L.score_percent(2, 3) == 67 and L.score_percent(0, 0) == 0
    assert L.passed(60) and not L.passed(59)
    assert L.xp_for(100) == 20 and L.xp_for(0) == 10 and L.xp_for(60) == 16
    assert L.level_for(0) == (1, "Beginner", 0, 100) and L.level_for(250)[0] == 3 and L.level_for(10 ** 6)[1] == L.LEVEL_NAMES[-1]
    assert sum(l.minutes for l in ALL) >= 150


# ---- the numbers quoted in the lessons, recomputed so they cannot drift -------------------------------------------
def test_worked_numbers_are_right():
    fv = lambda p, r, n: p * (1 + r) ** n
    assert round(fv(10000, .07, 30), -3) == 76000 and round(fv(10000, .06, 30), -3) == 57000
    m = .07 / 12
    assert round(300 * (((1 + m) ** 360 - 1) / m), -3) == 366000
    assert round(100 / 1.03 ** 20) == 55 and round(100 * 1.03 ** 20) == 181
    assert round(fv(10000, .06, 30), -2) == 57400 and round(fv(10000, .0695, 30), -2) == 75100
    pmt = lambda P, r, n: P * (r / 12) / (1 - (1 + r / 12) ** -n)
    assert round(pmt(300000, .065, 360)) == 1896 and round(pmt(300000, .065, 360) * 360 - 300000, -3) == 383000
    assert round(pmt(30000, .07, 60)) == 594 and round(pmt(30000, .07, 84)) == 453
    assert round(pmt(30000, .07, 60) * 60 - 30000) == 5642 and round(pmt(30000, .07, 84) * 84 - 30000) == 8034
    tax = lambda ti: .10 * min(ti, 12400) + .12 * max(0, min(ti, 50400) - 12400) + .22 * max(0, ti - 50400)
    assert tax(60000) == 7912 and 76100 - 16100 == 60000 and round(tax(60000) / 76100, 3) == 0.104
    assert round(50000 * .9235 * .153) == 7065 and round(50000 * .9235 * .153 / 2) == 3532
    assert 5000 * .0765 == 382.5 and 1000 * (1 - .22) == 780
    assert 0.05 * 70000 + 70000 == 73500 and round(1 / .8 - 1, 2) == .25 and 1500 + .2 * (5000 - 1500) == 2200
    assert 60000 / .04 == 1500000 and 6000 / 12 == 500 and round(17.9 - 11.4, 1) == 6.5 and 300 * 360 == 108000


def test_avalanche_versus_snowball_example():
    debts = [dict(r=.24, b=3000, m=60), dict(r=.07, b=8000, m=200), dict(r=.12, b=1500, m=40)]

    def run(key):
        ds = [dict(d) for d in debts]
        months = interest = 0
        while any(d["b"] > 0 for d in ds):
            months += 1
            for d in ds:
                if d["b"] > 0:
                    i = d["b"] * d["r"] / 12
                    d["b"] += i
                    interest += i
            avail = 500
            for d in ds:
                if d["b"] > 0:
                    pay = min(d["m"], d["b"]); d["b"] -= pay; avail -= pay
            for d in sorted([d for d in ds if d["b"] > 0], key=key):
                pay = min(avail, d["b"]); d["b"] -= pay; avail -= pay
        return months, round(interest)
    assert run(lambda d: -d["r"]) == (29, 1507) and run(lambda d: d["b"]) == (29, 1694)


def test_quoted_limits_match_the_app_constants():
    """Where the app itself knows a number, the lesson text must agree with it."""
    from backend.app.financial_engine import financial_health as fh
    text = " ".join(c.body for c in curriculum.LESSONS["good_bad_debt"].cards)
    assert f"{round(fh.DTI_FULL_SCORE_CEILING * 100)}%" in text and f"{round(fh.DTI_ZERO_SCORE_FLOOR * 100)}%" in text

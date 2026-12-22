"""The glossary and the 'why' texts: complete, consistent, readable, and used by the pages."""
import re
from pathlib import Path

import pytest

from backend.app.education import glossary
from backend.app.education.glossary import CATEGORIES, GLOSSARY
from backend.app.education.why import WHY
from backend.app.financial_engine import financial_health as fh
from frontend.formatting import CATEGORY_LABELS

ROOT = Path(__file__).resolve().parents[2]


def _sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]


def _syllables(word):
    word = re.sub(r"[^a-z]", "", word.lower())
    return max(1, len(re.findall(r"[aeiouy]+", word)) - (1 if word.endswith("e") and len(word) > 3 else 0))


def _grade(text):
    words = re.findall(r"[A-Za-z']+", text)
    sents = max(1, len(_sentences(text)))
    syl = sum(_syllables(w) for w in words)
    return 0.39 * len(words) / sents + 11.8 * syl / max(1, len(words)) - 15.59


def test_every_term_is_complete_and_keys_match():
    assert len(GLOSSARY) >= 60
    for key, t in GLOSSARY.items():
        assert t.key == key
        assert t.category in CATEGORIES, key
        for field in ("name", "plain", "explain", "example"):
            assert getattr(t, field).strip(), (key, field)


def test_related_terms_exist():
    for key, t in GLOSSARY.items():
        for r in t.related:
            assert r in GLOSSARY, f"{key} points at missing term {r}"
            assert r != key


def test_names_are_unique_and_every_category_is_used():
    names = [t.name.lower() for t in GLOSSARY.values()]
    assert len(names) == len(set(names))
    assert set(glossary.by_category()) == set(CATEGORIES)


def test_plain_sentences_are_short_and_easy_to_read():
    for key, t in GLOSSARY.items():
        sents = _sentences(t.plain)
        assert len(sents) <= 3, key
        assert all(len(s.split()) <= 40 for s in sents), key
        assert _grade(t.plain + " " + t.explain) <= 11.5, (key, round(_grade(t.plain + " " + t.explain), 1))
    avg = sum(_grade(t.plain) for t in GLOSSARY.values()) / len(GLOSSARY)
    assert avg <= 9.5, avg


def test_get_search_and_filter():
    assert glossary.get("apr").name
    with pytest.raises(KeyError):
        glossary.get("nope")
    assert any(t.key == "apr" for t in glossary.search("annual percentage"))
    assert any(t.key == "backdoor_roth" for t in glossary.search("backdoor"))
    assert glossary.search("zzzzzz") == []
    only = glossary.search("", "Debt")
    assert only and all(t.category == "Debt" for t in only)


def test_why_covers_every_score_and_matches_the_engine():
    assert set(WHY) == set(CATEGORY_LABELS) | {"composite"}
    for key, w in WHY.items():
        assert w.measures and w.how and w.improve, key
        for g in w.glossary:
            assert g in GLOSSARY, (key, g)
    for cat, weight in fh.DEFAULT_CATEGORY_WEIGHTS.items():
        assert f"{round(weight * 100)}%" in WHY["composite"].how, cat


def test_every_key_used_by_the_pages_exists():
    pat = re.compile(r'(?:tips\.(?:tip|plain)|\btip|\bplain)\(\s*"([a-z_0-9]+)"')
    used = set()
    for f in list((ROOT / "frontend").rglob("*.py")):
        used |= set(pat.findall(f.read_text()))
    assert used, "no tips found"
    assert used - set(GLOSSARY) == set(), used - set(GLOSSARY)
    for f in (ROOT / "frontend/views/cascade.py",):
        for k in re.findall(r':\s*"([a-z_]+)"', re.search(r"STEP_TERM = \{(.*?)\}", f.read_text(), re.S).group(1)):
            assert k in GLOSSARY, k


JARGON = {"apr": "APR", "dti": "debt-to-income", "monte_carlo": "Monte Carlo", "kelly": "Kelly",
          "employer_match": "employer match", "hsa": "HSA"}


@pytest.mark.parametrize("page", ["portfolio", "dashboard", "cascade", "forecast", "roth_ira"])
def test_pages_that_use_jargon_also_explain_it(page):
    text = (ROOT / f"frontend/views/{page}.py").read_text()
    if page == "dashboard":
        text += (ROOT / "frontend/kelly_card.py").read_text()
    for key, word in JARGON.items():
        if word in text:
            assert f'"{key}"' in text or f"'{key}'" in text or "WHY" in text, f"{page} mentions {word} without a tip"

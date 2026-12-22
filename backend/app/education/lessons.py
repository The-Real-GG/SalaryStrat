"""Lesson data types and helpers for the Learn roadmap (Step 14). Content lives in education/curriculum/unit*.py.

A lesson is a few short cards followed by a quick quiz. Question answers are stored as plain data so tests can check
every lesson without a browser: choice -> index of the right option, truefalse -> bool, order -> the items in the right
order, number -> the right value plus a tolerance.
"""
from dataclasses import dataclass, field

PASS_PERCENT = 60          # a lesson counts as done at this score or higher
XP_BASE = 10
XP_BONUS_MAX = 10          # extra points scaled by the score
XP_PER_LEVEL = 100
LEVEL_NAMES = ("Beginner", "Saver", "Budgeter", "Debt Slayer", "Planner", "Investor", "Tax Wise", "Strategist", "Wealth Builder",
               "Money Master")
KINDS = ("choice", "truefalse", "order", "number")


@dataclass(frozen=True)
class Card:
    title: str
    body: str                      # short Markdown: a few sentences, may use **bold** and a worked example


@dataclass(frozen=True)
class Question:
    kind: str
    prompt: str
    why: str                       # shown after the answer, whether right or wrong
    options: tuple = ()            # choice: the options; order: the items in the CORRECT order
    answer: object = None          # choice: index; truefalse: bool; number: float; order: None
    tolerance: float = 0.0         # number only
    unit: str = ""                 # number only: "$", "%", "years", "months", "x"


@dataclass(frozen=True)
class Lesson:
    id: str
    title: str
    minutes: int
    cards: tuple
    questions: tuple
    sources: tuple                 # ((title, url), ...) url may be "" for a book
    terms: tuple = ()              # glossary keys to link at the end
    unit: str = ""                 # filled in by Unit


@dataclass(frozen=True)
class Unit:
    id: str
    title: str
    blurb: str
    icon: str
    color: str                     # one of the theme accent names used by the roadmap
    lessons: tuple
    checked: str = ""              # month the numbers and rules were last checked, e.g. "December 2026"


def card(title: str, body: str) -> Card:
    return Card(title, body.strip())


def mc(prompt: str, options: list, answer: int, why: str) -> Question:
    return Question("choice", prompt, why, tuple(options), answer)


def tf(prompt: str, answer: bool, why: str) -> Question:
    return Question("truefalse", prompt, why, (), bool(answer))


def order(prompt: str, items_in_order: list, why: str) -> Question:
    return Question("order", prompt, why, tuple(items_in_order))


def num(prompt: str, answer: float, why: str, tol: float = 0.0, unit: str = "") -> Question:
    return Question("number", prompt, why, (), float(answer), float(tol), unit)


def lesson(id: str, title: str, minutes: int, cards: list, questions: list, sources: list, terms: tuple = ()) -> Lesson:
    return Lesson(id, title, minutes, tuple(cards), tuple(questions), tuple(sources), tuple(terms))


def unit(id: str, title: str, blurb: str, icon: str, color: str, lessons: list, checked: str = "") -> Unit:
    ls = tuple(Lesson(**{**l.__dict__, "unit": id}) for l in lessons)
    return Unit(id, title, blurb, icon, color, ls, checked)


# ------------------------------------------------------------------ scoring
def is_correct(q: Question, given) -> bool:
    """Check one answer. `given` is an index, a bool, a list of items in the chosen order, or a number."""
    if q.kind == "choice":
        return given == q.answer
    if q.kind == "truefalse":
        return given is q.answer or given == q.answer
    if q.kind == "order":
        return list(given or ()) == list(q.options)
    if q.kind == "number":
        try:
            return abs(float(given) - q.answer) <= q.tolerance + 1e-9
        except (TypeError, ValueError):
            return False
    return False


def score_percent(correct: int, total: int) -> int:
    return 0 if total <= 0 else round(100 * correct / total)


def passed(score: int) -> bool:
    return score >= PASS_PERCENT


def xp_for(score: int) -> int:
    """Points for finishing a lesson for the first time: a base amount plus a bonus that grows with the score."""
    return XP_BASE + round(XP_BONUS_MAX * max(0, min(100, score)) / 100)


def level_for(xp: int) -> tuple[int, str, int, int]:
    """(level number starting at 1, name, XP into this level, XP needed for the level)"""
    n = max(0, int(xp)) // XP_PER_LEVEL
    return n + 1, LEVEL_NAMES[min(n, len(LEVEL_NAMES) - 1)], max(0, int(xp)) % XP_PER_LEVEL, XP_PER_LEVEL

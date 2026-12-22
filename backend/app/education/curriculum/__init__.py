"""The Learn roadmap curriculum: units in teaching order. Add a unit by adding a module and listing it here."""
from backend.app.education.curriculum import (unit01_foundations, unit02_budgeting, unit03_safety_net, unit04_debt, unit05_credit,
                                               unit06_taxes, unit07_retirement, unit08_investing, unit09_speculation,
                                               unit10_protection, unit11_career)

UNITS = tuple(m.UNIT for m in (unit01_foundations, unit02_budgeting, unit03_safety_net, unit04_debt, unit05_credit, unit06_taxes,
                               unit07_retirement, unit08_investing, unit09_speculation, unit10_protection, unit11_career))
LESSONS = {l.id: l for u in UNITS for l in u.lessons}
ORDER = tuple(l.id for u in UNITS for l in u.lessons)


def get(lesson_id: str):
    return LESSONS[lesson_id]


def unit_of(lesson_id: str):
    return next(u for u in UNITS if any(l.id == lesson_id for l in u.lessons))


def next_lesson_id(done: set) -> str | None:
    """The first lesson, in teaching order, that is not finished yet."""
    return next((i for i in ORDER if i not in done), None)

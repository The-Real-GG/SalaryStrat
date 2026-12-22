"""Learn roadmap progress (Step 14): finishing lessons, earning XP, working out levels and what to do next."""
from dataclasses import dataclass

from sqlalchemy.orm import Session

from backend.app.education import curriculum, lessons as L
from backend.app.repositories import lesson_repository as repo
from backend.app.repositories.errors import ValidationError


@dataclass
class Progress:
    done: dict                  # lesson_id -> best score
    xp: int
    level: int
    level_name: str
    xp_into_level: int
    xp_for_level: int
    next_lesson: str | None
    units: list                 # [{id, done, total, complete}]

    @property
    def lessons_done(self) -> int:
        return len(self.done)


@dataclass
class Result:
    lesson_id: str
    score: int
    passed: bool
    first_time: bool
    xp_earned: int
    leveled_up: bool
    unit_completed: bool
    progress: Progress


def get_progress(db: Session, user_id: int) -> Progress:
    rows = repo.get_all(db, user_id)
    done = {k: r.best_score for k, r in rows.items() if k in curriculum.LESSONS and L.passed(r.best_score)}
    xp = sum(r.xp for r in rows.values() if r.lesson_id in curriculum.LESSONS)
    level, name, into, need = L.level_for(xp)
    units = []
    for u in curriculum.UNITS:
        n = sum(1 for l in u.lessons if l.id in done)
        units.append({"id": u.id, "done": n, "total": len(u.lessons), "complete": n == len(u.lessons)})
    return Progress(done, xp, level, name, into, need, curriculum.next_lesson_id(set(done)), units)


def finish_lesson(db: Session, user_id: int, lesson_id: str, correct: int, total: int) -> Result:
    """Record a finished attempt. Passing (60%+) marks the lesson done and awards XP the first time only."""
    if lesson_id not in curriculum.LESSONS:
        raise ValidationError(f"Unknown lesson '{lesson_id}'.")
    if total <= 0 or not 0 <= correct <= total:
        raise ValidationError("The answer count does not match the lesson.")
    before = get_progress(db, user_id)
    score = L.score_percent(correct, total)
    ok = L.passed(score)
    already_done = lesson_id in before.done
    if not ok and not already_done:
        # a failed first attempt is not saved as progress, so the lesson stays open and no XP is given
        return Result(lesson_id, score, False, False, 0, False, False, before)
    row, first = repo.record(db, user_id, lesson_id, score=score, xp_if_new=L.xp_for(score))
    after = get_progress(db, user_id)
    unit_id = curriculum.unit_of(lesson_id).id
    unit_before = next(u for u in before.units if u["id"] == unit_id)
    unit_after = next(u for u in after.units if u["id"] == unit_id)
    return Result(lesson_id, score, ok, first and not already_done, row.xp if first else 0,
                  after.level > before.level, unit_after["complete"] and not unit_before["complete"], after)


def reset(db: Session, user_id: int) -> int:
    return repo.reset_all(db, user_id)

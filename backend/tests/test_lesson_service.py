"""Lesson progress: passing, XP once per lesson, levels, units, and who can see what."""
import pytest

from backend.app.configuration import database
from backend.app.education import curriculum, lessons as L
from backend.app.repositories.errors import ValidationError
from backend.app.services import lesson_service as svc
from backend.tests.test_scoring_service import _user
from backend.tests.test_ui import app_db  # noqa: F401  (fixture)

FIRST = curriculum.ORDER[0]


def test_new_person_starts_at_the_first_lesson(app_db):
    with database.session_scope() as db:
        u = _user(db, 1)
        p = svc.get_progress(db, u.id)
        assert (p.xp, p.level, p.level_name, p.lessons_done, p.next_lesson) == (0, 1, "Beginner", 0, FIRST)
        assert len(p.units) == len(curriculum.UNITS) and not any(x["complete"] for x in p.units)


def test_pass_earns_xp_once_and_moves_on(app_db):
    with database.session_scope() as db:
        u = _user(db, 1)
        r = svc.finish_lesson(db, u.id, FIRST, 3, 3)
        assert r.passed and r.first_time and r.score == 100 and r.xp_earned == 20
        assert r.progress.next_lesson == curriculum.ORDER[1] and r.progress.xp == 20
        again = svc.finish_lesson(db, u.id, FIRST, 3, 3)
        assert again.passed and not again.first_time and again.xp_earned == 0 and again.progress.xp == 20


def test_a_failed_first_attempt_saves_nothing(app_db):
    with database.session_scope() as db:
        u = _user(db, 1)
        r = svc.finish_lesson(db, u.id, FIRST, 1, 3)
        assert not r.passed and r.xp_earned == 0 and r.progress.lessons_done == 0 and r.progress.next_lesson == FIRST
        ok = svc.finish_lesson(db, u.id, FIRST, 2, 3)
        assert ok.passed and ok.first_time and ok.score == 67 and ok.xp_earned == L.xp_for(67)


def test_a_later_bad_retake_keeps_the_lesson_done_and_best_score(app_db):
    with database.session_scope() as db:
        u = _user(db, 1)
        svc.finish_lesson(db, u.id, FIRST, 3, 3)
        r = svc.finish_lesson(db, u.id, FIRST, 0, 3)
        assert not r.passed and r.progress.done[FIRST] == 100 and r.progress.xp == 20


def test_levels_and_unit_completion(app_db):
    with database.session_scope() as db:
        u = _user(db, 1)
        first_unit = curriculum.UNITS[0]
        results = [svc.finish_lesson(db, u.id, l.id, len(l.questions), len(l.questions)) for l in first_unit.lessons]
        assert results[-1].unit_completed and not any(r.unit_completed for r in results[:-1])
        assert results[-1].progress.units[0]["complete"]
        assert results[-1].progress.xp == 20 * len(first_unit.lessons)
        assert any(r.leveled_up for r in results)          # 5 lessons x 20 XP crosses 100


def test_bad_input_is_rejected(app_db):
    with database.session_scope() as db:
        u = _user(db, 1)
        for args in (("nope", 1, 1), (FIRST, 4, 3), (FIRST, -1, 3), (FIRST, 0, 0)):
            with pytest.raises(ValidationError):
                svc.finish_lesson(db, u.id, *args)


def test_people_only_see_their_own_progress_and_reset_is_scoped(app_db):
    with database.session_scope() as db:
        a, b = _user(db, 1), _user(db, 2)
        svc.finish_lesson(db, a.id, FIRST, 3, 3)
        assert svc.get_progress(db, b.id).xp == 0 and svc.get_progress(db, a.id).xp == 20
        assert svc.reset(db, b.id) == 0
        assert svc.reset(db, a.id) == 1 and svc.get_progress(db, a.id).xp == 0


def test_removed_lessons_do_not_break_totals(app_db):
    from backend.app.models.analysis import LessonProgress
    from backend.app.models.user import utcnow
    with database.session_scope() as db:
        u = _user(db, 1)
        db.add(LessonProgress(user_id=u.id, lesson_id="gone_lesson", best_score=100, attempts=1, xp=500, completed_at=utcnow()))
        db.flush()
        p = svc.get_progress(db, u.id)
        assert p.xp == 0 and p.lessons_done == 0

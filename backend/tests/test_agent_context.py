"""What the assistant is allowed to see: numbers and types, never names, e-mail or notes."""
import pytest

from backend.app.models import Debt, InvestmentAccount, Portfolio
from backend.app.scripts.seed import seed_demo
from backend.app.services import agent_context as A
from backend.app.services import agent_knowledge
from backend.tests.test_scoring_service import _user


def _name_everything(db, pid):
    """Give every user-typed name a recognisable secret so a leak is obvious."""
    plan = db.get(Portfolio, pid)
    plan.name = "SECRETPLANNAME"
    for i, d in enumerate(db.query(Debt).filter_by(portfolio_id=pid)):
        d.name = f"SECRETDEBT{i}"
    for i, a in enumerate(db.query(InvestmentAccount).filter_by(portfolio_id=pid)):
        a.name = f"SECRETACCT{i}"
    plan.user.name, plan.user.email, plan.user.address = "SECRETPERSON", "secret.person@example.com", "1 SECRETROAD"
    db.commit()


@pytest.mark.parametrize("page", A.PAGES)
def test_context_has_numbers_and_no_names(db, page):
    uid, pid = seed_demo(db)
    _name_everything(db, pid)
    text = A.build_context(db, uid, pid, page)
    assert text and len(text) <= A.MAX_CHARS
    for secret in ("SECRET", "secret.person", "example.com", "ROAD"):
        assert secret not in text


def test_dashboard_context_carries_the_kelly_and_score_figures(db):
    uid, pid = seed_demo(db)
    t = A.build_context(db, uid, pid, "dashboard")
    for expected in ("SalaryStrat score 59.7/100 (At Risk)", "Kelly card:", "11.85%", "Full Kelly 224%", "uses 35% of it = 78%",
                     "suggested stock share 78%", "Current stock share 80.0%", "Benchmark scorecard", "Action plan"):
        assert expected in t, expected


def test_unfinished_profile_says_what_is_missing(db):
    u = _user(db, 5)
    from backend.app.repositories import portfolio_repository as pr
    p = pr.create_portfolio(db, u.id)
    t = A.build_context(db, u.id, p.id, "dashboard")
    assert "cannot be calculated yet" in t and "Missing" in t


def test_context_is_scoped_to_the_signed_in_user(db):
    from backend.app.repositories.errors import NotFoundError
    uid, pid = seed_demo(db)
    other = _user(db, 7)
    for page in ("dashboard", "portfolio", "cascade"):
        with pytest.raises(NotFoundError):
            A.build_context(db, other.id, pid, page)
    assert "No IRAs" in A.build_context(db, other.id, _plan(db, other.id), "ira")


def _plan(db, uid):
    from backend.app.repositories import portfolio_repository as pr
    return pr.create_portfolio(db, uid).id


def test_unknown_page_is_rejected(db):
    uid, pid = seed_demo(db)
    with pytest.raises(KeyError):
        A.build_context(db, uid, pid, "secrets")


def test_every_page_has_a_guide_and_starters():
    assert set(A.PAGES) == set(agent_knowledge.PAGE_GUIDES) == set(agent_knowledge.STARTERS)
    assert "Kelly" in agent_knowledge.PAGE_GUIDES["dashboard"] and "224%" in agent_knowledge.PAGE_GUIDES["dashboard"]


@pytest.mark.parametrize("raw,clean", [
    ("my email is a.b+c@mail.example.com ok", "my email is [email removed] ok"),
    ("call 555 123 4567 now", "call [number removed] now"),
    ("ssn 123-45-6789 please", "ssn [number removed] please"),
    ("card 4111111111111111", "card [number removed]"),
    ("I earn $120,000 and owe 4,500", "I earn $120,000 and owe 4,500"),
    ("what is 12.5% of 2026?", "what is 12.5% of 2026?"),
])
def test_scrub(raw, clean):
    assert A.scrub(raw) == clean

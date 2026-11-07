from backend.app.repositories import portfolio_repository as pr
from backend.app.scripts.seed import seed_demo


def test_seed_builds_full_portfolio_and_is_repeatable(db):
    uid, pid = seed_demo(db)
    p = pr.load_full_portfolio(db, uid, pid)
    assert p.income.gross_monthly_income == 7500
    assert len(p.debts) == 3 and len(p.cash_accounts) == 2 and len(p.investment_accounts) == 2
    assert len(p.investment_accounts[0].holdings) == 3 and p.user.age == 32
    uid2, pid2 = seed_demo(db)          # run again: demo data replaced, not duplicated
    assert len(pr.load_full_portfolio(db, uid2, pid2).debts) == 3

# SalaryStrat

**Every dollar in its perfect place.** SalaryStrat (Smart Salary Routing) turns a salary into a plan: what to pay, save and invest next, in the order that tends to be most tax-efficient, with scores, forecasts and a built-in finance course.

Built with Streamlit, a pure-Python financial engine, Supabase PostgreSQL and Google sign-in. Educational only; **not financial, tax or legal advice**.

## What it does

- **Dashboard & SalaryStrat score:** net worth, surplus, debt, and a 0-100 score with sub-scores and a plain-English "Why these scores?" explanation, alongside verified third-party methods.
- **My Portfolio:** plans with income (single or dual), fixed expenses, lifestyle budget, accounts, debts and goals.
- **Next Dollar:** the tax-advantaged cascade (employer match, HSA, IRA, 401(k), taxable) with a link hub for each account.
- **Forecast:** Monte Carlo net-worth ranges with editable assumptions.
- **Investing tools:** Kelly-criterion sizing and a Roth IRA tracker.
- **Learn:** an 11-unit, 55-lesson roadmap (XP, levels, quizzes with a calculator) plus a 67-term glossary, with expert sources on every lesson.
- **AI assistant (optional):** grounded, numbers-only context, per-person daily limits, explicit consent.
- **Account:** download all your data, or delete your account.

## Project layout

```
streamlit_app.py            entry point
frontend/                   pages (views/), theme, helpers
backend/app/
  financial_engine/         pure Python maths (no database, no Streamlit)
  services/ repositories/ models/    the layers, in that order
  education/                glossary + lesson curriculum
  scripts/                  check_db, seed, preflight
alembic/                    database migrations
.github/workflows/          tests on every push; weekly encrypted backup
```

Layers never skip: `views -> frontend helpers -> services -> repositories -> models`.

## Run it locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml     # fill in; see GOOGLE_OAUTH_SETUP.md
alembic upgrade head
streamlit run streamlit_app.py
pytest
```

With no `DATABASE_URL` it uses a throwaway SQLite file. For a quick look without Google, set `DEV_LOGIN=true` and `APP_ENV=development` for a "Continue as demo user" button (never available in production).

## Deploy

See `STEP15_DEPLOY.md`: Supabase Session pooler, `alembic upgrade head`, Streamlit Community Cloud secrets, Google redirect URI, then `python -m backend.app.scripts.preflight`.

## Configuration

All settings come from environment variables or Streamlit secrets (never from code). See `.streamlit/secrets.toml.example` for every one: `APP_ENV`, `DATABASE_URL`, `LEGAL_NAME`, `SUPPORT_EMAIL`, `APP_URL`, `AGENT_ENABLED`, `GROQ_API_KEY`, `AGENT_DAILY_LIMIT`, `LOG_LEVEL`, and the `[auth]` section.

## Keeping it current

Tax limits and benchmark figures in the lessons and engine change every year. Each lesson unit carries a "checked" month; refresh them each January against IRS, SSA and FINRA publications.

## License and disclaimer

SalaryStrat provides general educational information. It is not a registered investment adviser, tax preparer or law firm.

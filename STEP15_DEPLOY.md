# Step 15 — Deploy & harden: your launch guide

**Time:** about 60–90 minutes the first time. Everything marked **YOU** needs your accounts. Everything marked **DONE** is already in the code.

## What is already done for you (in `step15_files.zip`)
- **DONE** Privacy notice, Terms of use and "not financial advice" text, shown on the sign-in page and in **Account** (they use your name and e-mail from secrets, and say whether the AI assistant is on).
- **DONE** Logging that hides database passwords; errors show visitors only the error type (details stay in your logs); no Streamlit telemetry; smaller database pools for Supabase's connection limit.
- **DONE** `preflight` checker that tells you in plain words what is wrong with your production settings, the database, migrations and row-level security.
- **DONE** `.streamlit/secrets.toml.example` with every setting; GitHub Actions that run all tests on every push and take a weekly **encrypted** database backup; a rewritten README.
- Already in the app from earlier steps: Google-only login, per-user data isolation, data export and account deletion, AI daily limits and consent, `DEV_LOGIN` ignored in production, production refuses to start on SQLite.

## What I could not do
I cannot reach your Supabase, Google, GitHub or Streamlit accounts, so I did not test against your real database or the live site. Run the checker (Part 3) and the final checklist (Part 7): they are how we verify it.

---

## Part 1 — Apply the code (5 min) · YOU
```
unzip -o ~/Downloads/step15_files.zip
pytest
```
Expect about 880 passed. No migration in this step (`alembic current` stays **0011**).

Then check nothing secret is tracked by git. **Both commands must print nothing:**
```
git ls-files | grep -E "secrets.toml$|^\.env|\.db$"
git ls-files | grep -i "GROQ\|client_secret"
```
If either prints a file, tell me before pushing. Then:
```
git add -A
git commit -m "Step 15: deployment and hardening"
git push
```
Open the **Actions** tab on GitHub: the `tests` workflow should turn green.

## Part 2 — Supabase (10 min) · YOU
1. In your project click **Connect**, choose **Session pooler**, and copy the string. It looks like
   `postgresql://postgres.<project-ref>:[YOUR-PASSWORD]@aws-0-<region>.pooler.supabase.com:5432/postgres`.
   Do **not** use "Direct connection": Streamlit Cloud cannot reach it.
2. Replace `[YOUR-PASSWORD]` (remove the brackets) with your database password. If it contains `@ : / ? #`, URL-encode them (`@` becomes `%40`), or reset the password in Settings → Database to something letters-and-numbers only. Do not paste this URL into chat.
3. Put that URL in your local `.env` as `DATABASE_URL=...` and run, against production:
   ```
   alembic upgrade head
   alembic current
   ```
   **`alembic current` must show 0011.**
4. Heads-up: **free Supabase projects pause after 7 days with no activity.** The weekly backup in Part 6 counts as activity, so it doubles as a keep-alive. If the app ever shows "We couldn't load your data", open the Supabase dashboard and click **Restore**.

## Part 3 — Check your production settings (10 min) · YOU
1. Make a file **outside the repo** (for example `~/salarystrat-prod.toml`) by copying `.streamlit/secrets.toml.example` and filling in real values:
   - `APP_ENV = "production"`, your pooler `DATABASE_URL`, `LEGAL_NAME`, `SUPPORT_EMAIL`, `APP_URL`.
   - `AGENT_ENABLED = "true"` and your `GROQ_API_KEY` (you chose AI on at launch). Keep `AGENT_DAILY_LIMIT` modest, for example `"10"`, and set `AGENT_GLOBAL_DAILY_LIMIT` to what you are comfortable paying or the free tier allows.
   - `[auth]`: for now use the redirect URI you will have in Part 5 (next step explains choosing the app address first).
   - `cookie_secret`: run `python -c "import secrets; print(secrets.token_urlsafe(32))"`. Use a **new** one for production.
2. Run:
   ```
   python -m backend.app.scripts.preflight --secrets ~/salarystrat-prod.toml
   ```
   Fix every `FAIL` line (each says how). It also checks that **row-level security is on for every table**, which protects your data from Supabase's public API key.
3. Never commit or email that file. You will paste its contents into Streamlit in Part 5.

## Part 4 — Google Cloud (10 min) · YOU
Pick your app address **first**: you choose it on Streamlit's create screen (Part 5), for example `salarystrat` gives `https://salarystrat.streamlit.app`. Use the same one everywhere.
1. Google Cloud console → **Google Auth Platform → Clients** → open your OAuth client. Under **Authorized redirect URIs** click **Add URI** and add
   `https://<your-app>.streamlit.app/oauth2callback` (keep the localhost one for local work). Save. It can take a few minutes to apply.
2. **Audience** → change **Testing** to **In production** (Publish app). SalaryStrat only asks for name, e-mail and picture, which are non-sensitive, so no Google review is needed. Until you do this, only your listed test users can sign in.
3. **Branding**: leave the home page and privacy-policy link fields empty unless Google insists. If it does, tell me what it says. (If you add one, it must be on an authorized domain.)

## Part 5 — Streamlit Community Cloud (15 min) · YOU
1. Go to **share.streamlit.io**, sign in with GitHub, and allow access to your repository (private repos work once you grant it).
2. **Create app → Deploy a public app from GitHub**: repository, branch `main`, main file path `streamlit_app.py`. Under **App URL** type your chosen subdomain.
3. **Advanced settings**: Python version **3.13** (the version CI tests). Paste your full production TOML into **Secrets** (the same content you checked in Part 3). Keep top-level lines above `[auth]`.
4. Click **Deploy**. The first start takes a few minutes while it installs `requirements.txt`.
5. If it fails, open **Manage app** (bottom right) to read the logs and paste me the last lines, **after deleting anything that looks like a password or key**.

## Part 6 — Backups and alerts (10 min) · YOU
1. GitHub repo → **Settings → Secrets and variables → Actions → New repository secret**:
   - `BACKUP_DATABASE_URL`: the same Session pooler URL.
   - `BACKUP_PASSPHRASE`: a long random phrase. **Save it in a password manager; without it a backup cannot be opened.**
2. **Actions → backup → Run workflow** once to test. Download the artifact and confirm a `.dump.gpg` file exists. (I could not run this workflow from here; if it fails, send me the error.)
3. To restore later: `gpg -d salarystrat-DATE.dump.gpg > x.dump` then `pg_restore --no-owner -d <new database url> x.dump`.
4. Optional but wise: in Groq's console set a spend/usage limit, and in Google Cloud → Billing set a budget alert (the app needs no paid Google service).

## Part 7 — Launch checklist (10 min) · YOU
Use a **different Google account** that is not in your test list, in a private window.
- [ ] Open `https://<your-app>.streamlit.app`: the sign-in page shows, with Privacy, Terms and "Not financial advice" sections.
- [ ] Sign in with the new Google account. You land on the app; no "Continue as demo user" button anywhere.
- [ ] Create a plan, add income, an account and a debt. Reload the page: everything is still there.
- [ ] Learn → open a lesson, answer questions, use the calculator, finish it. Reload: progress is kept.
- [ ] Ask the AI assistant a question (consent screen first). Confirm a daily count appears.
- [ ] Account → download my data works; Privacy shows your name and e-mail.
- [ ] Sign out and sign back in.
- [ ] Delete that test account (Account → delete). Confirm you can sign up fresh again.
- [ ] In Supabase → Table editor: the test user's rows are gone.
- [ ] Run `python -m backend.app.scripts.preflight --secrets ~/salarystrat-prod.toml` once more: all PASS.

## Part 8 — Housekeeping after launch
- **Sleeping app:** free Community Cloud apps sleep after a period with no visitors; the first visitor sees a "wake up" button and waits about 30 seconds. That is normal.
- **Each January:** refresh tax limits and the lesson figures (each unit shows its "checked" month).
- **Secrets that ever leaked** (pasted in chat, committed): rotate them: Google client secret, Groq key, Supabase database password, cookie secret.
- Have a lawyer review the Privacy and Terms text if you promote the app widely, charge money, or store anything beyond what it stores today.

## One optional change to `streamlit_app.py` (you hand-edit this file, so I did not ship it)
Find:
```
except Exception:
    st.error("We couldn't load your data. Please refresh the page in a moment.")
```
Replace with:
```
except Exception:
    import logging
    logging.getLogger(__name__).exception("Could not load plans for user %s", user_id)
    st.error("We couldn't load your data. Please refresh the page in a moment.")
```
This writes the real reason to the Streamlit logs, which is the first place to look if the database is paused or the password is wrong.

## If something goes wrong
| What you see | Likely cause |
|---|---|
| `redirect_uri_mismatch` from Google | The URI in Google (Part 4) differs from `redirect_uri` in Secrets, including `https` and no trailing slash. |
| `access_denied` / "app not verified" | The Google app is still in Testing (Part 4 step 2). |
| "We couldn't load your data" | Supabase paused, wrong password, or you used the Direct connection instead of the Session pooler. |
| App crashes at start: "APP_ENV is 'production' but DATABASE_URL..." | `DATABASE_URL` missing from Secrets, or placed below `[auth]`. |
| "Too many connections" in logs | Lower `DB_POOL_SIZE` to `"2"` and `DB_MAX_OVERFLOW` to `"1"` in Secrets. |
| Assistant says unavailable | `AGENT_ENABLED` or `GROQ_API_KEY` missing, or the daily limit was reached. |

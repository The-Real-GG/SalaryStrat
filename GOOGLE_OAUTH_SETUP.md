# Setting up "Sign in with Google" (about 15 minutes, one time)

You need a free Google account. Nothing here costs money. SalaryStrat only asks Google for your user's **name, email and profile picture**; those are standard, non-sensitive permissions, so Google does not require a security review to publish.

## Part 1: Create the Google project

1. Go to <https://console.cloud.google.com/> and sign in. Accept the terms if asked.
2. At the top left, click the project picker, then **New Project**. Name it `SalaryStrat`, then **Create**. Make sure it's selected afterwards.

## Part 2: Configure the sign-in screen

3. Open <https://console.cloud.google.com/auth/overview> (the **Google Auth Platform**). If it shows **Get started**, click it.
4. **Branding** (left menu):
   - **App name:** `SalaryStrat` (users see this on Google's sign-in popup).
   - **User support email:** your email.
   - **Authorized domain:** use `example.com` while developing/testing on Streamlit Cloud (this is what Streamlit's own tutorial says). Click **Save**.
5. **Audience** (left menu):
   - It starts in **Testing** mode: only people you list can sign in.
   - Under **Test users**, click **Add users**, enter **your own Google email**, and **Save**. (Add anyone else who should try it before launch.)
   - Don't publish yet. That's Step 6.

## Part 3: Create the credentials

6. **Clients** (left menu), then **Create client**.
7. **Application type:** `Web application`. **Name:** `SalaryStrat local` (private label).
8. Leave *Authorized JavaScript origins* empty.
9. Under **Authorized redirect URIs**, click **Add URI** and enter exactly:
   `http://localhost:8501/oauth2callback`
10. Click **Create**. Open the client you just made and copy the **Client ID** and **Client secret** somewhere private (a password manager is ideal). Treat the secret like a password.

## Part 4: Put the values in your project

11. In your project folder, copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` (it's git-ignored, so it never reaches GitHub).
12. Generate a cookie secret. Run this and copy the output:
    ```
    python -c "import secrets; print(secrets.token_urlsafe(32))"
    ```
13. Edit `.streamlit/secrets.toml`:
    - Keep your real `DATABASE_URL` line at the **top**, above `[auth]` (anything below `[auth]` belongs to it).
    - Under `[auth]`, set `cookie_secret` (step 12), `client_id` and `client_secret` (step 10). Leave `redirect_uri` and `server_metadata_url` as they are.

## Part 5: Try it

14. Run `streamlit run streamlit_app.py`. You should see **Sign in with Google**. Click it, choose your test-user account, and approve. You land on the Dashboard.

### If it doesn't work
| What you see | Cause |
|---|---|
| Page says "Google sign-in isn't configured yet" | `[auth]` values missing or still placeholders (`xxx`, `replace-with…`). |
| Google error `redirect_uri_mismatch` | The URI in Google (step 9) doesn't exactly match `redirect_uri` in secrets.toml, including `http` vs `https` and the port. |
| Google error `access_denied` / "app not verified" | Your email isn't in **Audience → Test users** (step 5). |
| Signed in but app says "email already linked to a different sign-in account" | Same email, different Google account id; contact me, this shouldn't happen. |
| Sign-in works but data won't load | `DATABASE_URL` problem, not Google; run `python -m backend.app.scripts.check_db`. |

## Later, for the public launch (Step 6)
- Add your deployed address as a **second redirect URI** on the same client: `https://<your-app>.streamlit.app/oauth2callback`, and use that same value for `redirect_uri` in the Cloud app's Secrets.
- On **Audience**, switch the app from **Testing** to **In production / Published** so anyone with a Google account can sign in.
- Never put `client_secret` or `cookie_secret` in GitHub. They go only in Cloud "Secrets".

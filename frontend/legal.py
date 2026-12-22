"""Privacy notice, terms and the 'not advice' statement (Step 15). Plain-language text built from the real behaviour of
the app. The owner's name and contact e-mail come from settings (LEGAL_NAME, SUPPORT_EMAIL, APP_URL). This is a sensible
starting point, not legal advice: have a lawyer review it before you promote the app widely or take payments."""
import streamlit as st

from backend.app.configuration import config
from backend.app.services import agent_service

EFFECTIVE = "December 22, 2026"


def operator() -> str:
    return config.LEGAL_NAME or "the owner of SalaryStrat"


def contact() -> str:
    return config.SUPPORT_EMAIL or "the support e-mail address listed where you found this app"


def not_advice_md() -> str:
    return ("**SalaryStrat is for education and planning only.** It is not financial, investment, tax, legal or insurance "
            "advice, and it is not a substitute for a licensed professional who knows your whole situation. Scores, "
            "forecasts and suggestions are estimates from the numbers you enter and from simple assumptions. They can be "
            "wrong, markets and tax rules change, and past results do not predict future ones. Investing involves risk, "
            "including the loss of money. You are responsible for your own decisions.")


def privacy_md(ai_enabled: bool | None = None) -> str:
    ai_on = agent_service.is_available() if ai_enabled is None else ai_enabled
    ai = ("""
**The AI assistant.** If you agree inside the assistant panel, the page's numbers (amounts, rates, ratios and the app's own
titles) and the question you type are sent to our AI provider, Groq, to produce an answer. We do not send your name, e-mail,
the names you gave your accounts, debts, goals or plans, or any notes. We do not store your questions or the answers; we
only keep a count of questions per day to enforce a daily limit. You can withdraw consent at any time in the assistant panel.
Please do not type personal identifiers into the assistant." """ if ai_on else """
**The AI assistant** is switched off right now. If we switch it on, this notice will be updated and you will be asked for
consent before anything is sent anywhere.""")
    return f"""
*Effective {EFFECTIVE}. Operated by {operator()}. Questions: {contact()}.*

**What we collect.** When you sign in with Google we receive your name, e-mail address, profile picture and a Google account
identifier. We never see your Google password. Everything else is what you choose to type in: income, expenses, accounts,
balances, debts, goals, retirement and IRA details, settings, lesson progress and score history.

**Why.** Only to run the app for you: to calculate your numbers, show your plans, remember your progress and keep you signed in.

**Where it lives.** Your data is stored in a managed PostgreSQL database (Supabase). The app runs on Streamlit Community
Cloud. Sign-in is handled by Google. These companies process data on our behalf under their own terms and privacy policies.
Data is encrypted in transit, and every database table is protected with row-level security. Our code only ever reads and
writes the rows that belong to the signed-in person.
{ai}

**Cookies.** Streamlit sets a sign-in cookie so you stay signed in. We do not use advertising or tracking cookies and we do not
run analytics on you.

**We do not sell your data**, share it for advertising, or give it to anyone except the service providers above, or if the
law requires it.

**How long we keep it.** Until you delete it. In **Account** you can download a copy of everything we hold about you (JSON) and
permanently delete your account and all of its data. Backups made by our database provider may take a short time to age out.

**Security.** We take reasonable steps (sign-in through Google, per-person data isolation, no secrets in the code, limited logs
that never contain your passwords, tokens or entries). No online service is perfectly secure; please use a strong Google
password and two-step verification.

**Children.** SalaryStrat is for people 18 and older.

**Changes.** If we change this notice in a meaningful way we will update the date above.

**Your choices.** To ask a question, correct something or request deletion help, e-mail {contact()}.
"""


def terms_md() -> str:
    return f"""
*Effective {EFFECTIVE}. Operated by {operator()}.*

**Using SalaryStrat.** You may use the app for your own personal planning if you are 18 or older. Do not misuse it: no attempts to
access other people's data, break or overload the service, scrape it, or use it for anything unlawful.

**Education, not advice.** {not_advice_md()}

**Your numbers.** You are responsible for the accuracy of what you enter. Tax limits and other figures are checked against
published sources at the time the content is written and can become out of date; the lessons say when they were last checked.

**No warranty.** The app is provided "as is" and "as available", with no promise that it is error-free, always online or that
your data will never be lost. To the fullest extent the law allows, {operator()} is not liable for losses that come from using,
or being unable to use, the app or from decisions you make based on it.

**Your account.** You can delete your account and its data at any time in **Account**. We may suspend access that breaks these
terms or puts the service at risk.

**Changes.** We may change the app or these terms. Continuing to use the app after a change means you accept it.

Contact: {contact()}.
"""


def legal_sections() -> None:
    """Three collapsed sections: used on the signed-out page and in Account."""
    with st.expander("Not financial advice"):
        st.markdown(not_advice_md())
    with st.expander("Privacy notice"):
        st.markdown(privacy_md())
    with st.expander("Terms of use"):
        st.markdown(terms_md())

"""Account: who you're signed in as, data download, sign out, and permanent deletion."""
import json

import streamlit as st

from backend.app.configuration.database import session_scope
from backend.app.repositories import user_repository as users
from backend.app.repositories.errors import RepositoryError
from backend.app.services.export_service import export_user_data
from frontend import agent_panel, auth, legal, state

uid = state.require_user()
agent_panel.mount("account")

st.title("Account")
state.show_flash()

with session_scope() as db:
    user = users.get_user(db, uid)
    export = export_user_data(db, uid)

if user.avatar_url:
    st.image(user.avatar_url, width=64)
st.write(f"**{user.name or 'No name set'}**")
st.text(user.email)
st.caption("You sign in with Google. SalaryStrat never sees or stores your Google password.")

st.subheader("Your data")
st.download_button("Download a copy of my data (JSON)", data=json.dumps(export, indent=2, default=str),
                   file_name="salarystrat-my-data.json", mime="application/json")

st.subheader("Legal")
legal.legal_sections()

st.subheader("Sign out")
if st.button("Sign out"):
    auth.logout()

st.subheader("Delete my account")
st.warning("This permanently deletes your profile, every plan, every account and debt you entered, your IRAs, "
           "and your score history. It cannot be undone.")
typed = st.text_input(f"Type your email address ({user.email}) to confirm")
if st.button("Permanently delete my account", disabled=typed.strip().lower() != user.email):
    try:
        with session_scope() as db:
            users.delete_user(db, uid)
    except RepositoryError as exc:
        st.error(str(exc))
    else:
        auth.logout()
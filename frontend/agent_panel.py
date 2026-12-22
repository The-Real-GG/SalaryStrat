"""The AI assistant: a round button in the bottom-right corner that opens a side panel on the right (Step 11).

Mounted by each page right after sign-in (`agent_panel.mount("dashboard")`). It is a fragment, so asking a question reruns
only the panel, not the page behind it. Invisible unless the assistant is enabled and has an API key. The conversation lives
only in this browser session: nothing typed or answered is stored."""
import streamlit as st
from streamlit.errors import StreamlitAPIException

from backend.app.repositories.errors import RepositoryError
from backend.app.services import agent_knowledge
from backend.app.services import agent_service as agent
from frontend import state, theme

CSS = """
<style>
.st-key-agent_fab { position: fixed; right: 24px; bottom: 24px; z-index: 1000; width: auto !important; }
.st-key-agent_fab button { width: 62px; height: 62px; min-height: 62px; border-radius: 50%; padding: 0; background: var(--teal);
  border: 3px solid var(--ink); box-shadow: 0 4px 14px rgba(0,0,0,.25); }
.st-key-agent_fab button:hover { background: var(--mint); border-color: var(--ink); }
.st-key-agent_fab button p { font-size: 1.7rem; line-height: 1; }
.st-key-agent_panel { position: fixed; top: 0; right: 0; bottom: 0; width: min(430px, 100vw); z-index: 1001; background: var(--sky);
  border-left: 3px solid var(--ink); padding: 1rem 1.1rem; overflow-y: auto; box-shadow: -6px 0 24px rgba(0,0,0,.18); }
.st-key-agent_msgs { max-height: calc(100vh - 360px); overflow-y: auto; padding-right: .3rem; }
.st-key-agent_scroll { height: 0; overflow: hidden; margin: 0; }
.agent-note { font-size: .78rem; opacity: .75; }
</style>
"""

GREETING = ("Hi! I can explain what you see on this page and what it means for your numbers. "
            "I give general education, not financial advice.")


def _refresh() -> None:
    """Rerun just this panel. (A full rerun is the fallback where a fragment rerun is not available, such as in tests.)"""
    try:
        st.rerun(scope="fragment")
    except StreamlitAPIException:
        st.rerun()


def _messages() -> list[dict]:
    return st.session_state.setdefault("agent_msgs", [])


def _status(uid: int) -> agent.Status:
    from backend.app.configuration.database import session_scope
    with session_scope() as db:
        return agent.status(db, uid)


def _ask(uid: int, pid: int, page: str, question: str) -> None:
    history = list(_messages())
    _messages().append({"role": "user", "content": question})
    try:
        with st.spinner("Thinking…"):
            answer = agent.ask(uid, pid, page, history, question)
    except RepositoryError as exc:
        _messages().append({"role": "assistant", "content": str(exc), "error": True})
    else:
        _messages().append({"role": "assistant", "content": answer.text})
        st.session_state["agent_remaining"] = answer.remaining


def _scroll_to_newest(count: int) -> None:
    """Scroll the message list so the newest message is in view. The tiny script lives in a hidden frame; `count` is in the
    page so the frame reloads (and scrolls) whenever a message is added. If scripts are blocked the list simply stays where it was."""
    from streamlit.components.v1 import html
    with st.container(key="agent_scroll"):
        html(f"""<script>/* {count} */
        (function () {{
          var tries = 0;
          function go() {{
            try {{
              var box = window.parent.document.querySelector('.st-key-agent_msgs');
              if (box) {{ box.scrollTop = box.scrollHeight; }}
            }} catch (e) {{}}
            if (++tries < 8) setTimeout(go, 150);
          }}
          go();
        }})();</script>""", height=0)


def _consent_view(uid: int) -> None:
    from backend.app.configuration.database import session_scope
    st.markdown("**Before we start**")
    st.write("When you ask a question, the assistant sends your question and a short, numbers-only summary of this page "
             "(amounts, rates and scores, never your name, e-mail, or account names) to Groq, our AI provider, to write the answer. "
             "We do not store your questions or its answers. Groq says it does not train on this data and does not keep it "
             "by default, apart from short troubleshooting logs.")
    if st.button("I agree, continue", type="primary", key="agent_agree"):
        with session_scope() as db:
            agent.set_consent(db, uid, True)
        _refresh()


@st.fragment
def _panel(uid: int, pid: int, page: str) -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    if not st.session_state.get("agent_open"):
        with st.container(key="agent_fab"):
            if st.button("💬", key="agent_open_btn", help="Ask the assistant about this page"):
                st.session_state["agent_open"] = True
                _refresh()
        return

    info = _status(uid)
    with st.container(key="agent_panel"):
        head, close = st.columns([5, 1])
        head.markdown("### Ask SalaryStrat")
        if close.button("✕", key="agent_close_btn", help="Close"):
            st.session_state["agent_open"] = False
            _refresh()
        if not info.consented:
            _consent_view(uid)
            return

        pending = st.session_state.pop("agent_pending", None)
        if pending:
            _ask(uid, pid, page, pending)
        msgs = _messages()
        with st.container(key="agent_msgs"):
            for m in msgs:                                 # oldest first, like any chat
                with st.chat_message(m["role"]):
                    st.markdown(m["content"])
            if not msgs:
                with st.chat_message("assistant"):
                    st.markdown(GREETING)
        _scroll_to_newest(len(msgs))
        if not msgs:
            for i, q in enumerate(agent_knowledge.STARTERS.get(page, [])):
                if st.button(q, key=f"agent_starter_{i}", use_container_width=True):
                    st.session_state["agent_pending"] = q
                    _refresh()

        left = st.session_state.get("agent_remaining", info.remaining)
        if info.remaining <= 0:
            st.info("You have used today's questions. The count resets at midnight UTC.")
        else:
            question = st.chat_input("Ask about this page…", key="agent_input", max_chars=agent.MAX_QUESTION_CHARS)
            if question:
                st.session_state["agent_pending"] = question
                _refresh()
            st.markdown(f'<div class="agent-note">{min(left, info.remaining)} of {info.limit} questions left today.</div>', unsafe_allow_html=True)
        with st.expander("Privacy and options"):
            st.write("Only a numbers-only summary of this page and your question are sent to Groq. Nothing is stored here.")
            c1, c2 = st.columns(2)
            if c1.button("Clear chat", key="agent_clear"):
                st.session_state["agent_msgs"] = []
                _refresh()
            if c2.button("Stop sharing", key="agent_withdraw"):
                from backend.app.configuration.database import session_scope
                with session_scope() as db:
                    agent.set_consent(db, uid, False)
                st.session_state["agent_msgs"] = []
                _refresh()


def mount(page: str) -> None:
    """Call near the top of a page, after `state.require_user()`. Shows nothing when the assistant is off."""
    if not agent.is_available():
        return
    _panel(state.require_user(), state.active_portfolio_id(), page)

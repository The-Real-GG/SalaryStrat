"""Plain-language help for the pages, always read from the glossary so a term is explained the same way everywhere (Step 13).

    help=tips.tip("dti")                      the glossary's one-sentence meaning, plus a pointer to the Learn page
    help=tips.tip("apr", "e.g. 23.99")        ... plus a line that is specific to this field
    theme.bar(..., tip=tips.plain("dti"))     for HTML pieces (bars and stat tiles), where Streamlit's help= does not apply
Asking for a key that is not in the glossary raises at once, and a test scans the pages for every key they use."""
import streamlit as st

from backend.app.education import glossary
from backend.app.education.why import WHY

MORE = "More in Learn → Glossary."


def plain(key: str, extra: str = "") -> str:
    """The one-sentence meaning (and an optional extra sentence), as plain text."""
    t = glossary.get(key)
    return f"{t.plain} {extra}".strip()


def tip(key: str, extra: str = "") -> str:
    """Text for a Streamlit help= tooltip."""
    t = glossary.get(key)
    return f"**{t.name}.** {plain(key, extra)}\n\n{MORE}"


def why_box(key: str) -> None:
    """The three short answers for one score part: what it measures, how it is worked out, what would raise it."""
    w = WHY[key]
    st.markdown(f"**{w.title}**")
    st.markdown(f"*What it measures.* {w.measures}")
    st.markdown(f"*How it is worked out.* {w.how}")
    st.markdown(f"*What would raise it.* {w.improve}")
    names = [glossary.get(k).name for k in w.glossary]
    if names:
        st.caption("Words used here, explained in Learn → Glossary: " + ", ".join(names) + ".")

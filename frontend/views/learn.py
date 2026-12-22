"""Learn: the lesson Roadmap (opens first) and the Glossary."""
import string

import streamlit as st

from backend.app.education import glossary
from frontend import roadmap, state, theme

state.require_user()

ALL = "All topics"
SEARCH_KEY, TOPIC_KEY = "learn_search", "learn_topic"


def _jump(name: str) -> None:
    """Related-term buttons: search for that term (runs before the page redraws, so changing widget state is allowed)."""
    st.session_state[SEARCH_KEY] = name
    st.session_state[TOPIC_KEY] = ALL


def glossary_section() -> None:
    st.write("Every money word used in SalaryStrat, in plain language. Open a term for the longer explanation and a worked example. "
             "A small ? next to a label elsewhere in the app explains it in one sentence.")
    c1, c2 = st.columns([2, 1])
    query = c1.text_input("Search", key=SEARCH_KEY, placeholder="Try: match, APR, percentile, 401(k)", label_visibility="collapsed")
    topic = c2.selectbox("Topic", [ALL, *glossary.CATEGORIES], key=TOPIC_KEY, label_visibility="collapsed")
    found = glossary.search(query, None if topic == ALL else topic)
    st.caption(f"{len(found)} of {len(glossary.GLOSSARY)} terms" + (f' matching "{query}"' if query.strip() else ""))
    if not found:
        st.info("No term matches that. Try a shorter word, or choose All topics.")
        return
    letters = sorted({t.name[0].upper() for t in found})
    st.markdown('<div class="ss-az">' + " ".join(f"<b>{l}</b>" for l in letters) + "</div>", unsafe_allow_html=True)
    for letter in letters:
        st.markdown(f'<div class="ss-az-letter">{letter}</div>', unsafe_allow_html=True)
        for t in (x for x in found if x.name[0].upper() == letter):
            with st.container(border=True, key=f"term_{t.key}"):
                st.markdown(f"**{theme.esc(t.name)}** &nbsp;<span style='opacity:.6;font-size:.85rem'>{theme.esc(t.category)}</span>",
                            unsafe_allow_html=True)
                st.write(t.plain)
                with st.expander("Explain more"):
                    st.write(t.explain)
                    st.markdown(f"**Example.** {t.example}")
                    if t.related:
                        st.caption("Related terms")
                        cols = st.columns(min(len(t.related), 4))
                        for col, r in zip(cols, t.related[:4]):
                            col.button(glossary.get(r).name, key=f"rel_{t.key}_{r}", on_click=_jump, args=(glossary.get(r).name,))
                    if t.also:
                        st.caption("Also called: " + ", ".join(t.also))


# The first section is the one the page opens on. Add new sections here.
SECTIONS = [("Roadmap", roadmap.roadmap_section), ("Glossary", glossary_section)]

st.title("Learn")
state.show_flash()
if roadmap.RUN in st.session_state:
    roadmap.player()                       # a lesson is open: it takes over the page until it is closed
elif len(SECTIONS) == 1:
    SECTIONS[0][1]()
else:
    for tab, (_, render) in zip(st.tabs([name for name, _ in SECTIONS]), SECTIONS):
        with tab:
            render()

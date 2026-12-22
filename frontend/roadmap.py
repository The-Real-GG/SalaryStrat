"""The Learn roadmap (Step 14): a winding path of lessons, and the lesson player (cards, then a quick quiz)."""
import random

import streamlit as st

from backend.app.configuration.database import session_scope
from backend.app.education import curriculum, glossary, lessons as L
from backend.app.services import lesson_service
from frontend import calculator, state, theme

RUN = "lesson_run"                 # session-state key holding the lesson being played
PATH = [2, 3, 4, 3, 2, 1, 0, 1]    # column used by each node, so the path winds from side to side
UNIT_CLASS = {"teal": "teal", "gold": "gold", "coral": "coral"}


# ------------------------------------------------------------------ data
def _progress() -> lesson_service.Progress:
    with session_scope() as db:
        return lesson_service.get_progress(db, state.require_user())


def _save(lesson_id: str, correct: int, total: int) -> lesson_service.Result:
    with session_scope() as db:
        return lesson_service.finish_lesson(db, state.require_user(), lesson_id, correct, total)


# ------------------------------------------------------------------ roadmap
def _open(lesson_id: str) -> None:
    st.session_state.setdefault(OPEN, set()).add(curriculum.unit_of(lesson_id).id)
    st.session_state[RUN] = {"id": lesson_id, "step": 0, "n": st.session_state.get(RUN, {}).get("n", 0) + 1,
                             "results": {}, "picked": [], "saved": None}


OPEN = "road_open"        # session key: set of unit ids currently expanded
VER = "road_ver"          # bumped by Expand all / Collapse all so the expanders are rebuilt


def _toggle(unit_id: str, key: str) -> None:
    opened = st.session_state.setdefault(OPEN, set())
    (opened.add if st.session_state.get(key) else opened.discard)(unit_id)


def _set_all(expand: bool) -> None:
    st.session_state[OPEN] = {u.id for u in curriculum.UNITS} if expand else set()
    st.session_state[VER] = st.session_state.get(VER, 0) + 1


def _close() -> None:
    st.session_state.pop(RUN, None)


def _summary_html(p: lesson_service.Progress) -> str:
    pct = 100 * p.xp_into_level / p.xp_for_level
    total = len(curriculum.LESSONS)
    return (f'<div class="ss-level"><div><span class="ss-level-num">Level {p.level}</span> '
            f'<span class="ss-level-name">{theme.esc(p.level_name)}</span></div>'
            f'<div class="ss-xpbar"><div class="ss-xpfill" style="width:{pct:.0f}%"></div></div>'
            f'<div class="ss-level-meta">{p.xp_into_level} / {p.xp_for_level} XP to the next level &nbsp;·&nbsp; '
            f'{p.lessons_done} of {total} lessons done</div></div>')


def roadmap_section() -> None:
    p = _progress()
    st.markdown(_summary_html(p), unsafe_allow_html=True)
    nxt = p.next_lesson
    c1, c2 = st.columns([1, 3])
    if nxt:
        nl = curriculum.get(nxt)
        c1.button("Continue", key="road_continue", type="primary", on_click=_open, args=(nxt,), width="stretch")
        c2.caption(f"Up next: {nl.title} ({nl.minutes} min). You can open any lesson, in any order.")
    else:
        c1.success("Roadmap complete!")
        c2.caption("You have finished every lesson. Open any of them again to review.")
    h1, h2, h3 = st.columns([6, 1.2, 1.2], vertical_alignment="center")
    h1.caption("Click a section's title to open it and see its lessons.")
    h2.button("Expand all", key="road_expand", on_click=_set_all, args=(True,), width="stretch")
    h3.button("Collapse all", key="road_collapse", on_click=_set_all, args=(False,), width="stretch")
    for unit, stat in zip(curriculum.UNITS, p.units):
        _unit(unit, stat, p)
    st.caption("Lessons are general education, not personal financial, tax or legal advice. Figures were last checked in "
               f"{curriculum.UNITS[0].checked}; rules change, so confirm important numbers with the linked sources.")


def _unit(unit, stat: dict, p: lesson_service.Progress) -> None:
    key = f"unit_{unit.id}_{st.session_state.get(VER, 0)}"
    opened = unit.id in st.session_state.get(OPEN, set())
    done = "  ✅" if stat["complete"] else ""
    label = f"{unit.icon}  {unit.title}{done}  ·  {stat['done']}/{stat['total']}"
    with st.container(key=f"unitbox_{UNIT_CLASS[unit.color]}_{unit.id}"):
        with st.expander(label, expanded=opened, key=key, on_change=_toggle, args=(unit.id, key)):
            st.markdown(f'<div class="ss-unit-blurb">{theme.esc(unit.blurb)}</div>', unsafe_allow_html=True)
            for i, les in enumerate(unit.lessons):
                cols = st.columns(5)
                col = cols[PATH[i % len(PATH)]]
                kind = "done" if les.id in p.done else ("next" if les.id == p.next_lesson else "open")
                lab = "✓" if kind == "done" else ("▶" if kind == "next" else str(i + 1))
                with col.container(key=f"node_{kind}_{les.id}"):
                    st.button(lab, key=f"open_{les.id}", on_click=_open, args=(les.id,), help=f"{les.title} · {les.minutes} min")
                    st.markdown(f'<div class="ss-node-title">{theme.esc(les.title)}<span>{les.minutes} min</span></div>', unsafe_allow_html=True)


# ------------------------------------------------------------------ lesson player
def _run() -> dict:
    return st.session_state[RUN]


def _go(delta: int) -> None:
    _run()["step"] = max(0, _run()["step"] + delta)
    _run()["picked"] = []


def _shuffled(options, seed: str) -> list:
    items = list(enumerate(options))
    random.Random(seed).shuffle(items)
    return items


def _check(qi: int, q: L.Question, given) -> None:
    _run()["results"][qi] = {"given": given, "ok": L.is_correct(q, given)}


def _pick(item: str) -> None:
    _run()["picked"].append(item)


def _unpick() -> None:
    _run()["picked"] = []


def _qkey(run: dict, qi: int) -> str:
    return f"lq_{run['id']}_{run['n']}_{qi}"


def _fmt_answer(q: L.Question) -> str:
    n = f"{q.answer:,.0f}" if float(q.answer).is_integer() else f"{q.answer:,.2f}".rstrip("0")
    return f"${n}" if q.unit == "$" else (f"{n}%" if q.unit == "%" else f"{n} {q.unit}")


def _question(run: dict, les: L.Lesson, qi: int) -> None:
    q = les.questions[qi]
    done = run["results"].get(qi)
    st.markdown(f'<div class="ss-qprompt">{theme.esc(q.prompt)}</div>', unsafe_allow_html=True)
    key = _qkey(run, qi)
    seed = f"{run['id']}-{qi}-{run['n']}"
    if done is None:
        if q.kind == "choice":
            order = _shuffled(q.options, seed)
            labels = [t for _, t in order]
            pick = st.radio("Choose one", labels, index=None, key=key, label_visibility="collapsed")
            ready, given = pick is not None, (order[labels.index(pick)][0] if pick is not None else None)
        elif q.kind == "truefalse":
            pick = st.radio("True or false", ["True", "False"], index=None, key=key, horizontal=True, label_visibility="collapsed")
            ready, given = pick is not None, (pick == "True" if pick is not None else None)
        elif q.kind == "order":
            st.caption("Tap the items in the right order, first to last.")
            picked = run["picked"]
            for n, item in enumerate(picked, 1):
                st.markdown(f"**{n}.** {theme.esc(item)}")
            for k, item in _shuffled(q.options, seed):
                if item not in picked:
                    st.button(item, key=f"{key}_{k}", on_click=_pick, args=(item,), width="stretch")
            if picked:
                st.button("Start over", key=f"{key}_reset", on_click=_unpick)
            ready, given = len(picked) == len(q.options), list(picked)
        else:
            whole = float(q.answer).is_integer() and float(q.tolerance).is_integer()
            unit_word = {"$": "dollars", "%": "percent"}.get(q.unit, q.unit)
            val = st.number_input(f"Your answer, in {unit_word}", value=None, step=1 if whole else 0.1, min_value=0 if whole else 0.0,
                                  key=key, placeholder="Type a number", format="%d" if whole else "%.1f")
            ready, given = val is not None, val
        b1, b2, _ = st.columns([2, 2, 5])
        b1.button("Check answer", key=f"{key}_check", type="primary", disabled=not ready, on_click=_check, args=(qi, q, given), width="stretch")
        with b2:
            calculator.open_button(f"{key}_calc")
        return
    box = st.success if done["ok"] else st.error
    box(("Correct. " if done["ok"] else "Not quite. ") + q.why)
    if q.kind == "number" and not done["ok"]:
        st.caption(f"The answer is {_fmt_answer(q)}.")
    st.button("Continue", key=f"{key}_next", type="primary", on_click=_go, args=(1,))


def _results(run: dict, les: L.Lesson) -> None:
    if run["saved"] is None:
        correct = sum(1 for r in run["results"].values() if r["ok"])
        run["saved"] = _save(les.id, correct, len(les.questions))
        run["correct"] = correct
    r = run["saved"]
    total = len(les.questions)
    if r.passed:
        st.success(f"Lesson complete! You answered {run['correct']} of {total} correctly.")
        if r.first_time:
            st.markdown(f'<div class="ss-xpgain">+{r.xp_earned} XP</div>', unsafe_allow_html=True)
        if r.leveled_up:
            st.balloons()
            st.info(f"Level up! You are now Level {r.progress.level}: {r.progress.level_name}.")
        if r.unit_completed:
            st.success(f"Unit complete: {curriculum.unit_of(les.id).title}. Nice work.")
    else:
        st.warning(f"You got {run['correct']} of {total}. You need {L.PASS_PERCENT}% to finish a lesson, so give it another go. "
                   "Reading the cards again first often helps.")
    with st.expander("Words and sources from this lesson", expanded=False):
        for k in les.terms:
            t = glossary.get(k)
            st.markdown(f"**{theme.esc(t.name)}.** {t.plain}")
        if les.terms:
            st.caption("Find the full explanation under Learn → Glossary.")
        for title, url in les.sources:
            st.markdown(f"- [{title}]({url})" if url else f"- {title}")
    a, b, c = st.columns(3)
    a.button("Back to roadmap", key="lr_back", on_click=_close)
    if r.passed and r.progress.next_lesson:
        b.button("Next lesson", key="lr_next", type="primary", on_click=_open, args=(r.progress.next_lesson,))
    c.button("Retake this lesson", key="lr_again", on_click=_open, args=(les.id,))


def player() -> None:
    run = _run()
    les = curriculum.get(run["id"])
    nq = len(les.questions)
    last = len(les.cards) + nq
    step = min(run["step"], last)
    st.button("← Back to roadmap", key="lr_exit", on_click=_close)
    st.markdown(f'<div class="ss-lesson-title">{theme.esc(les.title)}</div>', unsafe_allow_html=True)
    st.progress(step / last if last else 1.0)
    if step < len(les.cards):
        c = les.cards[step]
        with st.container(border=True):
            st.markdown(f"### {c.title}")
            st.markdown(c.body)
        a, b = st.columns([1, 5])
        if step > 0:
            a.button("Back", key="lr_prev", on_click=_go, args=(-1,))
        b.button("Continue" if step < len(les.cards) - 1 else "Start the quiz", key="lr_cont", type="primary", on_click=_go, args=(1,))
    elif step < last:
        qi = step - len(les.cards)
        st.caption(f"Question {qi + 1} of {nq}")
        with st.container(border=True):
            _question(run, les, qi)
    else:
        _results(run, les)

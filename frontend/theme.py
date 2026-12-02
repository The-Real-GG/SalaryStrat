"""
SalaryStrat look and feel: colours, CSS, brand images and small HTML helpers.
Everything visual that is not Streamlit's own theme (.streamlit/config.toml) lives here.
"""
import base64
import html
from functools import lru_cache
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"

TEAL = "#32ada3"
MINT = "#8bd5cf"
ORANGE = "#ea9b1b"
SKY = "#e2fffc"
INK = "#111111"
FONT_STACK = '"DM Sans", "Google Sans Flex", system-ui, -apple-system, "Segoe UI", sans-serif'


# ----------------------------------------------------------------------------- assets
@lru_cache(maxsize=None)
def asset_uri(name: str) -> str | None:
    """A data: URI for assets/<name>, or None if the file is missing (callers fall back gracefully)."""
    path = ASSETS / name
    if not path.is_file():
        return None
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


def page_icon():
    """Browser-tab icon: the boxed Icon_App.png, else Icon.png, else an emoji."""
    for name in ("Icon_App.png", "Icon.png"):
        if (ASSETS / name).is_file():
            return str(ASSETS / name)
    return "💰"


# --------------------------------------------------------------------------------- CSS
def _css() -> str:
    google = asset_uri("Google_login.png")
    google_rule = (f"background: url('{google}') center / contain no-repeat !important; color: transparent !important;"
                   if google else
                   f"background: {INK} !important; color: #fff !important; border-radius: 999px !important;")
    icon = asset_uri("Icon.png")
    icon_rule = (f"content: ''; position: absolute; top: -34px; right: -36px; width: 245px; height: 223px; z-index: 0; "
                 f"background: url('{icon}') center / contain no-repeat; opacity: .5; pointer-events: none;" if icon else "content: none;")
    return f"""
<style>
:root {{ --teal:{TEAL}; --mint:{MINT}; --orange:{ORANGE}; --sky:{SKY}; --ink:{INK}; }}

/* ---------- page chrome ---------- */
html, :root {{ color-scheme: light; }}
.stApp {{ background: var(--sky); color: var(--ink); }}
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp h5, .stApp h6 {{ color: var(--ink) !important; }}
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li, [data-testid="stMarkdownContainer"] strong,
[data-testid="stMarkdownContainer"] em, [data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label,
[data-testid="stForm"] label, [data-testid="stText"], [data-testid="stRadio"] label p {{ color: var(--ink) !important; }}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{ color: rgba(17,17,17,.72) !important; }}
[data-testid="stMarkdownContainer"] a {{ color: #1c7f77 !important; }}
header[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stAppDeployButton"], [data-testid="stMainMenu"], [data-testid="stDecoration"], footer {{ display: none !important; }}
[data-testid="stToolbar"] {{ background: transparent !important; }}
/* The button that re-opens a collapsed side panel: always visible, in the brand colours */
[data-testid="stExpandSidebarButton"] {{ background: var(--mint) !important; border-radius: 999px !important; color: var(--ink) !important; }}
[data-testid="stExpandSidebarButton"] *, [data-testid="stSidebarCollapseButton"] * {{ color: var(--ink) !important; fill: var(--ink) !important; }}
[data-testid="stHeaderActionElements"] {{ display: none !important; }}      /* the little link icon beside headings */
[data-testid="stMainBlockContainer"], .block-container {{ padding: 3.4rem 5rem 5rem 3rem !important; max-width: 100% !important; }}

/* ---------- headings ---------- */
h1 {{ font-weight: 400 !important; font-size: clamp(2rem, 3.3vw, 3.4rem) !important; letter-spacing: -0.01em; padding: 0 0 .4rem 0 !important; }}
h2, h3 {{ font-weight: 500 !important; }}
.ss-accent {{ color: var(--teal) !important; }}

/* ---------- corner icon: top-right, 50% opacity, cropped like the design, scrolls away with the page ---------- */
[data-testid="stMainBlockContainer"] {{ position: relative; }}
[data-testid="stMainBlockContainer"]::before {{ {icon_rule} }}

/* ---------- rules ---------- */
hr.ss-rule {{ border: 0; border-top: 3px solid var(--ink); margin: .9rem 0; opacity: 1; }}
hr.ss-rule-thin {{ border: 0; border-top: 2px solid var(--ink); margin: 1.1rem 0 1.4rem 0; opacity: 1; }}

/* ---------- avatar ---------- */
.ss-avatar {{ border-radius: 50%; border: 2px solid var(--ink); background: #fff; overflow: hidden; display: flex;
              align-items: center; justify-content: center; margin: 0 auto; }}
.ss-avatar img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
.ss-avatar span {{ color: var(--teal); font-weight: 500; line-height: 1; }}

/* ---------- sidebar ---------- */
section[data-testid="stSidebar"] {{ border-right: 0; }}
section[data-testid="stSidebar"][aria-expanded="true"] {{ width: 300px !important; min-width: 300px !important; }}
[data-testid="stSidebarHeader"] {{ position: absolute; top: .2rem; right: .2rem; height: auto; padding: 0; z-index: 5; }}
[data-testid="stSidebarUserContent"] {{ padding-top: 1.1rem; }}
[data-testid="stSidebarContent"] {{ padding: 0 .4rem; }}
.ss-side-logo img {{ width: 100%; max-width: 250px; display: block; margin: 0 auto; }}
.ss-side-name {{ text-align: center; font-size: 1.35rem; line-height: 1.25; margin-top: .7rem; color: var(--ink) !important; }}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {{ border-radius: .8rem; padding: .55rem .7rem; margin: .35rem 0 .55rem 0; color: var(--ink); }}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p {{ font-size: 1.3rem; color: var(--ink); }}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover {{ background: rgba(50,173,163,.28); }}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] {{ background: rgba(50,173,163,.62); }}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p, [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] p {{ font-weight: 400 !important; }}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {{ font-size: 1.35rem; color: var(--ink) !important; }}
[data-testid="stSidebar"] [data-testid="stSelectbox"] [role="group"] {{ background: var(--teal) !important; border: 0 !important; border-radius: 1.1rem !important; min-height: 4rem; }}
[data-testid="stSidebar"] [data-testid="stSelectbox"] input {{ font-size: 1.6rem !important; color: var(--ink) !important; -webkit-text-fill-color: var(--ink) !important; }}
[data-testid="stSidebar"] [data-testid="stSelectbox"] svg {{ fill: var(--ink) !important; }}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {{ justify-content: center !important; text-align: center; gap: 0 !important; padding-left: .7rem !important; padding-right: .7rem !important; }}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] > *:has([data-testid="stIconEmoji"]), [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] > *:has([data-testid="stIconMaterial"]),
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] [data-testid="stIconEmoji"], [data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] [data-testid="stIconMaterial"] {{ display: none !important; }}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] > div {{ flex: 1 1 auto; width: 100%; margin: 0 !important; padding: 0 !important; justify-content: center; text-align: center; }}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p {{ width: 100%; margin: 0 !important; padding: 0 !important; text-align: center !important; }}

/* ---------- buttons ---------- */
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button, [data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-secondaryFormSubmit"] {{
    background: var(--mint); color: var(--ink); border: 0; border-radius: 999px; padding: .5rem 1.4rem; font-weight: 500; font-size: 1.05rem; }}
.stButton > button:hover, .stFormSubmitButton > button:hover, .stDownloadButton > button:hover {{ background: var(--teal); color: var(--ink); }}
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"] {{ background: var(--teal) !important; color: #fff !important; border: 0 !important; border-radius: 999px !important; }}

/* ---------- inputs, tabs, expanders, alerts ---------- */
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] {{ border-radius: .8rem !important; }}
.stTabs [data-baseweb="tab-list"] {{ gap: .4rem; border-bottom: 2px solid var(--mint); }}
.stTabs [data-baseweb="tab"] {{ font-size: 1.05rem; color: var(--ink); }}
.stTabs [aria-selected="true"] {{ color: var(--teal) !important; font-weight: 600; }}
.stTabs [data-baseweb="tab-highlight"] {{ background: var(--teal) !important; }}
[data-testid="stExpander"] details {{ background: rgba(255,255,255,.7) !important; border: 1.5px solid var(--mint) !important; border-radius: 1rem !important; color: var(--ink) !important; }}
[data-testid="stExpander"] summary {{ background: transparent !important; color: var(--ink) !important; }}
[data-testid="stExpander"] summary:hover {{ background: rgba(139,213,207,.35) !important; }}
[data-testid="stExpander"] summary p, [data-testid="stExpander"] summary span, [data-testid="stExpander"] details p,
[data-testid="stExpander"] details li, [data-testid="stExpander"] details strong, [data-testid="stExpander"] details label {{ color: var(--ink) !important; }}
[data-testid="stExpander"] details [data-testid="stCaptionContainer"] p {{ color: rgba(17,17,17,.72) !important; }}
[data-testid="stForm"] {{ background: rgba(255,255,255,.55); border: 1.5px solid var(--mint); border-radius: 1.1rem; }}
[data-testid="stAlert"] {{ border-radius: 1rem !important; background: rgba(255,255,255,.75) !important; border: 1.5px solid var(--mint) !important; color: var(--ink) !important; }}
[data-testid="stAlert"] p, [data-testid="stAlert"] li, [data-testid="stAlert"] strong {{ color: var(--ink) !important; }}
/* the "Analysing your finances..." message: a soft mint pill instead of a black box */
[data-testid="stSpinner"] {{ background: rgba(255,255,255,.8) !important; border: 1.5px solid var(--mint) !important; border-radius: 999px !important;
    padding: .45rem 1.2rem !important; width: fit-content; color: var(--ink) !important; box-shadow: none !important; }}
[data-testid="stSpinner"] *, [data-testid="stSpinner"] p {{ color: var(--ink) !important; background: transparent !important; }}
[data-testid="stSpinner"] i, [data-testid="stSpinner"] svg {{ border-top-color: var(--teal) !important; border-color: var(--mint) !important; stroke: var(--teal) !important; }}
[data-testid="stVerticalBlockBorderWrapper"] {{ border-radius: 1.1rem; }}
[data-testid="stMetric"] {{ background: rgba(255,255,255,.55); border-radius: 1rem; padding: .6rem 1rem; }}

/* ---------- stats row, score, bars (dashboard) ---------- */
.ss-stat-label {{ font-size: clamp(1.05rem, 1.7vw, 1.55rem); color: var(--ink) !important; line-height: 1.2; }}
.ss-stat-value {{ font-size: clamp(1.9rem, 3.3vw, 3.3rem); color: var(--ink) !important; line-height: 1.15; font-weight: 400; }}
.ss-score-label {{ font-size: clamp(1rem, 1.5vw, 1.4rem); color: var(--ink) !important; white-space: nowrap; }}
.ss-score-value {{ font-size: clamp(2rem, 3.5vw, 3.4rem); color: var(--ink) !important; line-height: 1.1; margin: .1rem 0 .5rem 0; white-space: nowrap; }}
.ss-grade {{ display: inline-block; font-size: .95rem; background: var(--mint); color: var(--ink) !important; border-radius: 999px; padding: .1rem .7rem; margin-bottom: .4rem; }}
.ss-bar {{ height: 18px; border-radius: 999px; background: var(--teal); overflow: hidden; }}
.ss-bar-fill {{ height: 100%; background: var(--orange); border-radius: 999px; }}
.ss-bar-empty {{ background: repeating-linear-gradient(45deg, rgba(50,173,163,.35), rgba(50,173,163,.35) 8px, rgba(50,173,163,.2) 8px, rgba(50,173,163,.2) 16px); }}
.ss-bar-row {{ margin: 0 0 1.15rem 0; }}
.ss-bar-head {{ display: flex; justify-content: space-between; align-items: baseline; gap: 1rem; margin-bottom: .25rem; font-size: 1.1rem; color: var(--ink) !important; }}
.ss-bar-meta {{ font-size: .9rem; color: rgba(17,17,17,.7) !important; white-space: nowrap; }}
.ss-risk-label {{ font-size: 1.05rem; margin-top: .9rem; color: var(--ink) !important; }}
.ss-risk-value {{ font-size: 1.15rem; color: var(--ink) !important; line-height: 1.3; }}
.st-key-score_left {{ border-right: 3px solid var(--ink); padding-right: 1.4rem; align-self: flex-start; }}
.st-key-score_right {{ padding-left: .6rem; }}

/* ---------- landing pages ---------- */
.ss-hero {{ text-align: center; font-size: clamp(2rem, 3.6vw, 3.8rem); font-weight: 400; margin: 0; line-height: 1.15; color: var(--ink) !important; }}
.ss-underline {{ width: 96px; height: 3px; background: var(--mint); margin: 1.4rem auto 1.8rem auto; border-radius: 2px; }}
.ss-landing-logo {{ position: fixed; top: 16px; left: 22px; z-index: 2; }}
.ss-landing-logo img {{ width: clamp(220px, 24vw, 340px); display: block; }}
.st-key-google_login, .st-key-command, .st-key-dev_login {{ display: flex; flex-direction: column; align-items: center; }}
.st-key-google_login button {{ width: 266px; height: 60px; min-height: 60px; padding: 0 !important; border: 0 !important;
    font-size: 0 !important; {google_rule} }}
.st-key-google_login button:hover {{ filter: brightness(1.15); background-color: transparent; }}
.st-key-google_login button p {{ font-size: 0 !important; }}
.st-key-command [data-testid="stPageLink-NavLink"] {{ background: var(--teal); border-radius: 999px; padding: .75rem 2.3rem; justify-content: center; }}
.st-key-command [data-testid="stPageLink-NavLink"]:hover {{ background: var(--mint); }}
.st-key-command [data-testid="stPageLink-NavLink"] p {{ font-size: 1.3rem; color: var(--ink); }}
.ss-dev-note {{ text-align: center; font-size: .85rem; color: rgba(17,17,17,.7) !important; margin-top: 2.2rem; }}
.ss-setup-help {{ max-width: 46rem; margin: 0 auto; text-align: left; font-size: .95rem; }}

/* ---------- small screens ---------- */
@media (max-width: 700px) {{
  [data-testid="stMainBlockContainer"], .block-container {{ padding: 3.2rem 1.1rem 4rem 1.1rem !important; }}
  [data-testid="stMainBlockContainer"]::before {{ width: 150px; height: 136px; top: -20px; right: -22px; }}
  .ss-landing-logo img {{ width: 200px; }}
  .st-key-score_left {{ border-right: 0; padding-right: 0; border-bottom: 3px solid var(--ink); padding-bottom: 1rem; margin-bottom: 1rem; }}
  .st-key-google_login button {{ width: 240px; height: 54px; min-height: 54px; }}
}}
</style>
"""


def inject() -> None:
    """Apply the SalaryStrat look to the current run. Call once, near the top of the entry point."""
    st.markdown(_css(), unsafe_allow_html=True)


def hide_sidebar() -> None:
    """Landing pages have no side panel."""
    st.markdown("""<style>
[data-testid="stSidebar"], [data-testid="stExpandSidebarButton"] { display: none !important; }
</style>""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------- HTML bits
def esc(text) -> str:
    return html.escape(str(text if text is not None else ""))


def logo_img(extra_class: str = "") -> str:
    uri = asset_uri("Logo.png")
    if uri:
        return f'<img class="{extra_class}" src="{uri}" alt="SalaryStrat">'
    return (f'<div class="{extra_class}" style="font-size:2rem;color:{INK}">Salary'
            f'<b style="color:{TEAL}">Strat</b></div>')


def first_last(name: str | None, email: str | None = None) -> tuple[str, str]:
    """('Sam', 'Lee') from 'Sam Lee'; falls back to the part of the email before the @."""
    parts = (name or "").split()
    if not parts:
        return ((email or "there").split("@")[0].title(), "")
    return parts[0], " ".join(parts[1:])


def avatar(url: str | None, name: str | None, size: int) -> str:
    """Round profile picture, or a letter on white when there isn't one."""
    first = (name or "?").strip()[:1].upper() or "?"
    if url:
        inner = f'<img src="{esc(url)}" alt="" referrerpolicy="no-referrer">'
    else:
        inner = f'<span style="font-size:{int(size * .45)}px">{esc(first)}</span>'
    return f'<div class="ss-avatar" style="width:{size}px;height:{size}px">{inner}</div>'


def bar(percent: float, label: str, meta: str = "", empty: bool = False) -> str:
    pct = max(0.0, min(100.0, percent))
    track = "ss-bar ss-bar-empty" if empty else "ss-bar"
    fill = "" if empty else f'<div class="ss-bar-fill" style="width:{pct:.1f}%"></div>'
    return (f'<div class="ss-bar-row"><div class="ss-bar-head"><span>{esc(label)}</span>'
            f'<span class="ss-bar-meta">{esc(meta)}</span></div><div class="{track}">{fill}</div></div>')


def plain_bar(percent: float) -> str:
    return (f'<div class="ss-bar" style="margin:.35rem 0 .8rem 0"><div class="ss-bar-fill" '
            f'style="width:{max(0.0, min(100.0, percent)):.1f}%"></div></div>')


def stat(label: str, value: str) -> str:
    return f'<div class="ss-stat-label">{esc(label)}</div><div class="ss-stat-value">{esc(value)}</div>'

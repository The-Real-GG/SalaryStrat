"""Charts in the SalaryStrat style (Altair, with Streamlit's own theming switched off so colours can never change)."""
import altair as alt
import pandas as pd

from frontend import theme

SCORE_MIN, SCORE_MAX = 0, 100
GRADE_LINES = [60, 75, 90]          # where "Fair", "Good" and "Excellent" begin


def score_history_chart(frame: pd.DataFrame, guides: bool = True) -> alt.Chart:
    """
    frame needs columns `created_at` (ISO timestamps) and `composite_score`.
    The vertical axis is locked to 0-100 and cannot be zoomed or panned. Only the horizontal (time) axis can be
    zoomed and dragged, in addition to the range slider on the page.
    """
    y_scale = alt.Scale(domain=[SCORE_MIN, SCORE_MAX], clamp=True, nice=False)
    x_axis = alt.Axis(format="%b %d, %-I:%M %p", labelAngle=-25, labelOverlap="greedy")
    y_axis = alt.Axis(values=[0, 20, 40, 60, 80, 100], title="Score")

    zoom_time_only = alt.selection_interval(bind="scales", encodings=["x"])
    line = (alt.Chart(frame)
            .mark_line(color=theme.ORANGE, strokeWidth=3, point=alt.OverlayMarkDef(color=theme.ORANGE, size=80, filled=True))
            .encode(x=alt.X("created_at:T", title=None, axis=x_axis),
                    y=alt.Y("composite_score:Q", scale=y_scale, axis=y_axis),
                    tooltip=[alt.Tooltip("created_at:T", title="When", format="%b %d, %-I:%M %p"),
                             alt.Tooltip("composite_score:Q", title="Score", format=".1f")])
            .add_params(zoom_time_only))
    guide_rules = (alt.Chart(pd.DataFrame({"y": GRADE_LINES}))
              .mark_rule(color=theme.MINT, strokeDash=[5, 5], strokeWidth=1.5)
              .encode(y=alt.Y("y:Q", scale=y_scale)))
    chart = ((guide_rules + line) if guides else line).properties(height=300)
    return (chart
            .configure(background="transparent", font="DM Sans")
            .configure_view(stroke=None)
            .configure_axis(labelColor=theme.INK, titleColor=theme.INK, domainColor=theme.INK, tickColor=theme.INK,
                            gridColor=theme.MINT, gridOpacity=0.55, labelFontSize=12, titleFontSize=13))

def kelly_sensitivity_chart(rows: list[dict], current: float | None) -> alt.Chart:
    """Suggested stock share (0-100%) against the expected stock return assumed. A dashed line marks the current share."""
    frame = pd.DataFrame({"ret": [r["expected_return"] for r in rows], "share": [r["suggested"] for r in rows]})
    y_scale = alt.Scale(domain=[0, 1], clamp=True, nice=False)
    line = (alt.Chart(frame)
            .mark_line(color=theme.ORANGE, strokeWidth=3, point=alt.OverlayMarkDef(color=theme.ORANGE, size=80, filled=True))
            .encode(x=alt.X("ret:Q", title="Expected stock return you assume", axis=alt.Axis(format=".1%", values=list(frame["ret"]))),
                    y=alt.Y("share:Q", scale=y_scale, title="Suggested stock share", axis=alt.Axis(format="%", values=[0, .25, .5, .75, 1])),
                    tooltip=[alt.Tooltip("ret:Q", title="Expected return", format=".2%"),
                             alt.Tooltip("share:Q", title="Suggested share", format=".0%")]))
    chart = line
    if current is not None:
        rule = (alt.Chart(pd.DataFrame({"y": [current]})).mark_rule(color=theme.MINT, strokeDash=[5, 5], strokeWidth=2)
                .encode(y=alt.Y("y:Q", scale=y_scale)))
        chart = rule + line
    return (chart.properties(height=260)
            .configure(background="transparent", font="DM Sans")
            .configure_view(stroke=None)
            .configure_axis(labelColor=theme.INK, titleColor=theme.INK, domainColor=theme.INK, tickColor=theme.INK,
                            gridColor=theme.MINT, gridOpacity=0.55, labelFontSize=12, titleFontSize=13))

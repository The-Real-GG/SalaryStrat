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


_AXIS = dict(labelColor=theme.INK, titleColor=theme.INK, domainColor=theme.INK, tickColor=theme.INK,
             gridColor=theme.MINT, gridOpacity=0.55, labelFontSize=12, titleFontSize=13)


def _finish(chart: alt.Chart, height: int) -> alt.Chart:
    return (chart.properties(height=height).configure(background="transparent", font="DM Sans")
            .configure_view(stroke=None).configure_axis(**_AXIS)
            .configure_legend(labelColor=theme.INK, titleColor=theme.INK, orient="bottom"))


def forecast_fan_chart(table: dict, reference: list[float], retirement_age: int, picked_age: int | None = None,
                       zoom: bool = False) -> alt.Chart:
    """Net worth by age: a light band for the middle 80% of outcomes (10th-90th percentile), a darker band for the middle
    50% (25th-75th), the median line, and a dashed line for 'no ups and downs'.

    Move the mouse over the chart: a dotted vertical line follows it and a box beside the line gives the age and the
    good / 75th / median / 25th / poor numbers (the only pop-up). Click: the line and box stay where they are until the next
    click, which goes back to following the mouse. All of this runs in the browser (Vega-Lite selections), no rerun.
    The orange line marks the age picked with the slider below the chart (not drawn while it equals the retirement age,
    so the page looks the same as before at its default). `table` is monte_carlo.percentile_table()."""
    ages = table["ages"]
    top = max(max(table[75]), max(reference)) * 1.25 if zoom else None     # zoom: keep the typical range readable, clip the far tail
    frame = pd.DataFrame({"age": ages, "p10": table[10], "p25": table[25], "p50": table[50], "p75": table[75], "p90": table[90],
                          "flat": reference})
    x = alt.X("age:Q", title="Your age", scale=alt.Scale(domain=[ages[0], ages[-1]], nice=False),
              axis=alt.Axis(tickMinStep=5, format="d"))
    y_axis = alt.Axis(format="$~s", title="Net worth")
    y_scale = alt.Scale(domain=[min(0, min(table[10])), top], clamp=True, nice=False) if zoom else alt.Scale(zero=False)
    wide = alt.Chart(frame).mark_area(color=theme.MINT, opacity=0.35).encode(x=x, y=alt.Y("p10:Q", axis=y_axis, scale=y_scale), y2="p90:Q")
    mid = alt.Chart(frame).mark_area(color=theme.TEAL, opacity=0.45).encode(x=x, y=alt.Y("p25:Q", scale=y_scale), y2="p75:Q")
    median = alt.Chart(frame).mark_line(color=theme.ORANGE, strokeWidth=3).encode(x=x, y=alt.Y("p50:Q", scale=y_scale))
    flat = alt.Chart(frame).mark_line(color=theme.INK, strokeDash=[4, 4], strokeWidth=1.5, opacity=0.7).encode(x=x, y=alt.Y("flat:Q", scale=y_scale))
    layers = wide + mid + flat + median
    if picked_age is not None and picked_age != retirement_age:
        layers = layers + alt.Chart(pd.DataFrame({"a": [picked_age]})).mark_rule(color=theme.ORANGE, strokeWidth=2).encode(x="a:Q")

    # --- hover line + one pop-up box, locked by a click -------------------------------------------------------------
    hover = alt.selection_point(name="fc_hover", fields=["age"], nearest=True, on="mouseover", clear="mouseout", empty=False)
    lock = alt.selection_point(name="fc_lock", fields=["age"], nearest=True, on="click[length(data('fc_lock_store')) == 0]",
                               clear="click[length(data('fc_lock_store')) > 0]", toggle=False, empty=False)
    # the locked age if there is one, otherwise the hovered age (checked on the stores, so a lock hides the hover for every row)
    shown = ("(length(data('fc_lock_store')) > 0 && vlSelectionTest('fc_lock_store', datum)) || "
             "(length(data('fc_lock_store')) == 0 && length(data('fc_hover_store')) > 0 && vlSelectionTest('fc_hover_store', datum))")
    catcher = (alt.Chart(frame).mark_point(opacity=0, size=400)
               .encode(x=x, y=alt.Y("p50:Q", scale=y_scale), tooltip=alt.value(None)).add_params(hover, lock))
    rule = (alt.Chart(frame).mark_rule(color=theme.INK, strokeWidth=1.5, strokeDash=[2, 3]).encode(x=x).transform_filter(shown))
    rows = [("Age", None), ("Good case (90th)", "p90"), ("75th", "p75"), ("Typical (median)", "p50"), ("25th", "p25"), ("Poor case (10th)", "p10")]
    middle = (ages[0] + ages[-1]) / 2
    box_w, line_h, pad = 218, 19, 9
    parts = [rule]
    for side, sign, test in (("right", 1, f"datum.age <= {middle}"), ("left", -1, f"datum.age > {middle}")):
        base = alt.Chart(frame).transform_filter(shown).transform_filter(test)
        x0, x1 = (12, 12 + box_w) if sign > 0 else (-12 - box_w, -12)
        parts.append(base.mark_rect(color="white", opacity=0.94, stroke=theme.INK, strokeWidth=1, cornerRadius=6,
                                    xOffset=x0, x2Offset=x1).encode(x=x, x2="age:Q", y=alt.value(8), y2=alt.value(8 + pad * 2 + line_h * len(rows))))
        for k, (label, col) in enumerate(rows):
            expr = "'Age ' + datum.age" if col is None else f"'{label}   ' + format(datum.{col}, '$,.0f')"
            parts.append(base.transform_calculate(line=expr)
                         .mark_text(align="left", baseline="middle", fontSize=12.5, font="sans-serif", color=theme.INK, fontWeight="bold" if col is None else "normal",
                                    dx=x0 + pad)
                         .encode(x=x, y=alt.value(8 + pad + line_h * (k + 0.5)), text="line:N"))
    for part in parts:
        layers = layers + part
    return _finish(layers + catcher, 360)


def forecast_histogram(bars: list[dict], marker: float | None = None) -> alt.Chart:
    """How many futures end where: bars of the share of simulated futures in each net-worth range at one age."""
    frame = pd.DataFrame({"low": [b["low"] for b in bars], "high": [b["high"] for b in bars], "share": [b["share"] for b in bars]})
    bar = (alt.Chart(frame).mark_bar(color=theme.TEAL, opacity=0.85)
           .encode(x=alt.X("low:Q", bin="binned", title="Net worth at this age", axis=alt.Axis(format="$~s")), x2="high:Q",
                   y=alt.Y("share:Q", title="Share of futures", axis=alt.Axis(format="%")),
                   tooltip=[alt.Tooltip("low:Q", title="From", format="$,.0f"), alt.Tooltip("high:Q", title="To", format="$,.0f"),
                            alt.Tooltip("share:Q", title="Share of futures", format=".1%")]))
    chart = bar
    if marker is not None:
        chart = bar + alt.Chart(pd.DataFrame({"m": [marker]})).mark_rule(color=theme.ORANGE, strokeWidth=2.5).encode(x="m:Q")
    return _finish(chart, 240)

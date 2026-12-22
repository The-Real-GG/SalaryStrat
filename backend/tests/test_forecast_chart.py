"""The forecast fan chart's hover line, locked pop-up and the absence of the old retirement line and extra tooltips."""
import json

from frontend import charts

AGES = list(range(30, 96))
TABLE = {"ages": AGES, **{q: [float(q * (a - 20)) for a in AGES] for q in (10, 25, 50, 75, 90)}}
REF = [float(50 * (a - 20)) for a in AGES]


def spec(**kw):
    return charts.forecast_fan_chart(TABLE, REF, 65, **kw).to_dict()


def test_two_selections_hover_and_click_lock():
    d = spec()
    found = list(d.get("params", [])) + [p for layer in d["layer"] for p in layer.get("params", [])]
    params = {p["name"]: p for p in found}
    assert set(params) == {"fc_hover", "fc_lock"}
    assert params["fc_hover"]["select"]["on"] == "mouseover" and params["fc_hover"]["select"]["clear"] == "mouseout"
    assert "length(data('fc_lock_store')) == 0" in params["fc_lock"]["select"]["on"]      # click locks only when nothing is locked
    assert "length(data('fc_lock_store')) > 0" in params["fc_lock"]["select"]["clear"]    # click unlocks only when something is locked


def test_the_only_popup_is_the_custom_box_and_it_has_every_percentile_and_the_age():
    text = json.dumps(spec())
    assert '"tooltip": {"value": null}' in text and '"tooltip": [' not in text and '"tooltip": {"field"' not in text
    for label in ("Good case (90th)", "75th", "Typical (median)", "25th", "Poor case (10th)", "'Age '"):
        assert label in text


def test_no_retirement_line_but_the_picked_age_line_remains():
    def rule_colors(d):
        return [(layer["mark"]["color"], layer["mark"].get("strokeDash")) for layer in d["layer"]
                if isinstance(layer.get("mark"), dict) and layer["mark"].get("type") == "rule"]
    same = spec()
    assert not any(c == charts.theme.ORANGE for c, _ in rule_colors(same))        # picked age equals retirement: nothing extra
    assert any(c == charts.theme.ORANGE for c, _ in rule_colors(spec(picked_age=50)))

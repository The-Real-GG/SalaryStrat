"""
Simple editable tables for the Portfolio page.

* The table only edits and removes existing rows (no row-select gutter, no "+" bar): every fixed-choice field
  is a dropdown with a friendly label, and a "Remove" tick-box deletes a row on Save.
* New rows are added through a small form above the table, where every field has the right kind of input.
"""
import math
from dataclasses import dataclass

import pandas as pd
import streamlit as st


@dataclass(frozen=True)
class Col:
    name: str                              # database column
    label: str                             # heading shown to the user
    kind: str                              # text | select | money | percent | int | bool | date
    options: tuple | None = None           # for select: ((stored value, label shown), ...)
    help: str | None = None
    optional: bool = False                 # int/date fields that may be left empty
    default: float | str | bool | None = None


def pretty(value) -> str:
    return str(value).replace("_", " ").strip().capitalize()


def _options_for(col: Col, items) -> dict:
    """Choice list for a dropdown, plus any value already stored that isn't on the list (never hide real data)."""
    options = dict(col.options)
    for item in items:
        current = getattr(item, col.name, None)
        if current not in (None, "") and current not in options:
            options[current] = pretty(current)
    return options


def _config(col: Col, items):
    cc = st.column_config
    if col.kind == "text":
        return cc.TextColumn(col.label, help=col.help)
    if col.kind == "select":
        opts = _options_for(col, items)
        return cc.SelectboxColumn(col.label, options=list(opts), format_func=lambda v: opts.get(v, pretty(v)),
                                  help=col.help, required=True)
    if col.kind == "money":
        return cc.NumberColumn(col.label, min_value=0.0, step=0.01, format="dollar", help=col.help)
    if col.kind == "percent":
        return cc.NumberColumn(col.label, min_value=0.0, step=0.01, format="%.2f%%", help=col.help)
    if col.kind == "int":
        return cc.NumberColumn(col.label, min_value=0, step=1, format="%d", help=col.help)
    if col.kind == "bool":
        return cc.CheckboxColumn(col.label, help=col.help, default=False)
    if col.kind == "date":
        return cc.DateColumn(col.label, help=col.help)
    raise ValueError(col.kind)


# ------------------------------------------------------------------------- table <-> rows
def to_frame(items, cols: list[Col]) -> pd.DataFrame:
    """Database objects -> table (percentages shown as 0-100, plus a Remove column)."""
    records = []
    for item in items:
        record = {"id": item.id}
        for c in cols:
            value = getattr(item, c.name)
            record[c.name] = value * 100 if (c.kind == "percent" and value is not None) else value
        record["_remove"] = False
        records.append(record)
    df = pd.DataFrame(records, columns=["id"] + [c.name for c in cols] + ["_remove"])
    df["id"] = df["id"].astype("float64")
    df["_remove"] = df["_remove"].fillna(False).astype(bool)
    for c in cols:
        if c.kind in ("money", "percent", "int"):
            df[c.name] = df[c.name].astype("float64")
        elif c.kind == "bool":
            df[c.name] = df[c.name].fillna(False).astype(bool)
        elif c.kind == "date":
            df[c.name] = pd.to_datetime(df[c.name])
        else:
            df[c.name] = df[c.name].astype("object")
    return df


def from_frame(df: pd.DataFrame, cols: list[Col]) -> list[dict]:
    """Edited table -> rows in database units; rows ticked "Remove" are left out (so Save deletes them)."""
    rows = df.to_dict("records")
    percent = [c.name for c in cols if c.kind == "percent"]
    kept = []
    for row in rows:
        if row.pop("_remove", False):
            continue
        for name in percent:
            value = row.get(name)
            if value is not None and not (isinstance(value, float) and math.isnan(value)):
                row[name] = round(float(value) / 100.0, 6)
        kept.append(row)
    return kept


def editor(items, cols: list[Col], *, key: str) -> list[dict]:
    """Show the editable table (call inside a st.form); returns the rows to keep, in database units."""
    df = to_frame(items, cols)
    config = {"id": None, "_remove": st.column_config.CheckboxColumn("Remove", help="Tick to delete this row when you press Save.", default=False)}
    config.update({c.name: _config(c, items) for c in cols})
    edited = st.data_editor(df, column_config=config, num_rows="fixed", hide_index=True, width="stretch", key=key)
    return from_frame(edited, cols)


# ------------------------------------------------------------------------------ add form
def add_form(cols: list[Col], *, key: str, title: str, button: str = "Add") -> dict | None:
    """A form to add one new row; returns the values (database units) when submitted, else None."""
    with st.expander(f"\u2795 {title}"):
        with st.form(key, clear_on_submit=True):
            grid = st.columns(3)
            values: dict = {}
            for i, c in enumerate(cols):
                box, wkey = grid[i % 3], f"{key}_{c.name}"
                if c.kind == "text":
                    values[c.name] = box.text_input(c.label, help=c.help, key=wkey) or None
                elif c.kind == "select":
                    opts = dict(c.options)
                    values[c.name] = box.selectbox(c.label, list(opts), format_func=opts.get, help=c.help, key=wkey)
                elif c.kind == "money":
                    values[c.name] = box.number_input(c.label, min_value=0.0, step=50.0, value=0.0, format="%.2f", help=c.help, key=wkey)
                elif c.kind == "percent":
                    values[c.name] = box.number_input(c.label, min_value=0.0, step=0.1, value=float(c.default or 0.0), format="%.2f", help=c.help, key=wkey) / 100.0
                elif c.kind == "int":
                    raw = box.number_input(c.label, min_value=0, step=1, value=int(c.default or 0), help=c.help, key=wkey)
                    values[c.name] = None if (c.optional and raw == 0) else int(raw)
                elif c.kind == "bool":
                    values[c.name] = box.checkbox(c.label, value=bool(c.default), help=c.help, key=wkey)
                elif c.kind == "date":
                    values[c.name] = box.date_input(c.label, value=None, help=c.help, key=wkey)
            submitted = st.form_submit_button(button, type="primary")
    return {k: v for k, v in values.items() if v is not None} if submitted else None
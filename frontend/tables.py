"""Editable tables (st.data_editor) for the account/debt/policy lists, converted to and from database rows."""
import math
from dataclasses import dataclass

import pandas as pd
import streamlit as st


@dataclass(frozen=True)
class Col:
    name: str                      # database column
    label: str                     # heading shown to the user
    kind: str                      # text | select | money | percent | int | bool | date
    options: tuple | None = None
    help: str | None = None


def _config(col: Col):
    cc = st.column_config
    if col.kind == "text":
        return cc.TextColumn(col.label, help=col.help)
    if col.kind == "select":
        return cc.SelectboxColumn(col.label, options=list(col.options), help=col.help)
    if col.kind == "money":
        return cc.NumberColumn(col.label, min_value=0.0, step=0.01, format="$%.2f", help=col.help)
    if col.kind == "percent":
        return cc.NumberColumn(col.label, min_value=0.0, step=0.01, format="%.2f%%", help=col.help)
    if col.kind == "int":
        return cc.NumberColumn(col.label, min_value=0, step=1, format="%d", help=col.help)
    if col.kind == "bool":
        return cc.CheckboxColumn(col.label, help=col.help, default=False)
    if col.kind == "date":
        return cc.DateColumn(col.label, help=col.help)
    raise ValueError(col.kind)


def to_frame(items, cols: list[Col]) -> pd.DataFrame:
    """Database objects -> table (percentages shown as 0-100)."""
    records = []
    for item in items:
        record = {"id": item.id}
        for c in cols:
            value = getattr(item, c.name)
            record[c.name] = value * 100 if (c.kind == "percent" and value is not None) else value
        records.append(record)
    df = pd.DataFrame(records, columns=["id"] + [c.name for c in cols])
    df["id"] = df["id"].astype("float64")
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
    """Edited table -> list of rows in database units (percent columns divided back to fractions)."""
    rows = df.to_dict("records")
    percent = [c.name for c in cols if c.kind == "percent"]
    for row in rows:
        for name in percent:
            value = row.get(name)
            if value is not None and not (isinstance(value, float) and math.isnan(value)):
                row[name] = round(float(value) / 100.0, 6)
    return rows


def editor(items, cols: list[Col], *, key: str) -> list[dict]:
    """Show an editable table of `items`; returns the edited rows (call inside a st.form)."""
    df = to_frame(items, cols)
    config = {"id": None}                                   # hidden but kept in the returned data
    config.update({c.name: _config(c) for c in cols})
    edited = st.data_editor(df, column_config=config, num_rows="dynamic", hide_index=True,
                            width="stretch", key=key)
    return from_frame(edited, cols)

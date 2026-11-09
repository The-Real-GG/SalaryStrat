"""
Saving whole tables at once.

Streamlit's st.data_editor hands back the ENTIRE edited table (existing rows, changed rows, new
rows; deleted rows are simply absent). `sync_items` / `sync_holdings` compare that table with the
database and apply the difference, all-or-nothing: if any row is invalid nothing is saved and every
problem is reported by row number so the UI can show them together.

Each table needs an "id" column (hidden in the UI). Rows without an id are new.
"""
import math
from dataclasses import dataclass, field

from sqlalchemy import Numeric
from sqlalchemy.orm import Session

from backend.app.repositories import portfolio_repository as pr
from backend.app.repositories.errors import RepositoryError, ValidationError
from backend.app.repositories.validation import clean_fields


@dataclass
class SyncResult:
    added: int = 0
    updated: int = 0
    deleted: int = 0

    @property
    def changed(self) -> bool:
        return bool(self.added or self.updated or self.deleted)

    def message(self) -> str:
        if not self.changed:
            return "No changes to save."
        parts = [f"{n} {label}" for n, label in ((self.added, "added"), (self.updated, "updated"),
                                                  (self.deleted, "deleted")) if n]
        return "Saved: " + ", ".join(parts) + "."


class SyncError(RepositoryError):
    """Some rows were invalid; nothing was saved. `errors` = [{"row": 1-based number, "message": ...}]."""

    def __init__(self, errors: list[dict]):
        self.errors = errors
        super().__init__("; ".join(f"Row {e['row']}: {e['message']}" for e in errors))


def _plain(value):
    """pandas/numpy cell -> plain Python (NaN/NaT/None -> None)."""
    if value is None:
        return None
    if hasattr(value, "item") and not isinstance(value, (str, bytes)):
        try:
            value = value.item()
        except (ValueError, AttributeError):
            pass
    if isinstance(value, float) and math.isnan(value):
        return None
    try:                                   # pandas NaT / NA compare unequal to themselves
        if value != value:
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(value, str) and not value.strip():
        return None
    return value


def normalise_rows(rows) -> list[dict]:
    """Accepts a list of dicts or anything with .to_dict('records') (a DataFrame)."""
    if hasattr(rows, "to_dict"):
        rows = rows.to_dict("records")
    return [{str(k): _plain(v) for k, v in dict(r).items()} for r in rows]


def _is_blank(fields: dict) -> bool:
    return all(v is None or v is False for v in fields.values())


def _values_equal(a, b) -> bool:
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return math.isclose(float(a), float(b), abs_tol=0.005)
    return a == b


def _prepare(model, fields: dict, existing: bool) -> dict:
    """Blank cells: new rows take the column default; edited rows reset numbers to 0, text must be filled."""
    out = {}
    columns = model.__table__.columns
    for key, value in fields.items():
        if value is None and key in columns and not columns[key].nullable:
            if existing and isinstance(columns[key].type, Numeric):
                out[key] = 0
            elif existing:
                out[key] = None            # text/required: let validation say "<field> is required"
            continue                       # new row: leave out so the default applies
        out[key] = value
    return out


def _sync(model, existing_rows: list, rows, add_fn, update_fn, delete_fn, partial_adds: bool = False) -> SyncResult:
    rows = normalise_rows(rows)
    by_id = {obj.id: obj for obj in existing_rows}
    result, errors, seen = SyncResult(), [], set()

    for number, row in enumerate(rows, start=1):
        row_id = row.pop("id", None)
        if row_id is not None:
            row_id = int(row_id)
        if row_id is None and _is_blank(row):
            continue                                       # an empty row the user added but never filled in
        try:
            if row_id is None:
                add_fn(**_prepare(model, row, existing=False))
                result.added += 1
            else:
                if row_id not in by_id:
                    raise ValidationError("This row no longer exists. Reload the page and try again.")
                seen.add(row_id)
                fields = _prepare(model, row, existing=True)
                cleaned = clean_fields(model, fields)
                obj = by_id[row_id]
                if all(_values_equal(getattr(obj, k), v) for k, v in cleaned.items()):
                    continue
                update_fn(row_id, **fields)
                result.updated += 1
        except ValidationError as exc:
            errors.append({"row": number, "message": str(exc)})

    if errors:
        raise SyncError(errors)
    for row_id in set(by_id) - seen:
        delete_fn(row_id)
        result.deleted += 1
    return result


def _atomic(db: Session, fn) -> SyncResult:
    """Run `fn` inside a savepoint so a failure leaves the database exactly as it was."""
    with db.begin_nested():
        return fn()


def sync_items(db: Session, user_id: int, portfolio_id: int, kind: str, rows) -> SyncResult:
    """Make the database's `kind` rows (e.g. "debt") match the edited table `rows`."""
    model = pr._model_for(kind)
    existing = pr.list_items(db, user_id, portfolio_id, kind)

    def run():
        return _sync(model, existing, rows,
                     add_fn=lambda **f: pr.add_item(db, user_id, portfolio_id, kind, **f),
                     update_fn=lambda rid, **f: pr.update_item(db, user_id, kind, rid, **f),
                     delete_fn=lambda rid: pr.delete_item(db, user_id, kind, rid))
    return _atomic(db, run)


def sync_holdings(db: Session, user_id: int, account_id: int, rows) -> SyncResult:
    """Make the holdings of one investment account match the edited table `rows`."""
    from backend.app.models.portfolio import InvestmentHolding
    existing = pr.list_holdings(db, user_id, account_id)       # also proves the account is yours

    def run():
        return _sync(InvestmentHolding, existing, rows,
                     add_fn=lambda **f: pr.add_holding(db, user_id, account_id, **f),
                     update_fn=lambda rid, **f: pr.update_holding(db, user_id, rid, **f),
                     delete_fn=lambda rid: pr.delete_holding(db, user_id, rid))
    return _atomic(db, run)

"""
Link storage hub (Step 8): the user's own bookmarks to the sites where their accounts live.

Safety rules (a saved link is shown as a clickable address, so it must never be a script):
  * only http and https addresses are accepted; "javascript:", "data:", "file:" and the like are refused;
  * an address typed without a scheme gets https:// in front;
  * credentials inside the address (https://user:pass@site) are refused so passwords are never stored;
  * the app never fetches a saved address; the browser opens it in a new tab.
"""
from dataclasses import dataclass
from urllib.parse import urlsplit

from sqlalchemy.orm import Session

from backend.app.models import choices as C
from backend.app.repositories import link_repository as repo
from backend.app.repositories.errors import ValidationError

CATEGORY_LABELS = dict(C.LINK_CATEGORY_CHOICES)
MAX_URL = 2048


def normalize_url(text) -> str:
    """Return a safe http(s) address, or raise ValidationError with a message the user can act on."""
    if not isinstance(text, str) or not text.strip():
        raise ValidationError("Enter the web address of the site.")
    raw = text.strip()
    if any(ch.isspace() or ord(ch) < 32 for ch in raw):
        raise ValidationError("A web address can't contain spaces.")
    if len(raw) > MAX_URL:
        raise ValidationError("That web address is too long.")
    head = raw.split("/", 1)[0]
    if "://" not in raw and ":" in head and not head.rsplit(":", 1)[1].isdigit():
        raise ValidationError("Only web addresses starting with http:// or https:// can be saved.")   # javascript:, data:, mailto:
    if "://" not in raw:
        raw = "https://" + raw
    parts = urlsplit(raw)
    if parts.scheme.lower() not in ("http", "https"):
        raise ValidationError("Only web addresses starting with http:// or https:// can be saved.")
    if not parts.hostname or "." not in parts.hostname:
        raise ValidationError("That doesn't look like a web address (example: https://www.fidelity.com).")
    if parts.username or parts.password:
        raise ValidationError("Remove the username or password from the address. SalaryStrat never stores logins.")
    return raw


@dataclass(frozen=True)
class LinkView:
    id: int
    name: str
    url: str
    category: str
    notes: str

    @property
    def category_label(self) -> str:
        return CATEGORY_LABELS.get(self.category, "Other")

    @property
    def host(self) -> str:
        return (urlsplit(self.url).hostname or "").removeprefix("www.")


def _view(row) -> LinkView:
    return LinkView(row.id, row.name, row.url, row.category, row.notes or "")


def list_links(db: Session, user_id: int) -> list[LinkView]:
    return [_view(r) for r in repo.list_links(db, user_id)]


def add_link(db: Session, user_id: int, *, name: str, url: str, category: str = "other", notes: str = "") -> LinkView:
    return _view(repo.add_link(db, user_id, name=name, url=normalize_url(url), category=category, notes=notes or None))


def update_link(db: Session, user_id: int, link_id: int, **fields) -> LinkView:
    if "url" in fields:
        fields["url"] = normalize_url(fields["url"])
    if "notes" in fields and not fields["notes"]:
        fields["notes"] = None
    return _view(repo.update_link(db, user_id, link_id, **fields))


def delete_link(db: Session, user_id: int, link_id: int) -> None:
    repo.delete_link(db, user_id, link_id)


def by_category(links: list[LinkView]) -> dict[str, list[LinkView]]:
    out: dict[str, list[LinkView]] = {}
    for link in links:
        out.setdefault(link.category, []).append(link)
    return out

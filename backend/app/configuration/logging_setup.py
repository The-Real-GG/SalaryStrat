"""One-time logging setup (Step 15). On Streamlit Community Cloud, anything written to the log shows up under
'Manage app' -> logs. Rules: never log passwords, secrets, tokens, e-mail addresses or what a person typed to the assistant."""
import logging
import os
import re

_DONE = False
_SECRET_URL = re.compile(r"(postgres(?:ql)?(?:\+\w+)?://[^:/\s]+:)[^@\s]+@")


class _Redact(logging.Filter):
    """Belt and braces: if a database URL ever reaches a log line, hide its password."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            msg = record.getMessage()
        except Exception:
            return True
        if "://" in msg:
            record.msg, record.args = _SECRET_URL.sub(r"\1***@", msg), ()
        return True


def configure() -> None:
    global _DONE
    if _DONE:
        return
    _DONE = True
    level = getattr(logging, str(os.environ.get("LOG_LEVEL", "INFO")).upper(), logging.INFO)
    root = logging.getLogger()
    if not root.handlers:
        logging.basicConfig(level=level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    root.setLevel(level)
    for handler in root.handlers:
        handler.addFilter(_Redact())
    logging.getLogger("alembic").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)     # never echo SQL (it can contain values)

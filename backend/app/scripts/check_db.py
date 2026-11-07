"""
Diagnose database configuration:   python -m backend.app.scripts.check_db
Prints where DATABASE_URL came from (never the password) and tests the connection.
"""
from backend.app.configuration import config
from backend.app.configuration.database import check_connection

print("Project root     :", config.PROJECT_ROOT)
print(".env             :", config.DOTENV_STATUS)
print("secrets.toml     :", config.SECRETS_FILE, "(exists)" if config.SECRETS_FILE.exists() else "(missing)")
print("Database setting :", config.describe_database())
ok, message = check_connection()
print("Connection       :", "OK" if ok else "FAILED")
if not ok:
    print("Details          :", message.splitlines()[0][:300])
raise SystemExit(0 if ok else 1)

"""Alembic environment: uses the app's own engine/config so migrations hit the same database."""
from logging.config import fileConfig

from alembic import context

import backend.app.models  # noqa: F401  (registers all tables on Base.metadata)
from backend.app.configuration.config import DATABASE_URL, require_real_database
from backend.app.configuration.database import Base, engine

require_real_database()   # refuse to silently migrate the local SQLite fallback

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(url=DATABASE_URL, target_metadata=target_metadata, literal_binds=True,
                      dialect_opts={"paramstyle": "named"}, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata,
                          compare_type=True, render_as_batch=connection.dialect.name == "sqlite")
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

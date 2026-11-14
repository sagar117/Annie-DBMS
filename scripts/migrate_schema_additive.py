"""Bring an existing SQLite database up to the current core model shape.

This migration is intentionally additive: it creates missing tables and adds
missing columns, but never drops, renames, or rewrites existing data.
"""
from datetime import datetime
from pathlib import Path
import shutil

from dotenv import load_dotenv
from sqlalchemy import inspect, text

load_dotenv()

from app import models  # noqa: E402,F401 - registers core tables
from app import models_user  # noqa: E402,F401 - registers users table
from app.db import Base, engine  # noqa: E402


def quote(name: str) -> str:
    return engine.dialect.identifier_preparer.quote(name)


if engine.dialect.name != "sqlite":
    raise SystemExit("This additive migration currently supports SQLite only")

database_path = Path(engine.url.database or "")
if not database_path.is_absolute():
    database_path = Path.cwd() / database_path
database_path = database_path.resolve()

if database_path.exists():
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = database_path.with_name(f"{database_path.name}.backup-{timestamp}")
    shutil.copy2(database_path, backup_path)
    print(f"Backup created: {backup_path}")

# SQLAlchemy can safely create tables that do not exist. It does not alter
# existing tables, so missing columns are handled below.
Base.metadata.create_all(bind=engine)

added = []
with engine.begin() as connection:
    inspector = inspect(connection)
    existing_tables = set(inspector.get_table_names())

    for table in Base.metadata.sorted_tables:
        if table.name not in existing_tables:
            continue
        existing_columns = {
            column["name"] for column in inspector.get_columns(table.name)
        }
        for column in table.columns:
            if column.name in existing_columns:
                continue

            # SQLite cannot add a required column to a populated table unless
            # it has a SQL literal default. Adding it nullable is compatible
            # with ORM reads and preserves all existing rows.
            column_type = column.type.compile(dialect=engine.dialect)
            statement = (
                f"ALTER TABLE {quote(table.name)} "
                f"ADD COLUMN {quote(column.name)} {column_type}"
            )
            connection.execute(text(statement))
            added.append(f"{table.name}.{column.name}")
            print(f"Added {table.name}.{column.name} ({column_type})")

if added:
    print(f"Schema updated: {len(added)} column(s) added")
else:
    print("Schema already matches the current core models")

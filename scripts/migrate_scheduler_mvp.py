"""Add MVP scheduler columns to an existing Annie database."""
from sqlalchemy import inspect, text
from app.db import engine

COLUMNS = {
    "timezone": "VARCHAR NOT NULL DEFAULT 'UTC'",
    "days_of_week": "VARCHAR NOT NULL DEFAULT '1,2,3,4,5'",
    "local_time": "VARCHAR NOT NULL DEFAULT '09:00'",
    "agent": "VARCHAR NOT NULL DEFAULT 'annie_RPM'",
    "patient_scope": "VARCHAR NOT NULL DEFAULT 'all'",
    "call_spacing_seconds": "INTEGER NOT NULL DEFAULT 30",
    "temporal_schedule_id": "VARCHAR",
    "updated_at": "DATETIME",
}

with engine.begin() as connection:
    tables = inspect(connection).get_table_names()
    if "scheduler_setting" not in tables:
        from app import models
        models.SchedulerSetting.__table__.create(connection)
    else:
        existing = {column["name"] for column in inspect(connection).get_columns("scheduler_setting")}
        for name, definition in COLUMNS.items():
            if name not in existing:
                connection.execute(text(f"ALTER TABLE scheduler_setting ADD COLUMN {name} {definition}"))
print("Scheduler schema is ready")

Annie Backend (refactor) - Full Complete Zip

Files included:
- app/: FastAPI app with APIs and services
- prompts/: prompt files
- requirements.txt

Quick run:
1. set env OPENAI_API_KEY and DEEPGRAM_API_KEY and TWILIO_ACCOUNT_SID/TWILIO_AUTH_TOKEN/TWILIO_FROM_NUMBER
2. pip install -r requirements.txt
3. uvicorn app.main:app --reload --host 0.0.0.0 --port 5000

Note: If you already have an existing annie.db, run:
  sqlite3 ./annie.db "ALTER TABLE calls ADD COLUMN twilio_call_sid TEXT;" 
# Annie Backend

## Temporal scheduler (MVP)

Run the database migration once:

```bash
python -m scripts.migrate_scheduler_mvp
```

For an older SQLite database, run the additive core-schema migration instead.
It creates a timestamped backup and adds all missing core tables and columns:

```bash
python -m scripts.migrate_schema_additive
```

For local development, start Temporal, the API, and the worker in separate terminals:

```bash
temporal server start-dev
uvicorn app.main:app --reload --port 8001
python -m app.temporal.worker
```

Temporal configuration defaults to `localhost:7233`, namespace `default`, and task
queue `annie-scheduler`. Override these with `TEMPORAL_ADDRESS`,
`TEMPORAL_NAMESPACE`, and `TEMPORAL_TASK_QUEUE`.

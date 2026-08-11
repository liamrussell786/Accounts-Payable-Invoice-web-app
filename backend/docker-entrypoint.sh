#!/bin/bash
set -e

echo "Waiting for database..."
python - <<'PYEOF'
import time
import sys

from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError

from app.config import settings

engine = create_engine(settings.database_url, future=True)

for attempt in range(30):
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("Database is ready.")
        break
    except OperationalError:
        print(f"Database not ready yet (attempt {attempt + 1}/30), retrying...")
        time.sleep(2)
else:
    print("Database never became ready.", file=sys.stderr)
    sys.exit(1)
PYEOF

echo "Running migrations..."
python -m alembic upgrade head

echo "Seeding config data..."
python -m app.seed

echo "Starting server..."
exec python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

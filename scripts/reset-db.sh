#!/usr/bin/env bash
set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

echo "Resetting local SQLite database..."
rm -f data/cardio.db data/cardio.db-wal data/cardio.db-shm

mkdir -p data/documents data/exports

cd backend
. .venv/bin/activate
python -c "from app.models.db import Base; from app.database import engine; Base.metadata.drop_all(bind=engine); Base.metadata.create_all(bind=engine)"

echo "Database reset and schema created successfully!"

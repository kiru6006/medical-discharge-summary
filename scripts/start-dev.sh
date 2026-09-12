#!/usr/bin/env bash
set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

mkdir -p data/documents data/exports

echo "=================================================="
echo " Starting Cardio Discharge Summary Agent (Dev)    "
echo "=================================================="

# Check Python environment
if [ ! -d "backend/.venv" ]; then
    echo "Python venv not found. Running install first..."
    make install
fi

# Run DB migration / schema check
echo "Checking database schema..."
(cd backend && . .venv/bin/activate && python -c "from app.models.db import Base; from app.database import engine; Base.metadata.create_all(bind=engine)")

# Trap INT/TERM to kill all background child processes
cleanup() {
    echo ""
    echo "Stopping dev servers..."
    kill $(jobs -p) 2>/dev/null || true
    exit 0
}
trap cleanup SIGINT SIGTERM EXIT

# Start backend
echo "Starting FastAPI Backend on http://localhost:8000..."
(cd backend && . .venv/bin/activate && uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload) &
BACKEND_PID=$!

# Start frontend
echo "Starting Vite Frontend on http://localhost:5173..."
(cd frontend && npm run dev -- --host 127.0.0.1 --port 5173) &
FRONTEND_PID=$!

echo ""
echo "Cardio Discharge Agent is running!"
echo "  Frontend: http://localhost:5173"
echo "  Backend:  http://localhost:8000/api/v1/health"
echo "  Swagger:  http://localhost:8000/docs"
echo "=================================================="
echo "Press Ctrl+C to stop."

wait

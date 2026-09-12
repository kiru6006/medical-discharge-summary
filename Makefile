.PHONY: dev backend frontend install migrate reset-db seed clean test build eval

# Start both backend and frontend concurrently for local development
dev:
	@chmod +x scripts/start-dev.sh
	@./scripts/start-dev.sh

# Run FastAPI backend only (:8000)
backend:
	@cd backend && . .venv/bin/activate && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Run Vite frontend only (:5173)
frontend:
	@cd frontend && npm run dev

# Install dependencies for both backend and frontend
install:
	@echo "Setting up Python virtual environment & dependencies..."
	@cd backend && python3 -m venv .venv && . .venv/bin/activate && pip install --upgrade pip && pip install -r requirements.txt
	@echo "Installing frontend node modules..."
	@cd frontend && npm install
	@mkdir -p data/documents data/exports

# Run database migrations
migrate:
	@cd backend && . .venv/bin/activate && alembic upgrade head

# Seed realistic cardiology demo data
seed:
	@cd backend && . .venv/bin/activate && python -m app.seed

# Reset database from scratch
reset-db:
	@chmod +x scripts/reset-db.sh
	@./scripts/reset-db.sh
	@make seed

# Build production bundle (React build -> backend/static)
build:
	@chmod +x scripts/build-prod.sh
	@./scripts/build-prod.sh

# Run test suite
test:
	@cd backend && . .venv/bin/activate && pytest

# Run clinical LangGraph evaluator
eval:
	@cd backend && . .venv/bin/activate && python ../eval/run_eval.py

# Clean temporary artifacts
clean:
	@find . -type d -name "__pycache__" -exec rm -rf {} +
	@find . -type d -name ".pytest_cache" -exec rm -rf {} +
	@find . -type d -name ".ruff_cache" -exec rm -rf {} +

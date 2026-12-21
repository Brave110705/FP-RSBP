#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

echo "[1/3] Starting Neo4j via Docker Compose..."
docker compose -f neo4j/docker-compose.yml up -d

echo "[2/3] Starting FastAPI backend on http://localhost:8000 ..."
if [ ! -d "backend/.venv" ]; then
  python3 -m venv backend/.venv
  backend/.venv/bin/pip install -r backend/requirements.txt
fi
(cd backend && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000) &
BACK_PID=$!

echo "[3/3] Starting React frontend on http://localhost:5173 ..."
if [ ! -d "frontend/node_modules" ]; then
  (cd frontend && npm install)
fi
(cd frontend && npm run dev -- --port 5173) &
FRONT_PID=$!

trap 'kill "$BACK_PID" "$FRONT_PID" 2>/dev/null || true' EXIT
echo "App ready at http://localhost:5173 (API: http://localhost:8000/docs)"
wait

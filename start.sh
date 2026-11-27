#!/usr/bin/env bash
set -euo pipefail

python backend/init_db.py

echo "Starting FastAPI backend on http://127.0.0.1:8000 ..."
python -m uvicorn backend.api.app:app --reload --port 8000 &
BACKEND_PID=$!

trap 'kill $BACKEND_PID 2>/dev/null || true' EXIT

echo "Starting React frontend on http://localhost:5173 ..."
cd frontend
npm run dev

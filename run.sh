#!/bin/bash
# Starts the backend (FastAPI) and frontend (static file server) for local development.
# Usage: bash run.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$SCRIPT_DIR/Prototype/backend"
FRONTEND_DIR="$SCRIPT_DIR/Prototype/frontend"
VENV="$BACKEND_DIR/venv/bin/activate"
FRONTEND_PORT=8080
BACKEND_PORT=8000

# ── Checks ─────────────────────────────────────────────────────────────────────
if [ ! -f "$VENV" ]; then
    echo "ERROR: venv not found at $VENV"
    echo "       Run: python3 -m venv $BACKEND_DIR/venv && source $VENV && pip install -r $BACKEND_DIR/requirements.txt"
    exit 1
fi

if [ ! -f "$BACKEND_DIR/.env" ]; then
    echo "ERROR: .env not found at $BACKEND_DIR/.env"
    echo "       Create it with DATABASE_URL and JWT_SECRET set."
    exit 1
fi

# ── Backend ────────────────────────────────────────────────────────────────────
echo "Starting backend on http://localhost:$BACKEND_PORT ..."
source "$VENV"
cd "$BACKEND_DIR"
uvicorn app.main:app --host 0.0.0.0 --port $BACKEND_PORT --reload &
BACKEND_PID=$!

# ── Frontend ───────────────────────────────────────────────────────────────────
echo "Starting frontend on http://localhost:$FRONTEND_PORT ..."
cd "$FRONTEND_DIR"
python3 -m http.server $FRONTEND_PORT &
FRONTEND_PID=$!

echo ""
echo "  Backend  → http://localhost:$BACKEND_PORT"
echo "  Frontend → http://localhost:$FRONTEND_PORT/index_v2.html"
echo "  API docs → http://localhost:$BACKEND_PORT/docs"
echo ""
echo "Press Ctrl+C to stop both servers."

# ── Shutdown ───────────────────────────────────────────────────────────────────
trap "echo ''; echo 'Stopping...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" SIGINT SIGTERM

wait

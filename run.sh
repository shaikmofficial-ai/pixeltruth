#!/usr/bin/env bash
# PixelTruth combined start script for Replit (and any single-command host).
#
# 1. Installs backend (pip) and frontend (npm) dependencies if missing.
# 2. Builds the React frontend into static files.
# 3. Starts FastAPI/uvicorn on 0.0.0.0:$PORT, which also serves the built
#    frontend (see backend/app/main.py), so Replit's webview only needs to
#    point at a single port.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

echo "==> Installing backend dependencies..."
python3 -m pip install --quiet --upgrade pip
python3 -m pip install --quiet -r "$BACKEND_DIR/requirements.txt"

echo "==> Installing frontend dependencies..."
if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
  (cd "$FRONTEND_DIR" && npm install)
fi

echo "==> Building frontend..."
(cd "$FRONTEND_DIR" && npm run build)

echo "==> Starting PixelTruth backend on 0.0.0.0:${PORT:-8000}..."
cd "$BACKEND_DIR"
export PORT="${PORT:-8000}"
export HOST="0.0.0.0"
python3 -m app.main

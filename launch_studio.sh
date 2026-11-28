#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
PY_CMD="python3"
[ -x ".venv/bin/python" ] && PY_CMD=".venv/bin/python"
echo "Starting Abaqus Agent Studio v3.0 at http://127.0.0.1:8000/studio ..."
(sleep 2 && (open "http://127.0.0.1:8000/studio" 2>/dev/null || xdg-open "http://127.0.0.1:8000/studio" 2>/dev/null || true)) &
exec "$PY_CMD" server.py

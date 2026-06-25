#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
PORT="${MOSAIC_STUDIO_PORT:-8765}"

if command -v lsof >/dev/null 2>&1; then
  while lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; do
    PORT="$((PORT + 1))"
  done
fi

URL="http://127.0.0.1:$PORT"

echo "Starting LEGO Mosaic Studio..."
echo "Project: $PROJECT_ROOT"
echo "URL: $URL"
echo
echo "This window is running the private local server."
echo "Closing this window will stop the app."
echo

cd "$PROJECT_ROOT"

(
  sleep 2
  open "$URL"
) &

exec env MOSAIC_STUDIO_PORT="$PORT" uv run python lego-toolbox/mosaics/serve.py

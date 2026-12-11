#!/usr/bin/env bash
# Run from the project root in an activated Python environment.
set -euo pipefail
export JWT_SECRET="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export DB_PATH="$(mktemp)"
api=""
ui=""
cleanup() {
  if [[ -n "$api" ]]; then kill "$api" 2>/dev/null || true; fi
  if [[ -n "$ui" ]]; then kill "$ui" 2>/dev/null || true; fi
  rm -f "$DB_PATH"
}
trap cleanup EXIT
(cd backend && python manage.py --seed)
(cd backend && exec python -m uvicorn app:create_app --factory) &
api=$!
(cd frontend && exec node_modules/.bin/vite --strictPort) &
ui=$!
for attempt in {1..60}; do
  kill -0 "$api" "$ui"
  if curl -fs http://127.0.0.1:5173/ >/dev/null && curl -fs http://127.0.0.1:8000/openapi.json >/dev/null; then break; fi
  sleep 0.25
done
kill -0 "$api" "$ui"
python tests/browser.py

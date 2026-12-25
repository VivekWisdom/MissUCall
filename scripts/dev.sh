#!/bin/sh
# Runs the API, the voice worker and the web app together. Ctrl+C stops all three.
cd "$(dirname "$0")/.." || exit 1
trap 'trap - INT TERM EXIT; kill 0' INT TERM EXIT
(cd backend && exec uv run uvicorn missucall.api.app:app --port 8000 --no-access-log) &
(cd backend && exec uv run python -m missucall.worker dev --no-reload --log-level info) &
(cd web && exec pnpm dev --port 3000) &
wait

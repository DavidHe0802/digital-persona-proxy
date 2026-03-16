#!/usr/bin/env bash
# Run the Google Workspace proxy API on port 8081.
set -e
cd "$(dirname "$0")/.."
VENV=".venv"
if [[ ! -d "$VENV" ]]; then
  echo "Creating venv at .venv..."
  python3 -m venv .venv
  source .venv/bin/activate
  pip install -r requirements.txt
else
  source .venv/bin/activate
  pip install -q -r requirements.txt
fi
echo "Starting proxy on http://127.0.0.1:8081 (use X-API-KEY header)"
uvicorn main:app --reload --host 0.0.0.0 --port 8081

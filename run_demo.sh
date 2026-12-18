#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [[ ! -d .venv ]]; then
  python3 -m venv .venv
fi

# shellcheck disable=SC1091
source .venv/bin/activate

python -m pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build

export EXTRACTION_MODE=local
echo "Open http://127.0.0.1:8000"
exec python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

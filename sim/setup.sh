#!/usr/bin/env bash
# One-time setup: creates mvp-standard/.venv and installs everything the simulation needs.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
command -v python3 >/dev/null || { echo "python3 is required (https://www.python.org/downloads/)"; exit 1; }
[ -d "$ROOT/.venv" ] || python3 -m venv "$ROOT/.venv"
"$ROOT/.venv/bin/pip" install --quiet --upgrade pip
"$ROOT/.venv/bin/pip" install --quiet -r "$ROOT/sim/requirements.txt"
echo "Setup complete. Try:  sim/run.sh --scenario a --mode stub"
echo "Live API mode also needs:  export ANTHROPIC_API_KEY=...   (CLI mode needs no key)"

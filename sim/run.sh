#!/usr/bin/env bash
# Runs the simulation with the project's virtualenv (sets it up first if missing). Args are passed to run.py.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
[ -x "$ROOT/.venv/bin/python" ] || "$ROOT/sim/setup.sh"
exec "$ROOT/.venv/bin/python" "$ROOT/sim/run.py" "$@"

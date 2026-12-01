#!/usr/bin/env bash
# Run every check CI runs, locally. Usage: scripts/check_all.sh
set -euo pipefail
cd "$(dirname "$0")/.."

PY=${PY:-.venv/bin}
echo "== backend lint";      "$PY/ruff" check backend && "$PY/black" --check -q backend
echo "== backend types";     "$PY/mypy"
echo "== backend tests";     "$PY/pytest" --cov --cov-report=term --cov-fail-under=80
echo "== bandit";            "$PY/bandit" -q -c pyproject.toml -r backend
echo "== pip-audit";         "$PY/pip-audit" -r requirements.txt --strict

cd frontend
echo "== frontend lint";     npm run -s lint && npm run -s format:check
echo "== frontend types";    npm run -s typecheck
echo "== frontend tests";    npm test --silent
echo "== npm audit";         npm audit --audit-level=high
echo "== build";             npm run -s build
echo "ALL CHECKS PASSED"

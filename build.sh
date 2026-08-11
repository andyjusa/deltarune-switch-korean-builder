#!/usr/bin/env bash
set -euo pipefail

repo_dir="$(cd "$(dirname "$0")" && pwd)"
cd "$repo_dir"

if command -v uv >/dev/null 2>&1; then
  exec uv run python builder.py "$@"
fi

exec python3 builder.py "$@"

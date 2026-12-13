#!/usr/bin/env bash

set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${repo_root}"

uv sync --locked
uv lock --check
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest

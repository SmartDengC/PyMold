#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [[ ! -x ".venv/bin/uvicorn" ]]; then
  echo "未找到 .venv 虚拟环境，请先安装依赖："
  echo "  uv venv --python 3.12 .venv && uv pip install -e '.[dev]'"
  exit 1
fi

PORT="${PORT:-8000}"

# 未显式指定 DATABASE_URL 且不存在 .env 时，默认使用本地 SQLite 演示库
if [[ -z "${DATABASE_URL:-}" && ! -f ".env" ]]; then
  export DATABASE_URL="sqlite+aiosqlite:///./pymold_demo.db"
  echo "使用默认 SQLite 演示库: ${DATABASE_URL}"
fi

exec .venv/bin/uvicorn pymold.app:app --reload --port "${PORT}" "$@"

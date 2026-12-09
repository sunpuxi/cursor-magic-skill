#!/bin/bash
# Cursor Magic Studio — Mac 一键启动脚本（双击即可打开网页工作台）
set -e

cd "$(dirname "$0")"

echo "=========================================="
echo "  ✨ 正在启动 Cursor Magic Studio..."
echo "=========================================="
echo ""

if command -v uv >/dev/null 2>&1; then
  echo "✅ 检测到 uv，正在启动本地工作台（浏览器将自动打开）..."
  exec uv run scripts/studio_server.py
fi

PYTHON_BIN=""
if command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON_BIN="python"
fi

if [ -z "$PYTHON_BIN" ]; then
  echo "❌ 未检测到 Python 3 或 uv。"
  echo "👉 请先安装 Python 3（https://www.python.org/downloads/）或运行："
  echo "   curl -LsSf https://astral.sh/uv/install.sh | sh"
  echo ""
  read -r -p "按回车键退出..."
  exit 1
fi

if ! "$PYTHON_BIN" -c "import PIL" >/dev/null 2>&1; then
  if [ ! -d ".venv" ]; then
    echo "📦 首次运行，正在创建本地虚拟环境并安装 Pillow（只需一次）..."
    "$PYTHON_BIN" -m venv .venv
  fi
  if ! .venv/bin/python -c "import PIL" >/dev/null 2>&1; then
    .venv/bin/pip install --quiet pillow
  fi
  PYTHON_BIN=".venv/bin/python"
fi

echo "✅ 启动成功！浏览器将自动打开工作台（关闭此窗口即可停止服务）"
exec "$PYTHON_BIN" scripts/studio_server.py

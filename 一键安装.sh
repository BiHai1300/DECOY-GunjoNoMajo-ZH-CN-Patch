#!/usr/bin/env bash
# DECOY 群青の魔女 简体中文化补丁（Linux / Steam Proton / Lutris）
set -euo pipefail
cd "$(dirname "$0")"

PY="${PYTHON:-python3}"
if ! command -v "$PY" >/dev/null 2>&1; then
    echo "[错误] 没有找到 $PY，请先安装 Python 3.10 或更高版本。" >&2
    exit 1
fi

if [ ! -f data/MiSans-Regular.ttf ]; then
    echo "首次使用，需要先获取 MiSans 字体…"
    "$PY" tools/fetch_font.py
fi

exec "$PY" patcher_gui.py "$@"

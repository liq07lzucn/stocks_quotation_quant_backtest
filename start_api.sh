#!/bin/bash
cd "$(dirname "$0")" || exit

# 杀端口进程（如果需要）
if [ "$1" = "--kill" ]; then
  echo "停止端口5000上的旧进程..."
  lsof -ti:5000 | xargs -r kill -9 2> /dev/null
  sleep 1
fi

PYTHONPATH="$(pwd)"
export PYTHONPATH

export FLASK_DEBUG=false

.venv/bin/python run_api.py

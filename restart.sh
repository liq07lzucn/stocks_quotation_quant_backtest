#!/bin/bash

# 股票行情管理系统 - 一键重启脚本
# Usage: ./restart.sh [--clean]

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "🦞 龙虾 41 号重启股票行情管理系统..."

./stop.sh "$@"
sleep 2
./start.sh

echo ""
echo "✅ 重启完成！"

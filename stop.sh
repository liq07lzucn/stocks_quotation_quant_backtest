#!/bin/bash

# 股票行情管理系统 - 一键停止脚本
# Usage: ./stop.sh [--clean]

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

CLEAN=false
if [ "$1" = "--clean" ]; then
  CLEAN=true
fi

echo "🦞 龙虾 41 号停止股票行情管理系统..."

if [ "$CLEAN" = true ]; then
  echo "🧹 清理模式：同时删除数据卷..."
  docker-compose down -v
  echo "⚠️  警告：所有数据库数据已删除！"
else
  echo "🛑 正常停止..."
  docker-compose down
fi

echo ""
echo "✅ 停止完成！"

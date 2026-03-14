#!/bin/bash

# 股票行情管理系统 - 一键启动脚本
# Usage: ./start.sh [dev|prod]

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

ENV_FILE=".env"
if [ ! -f "$ENV_FILE" ]; then
  echo "⚠️  .env 文件不存在，使用默认配置..."
  if [ -f ".env.example" ]; then
    cp .env.example .env
    echo "✅  已从 .env.example 创建 .env"
  fi
fi

# 加载环境变量
if [ -f "$ENV_FILE" ]; then
  export $(grep -v '^#' "$ENV_FILE" | xargs)
fi

MODE=${1:-dev}

echo "🦞 龙虾 41 号启动股票行情管理系统..."
echo "📊 模式：$MODE"
echo ""

if [ "$MODE" = "prod" ]; then
  echo "🚀 生产模式启动..."
  docker-compose up -d
else
  echo "🔧 开发模式启动..."
  docker-compose up
fi

echo ""
echo "✅ 启动完成！"
echo ""
echo "📈 服务访问地址:"
echo "   前端：http://localhost:5173"
echo "   后端：http://localhost:8000"
echo "   MongoDB: localhost:27017"
echo ""
echo "📋 查看日志：docker-compose logs -f"
echo "🛑 停止服务：./stop.sh"

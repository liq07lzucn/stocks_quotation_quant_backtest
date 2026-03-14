#!/bin/bash

# 股票行情管理系统 - 智能一键启动脚本
# Usage: ./start.sh [--full|--host-mongo]

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "🦞 龙虾 41 号智能启动中..."
echo ""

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

# 检测部署模式
DEPLOY_MODE=""
COMPOSE_FILE=""

# 检查命令行参数
if [ "$1" = "--full" ]; then
  echo "📦 强制使用完整模式（包含 MongoDB 容器）"
  DEPLOY_MODE="full"
  COMPOSE_FILE="docker-compose.full.yml"
elif [ "$1" = "--host-mongo" ]; then
  echo "📦 强制使用精简模式（使用宿主机 MongoDB）"
  DEPLOY_MODE="host-mongo"
  COMPOSE_FILE="docker-compose.host-mongo.yml"
else
  # 自动检测
  echo "🔍 自动检测环境..."

  # 检查 MongoDB 是否可用
  if mongosh --eval "db.adminCommand('ping')" --quiet &> /dev/null 2>&1 \
    || mongo --eval "db.adminCommand('ping')" --quiet &> /dev/null 2>&1 \
    || nc -z localhost 27017 2> /dev/null; then
    echo "✅ 检测到宿主机 MongoDB"
    DEPLOY_MODE="host-mongo"
    COMPOSE_FILE="docker-compose.host-mongo.yml"
  else
    echo "⚠️  未检测到宿主机 MongoDB"
    DEPLOY_MODE="full"
    COMPOSE_FILE="docker-compose.full.yml"
  fi
fi

echo ""
echo "📊 部署模式：$DEPLOY_MODE"
echo "📄 配置文件：$COMPOSE_FILE"
echo ""

# 检查 Docker Compose 命令
if command -v docker-compose &> /dev/null; then
  COMPOSE_CMD="docker-compose"
elif docker compose version &> /dev/null; then
  COMPOSE_CMD="docker compose"
else
  echo "❌ Docker Compose 不可用"
  exit 1
fi

# 检查 Docker 权限并启动
echo "🚀 启动服务..."
if docker ps &> /dev/null; then
  $COMPOSE_CMD -f "$COMPOSE_FILE" up -d
else
  echo "⚠️  需要 sudo 权限..."
  sudo $COMPOSE_CMD -f "$COMPOSE_FILE" up -d
fi

echo ""
echo "✅ 启动完成！"
echo ""
echo "📈 服务访问地址:"
echo "   前端：http://localhost:5173"
echo "   后端：http://localhost:8000"
echo "   API 文档：http://localhost:8000/docs"
if [ "$DEPLOY_MODE" = "full" ]; then
  echo "   MongoDB: localhost:27017 (容器)"
else
  echo "   MongoDB: localhost:27017 (宿主机)"
fi
echo ""
echo "📋 查看日志：sudo $COMPOSE_CMD -f $COMPOSE_FILE logs -f"
echo "🛑 停止服务：./stop.sh"

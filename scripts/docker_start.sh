#!/bin/bash
# Docker Compose 启动脚本
set -e

echo "🐳 Docker Compose 启动..."
echo "================================"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
DEPLOY_DIR="$PROJECT_ROOT/deploy"

cd "$DEPLOY_DIR"

# 检查 Docker
if ! command -v docker &> /dev/null; then
  echo "❌ Docker 未安装"
  exit 1
fi

if ! command -v docker-compose &> /dev/null; then
  echo "❌ Docker Compose 未安装"
  exit 1
fi

echo "✅ Docker: $(docker --version)"
echo "✅ Docker Compose: $(docker-compose --version)"

# 选择配置文件
if [ -f "docker-compose.full.yml" ]; then
  COMPOSE_FILE="docker-compose.full.yml"
  echo "📦 使用完整部署配置（包含 MongoDB）"
elif [ -f "docker-compose.yml" ]; then
  COMPOSE_FILE="docker-compose.yml"
  echo "📦 使用标准部署配置"
elif [ -f "docker-compose.host-mongo.yml" ]; then
  COMPOSE_FILE="docker-compose.host-mongo.yml"
  echo "📦 使用主机 MongoDB 配置"
else
  echo "❌ 未找到 docker-compose 配置文件"
  exit 1
fi

# 检查 .env 文件
if [ ! -f ".env" ]; then
  echo "⚠️  .env 文件不存在"
  if [ -f "../.env.example" ]; then
    echo "📝 创建示例配置..."
    cp ../.env.example .env
  else
    echo "❌ 请创建 .env 文件"
    exit 1
  fi
fi

# 构建镜像
echo ""
echo "🔨 构建镜像..."
docker-compose -f "$COMPOSE_FILE" build

# 启动服务
echo ""
echo "🚀 启动服务..."
docker-compose -f "$COMPOSE_FILE" up -d

# 查看状态
echo ""
echo "📊 容器状态:"
docker-compose -f "$COMPOSE_FILE" ps

# 等待服务启动
echo ""
echo "⏳ 等待服务启动..."
sleep 5

# 健康检查
echo ""
echo "🏥 健康检查..."
if curl -s http://localhost:8000/api/health > /dev/null 2>&1; then
  echo "✅ 后端服务正常"
else
  echo "⚠️  后端服务可能还未完全启动"
fi

if curl -s http://localhost:5173 > /dev/null 2>&1; then
  echo "✅ 前端服务正常"
else
  echo "⚠️  前端服务可能还未完全启动"
fi

echo ""
echo "================================"
echo "✅ Docker Compose 部署完成！"
echo ""
echo "📊 访问地址:"
echo "   前端：http://localhost:5173"
echo "   后端：http://localhost:8000"
echo "   API 文档：http://localhost:8000/docs"
echo ""
echo "📄 查看日志：docker-compose -f $COMPOSE_FILE logs -f"
echo "🛑 停止服务：docker-compose -f $COMPOSE_FILE down"
echo "🔄 重启服务：docker-compose -f $COMPOSE_FILE restart"
echo "================================"

#!/bin/bash
# Docker 部署脚本
set -e

echo "🐳 Docker 部署脚本..."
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

# 选择部署模式
echo ""
echo "请选择部署模式:"
echo "1. 标准部署（使用外部 MongoDB）"
echo "2. 完整部署（包含 MongoDB）"
echo "3. 开发部署（使用主机 MongoDB）"
read -p "请选择 [1-3]: " choice

case $choice in
  1)
    COMPOSE_FILE="docker-compose.yml"
    echo "📦 标准部署..."
    ;;
  2)
    COMPOSE_FILE="docker-compose.full.yml"
    echo "📦 完整部署..."
    ;;
  3)
    COMPOSE_FILE="docker-compose.host-mongo.yml"
    echo "📦 开发部署..."
    ;;
  *)
    echo "❌ 无效选择"
    exit 1
    ;;
esac

# 检查 .env 文件
if [ ! -f ".env" ]; then
  echo "⚠️  .env 文件不存在，创建示例配置..."
  cp ../.env.example .env 2> /dev/null || echo "请手动创建 .env 文件"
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
echo "📊 服务状态..."
docker-compose -f "$COMPOSE_FILE" ps

echo ""
echo "================================"
echo "✅ Docker 部署完成！"
echo ""
echo "访问地址:"
echo "  前端：http://localhost:5173"
echo "  后端：http://localhost:8000"
echo "  API 文档：http://localhost:8000/docs"
echo ""
echo "查看日志：docker-compose -f $COMPOSE_FILE logs -f"
echo "停止服务：docker-compose -f $COMPOSE_FILE down"
echo "================================"

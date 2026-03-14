#!/bin/bash

# Docker 部署智能检测脚本
# 功能：检测系统环境，自动选择合适的部署模式

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "🦞 龙虾 41 号智能部署检测中..."
echo ""

# 颜色定义
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# 检测函数
check_docker() {
  if command -v docker &> /dev/null && docker ps &> /dev/null; then
    echo -e "${GREEN}✓${NC} Docker 已安装并运行"
    return 0
  else
    echo -e "${RED}✗${NC} Docker 未安装或未运行"
    return 1
  fi
}

check_docker_compose() {
  if command -v docker-compose &> /dev/null || docker compose version &> /dev/null; then
    echo -e "${GREEN}✓${NC} Docker Compose 可用"
    return 0
  else
    echo -e "${RED}✗${NC} Docker Compose 不可用"
    return 1
  fi
}

check_mongodb_native() {
  if command -v mongosh &> /dev/null || command -v mongo &> /dev/null; then
    echo -e "${GREEN}✓${NC} MongoDB 客户端已安装"
  fi

  # 尝试连接本地 MongoDB
  if mongosh --eval "db.adminCommand('ping')" --quiet &> /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} 宿主机 MongoDB 可用 (localhost:27017)"
    return 0
  elif mongo --eval "db.adminCommand('ping')" --quiet &> /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} 宿主机 MongoDB 可用 (localhost:27017)"
    return 0
  else
    echo -e "${YELLOW}!${NC} 宿主机 MongoDB 不可用"
    return 1
  fi
}

check_mongodb_port() {
  if nc -z localhost 27017 2> /dev/null || timeout 2 bash -c 'cat < /dev/null > /dev/tcp/localhost/27017' 2> /dev/null; then
    echo -e "${GREEN}✓${NC} MongoDB 端口 27017 已开放"
    return 0
  else
    echo -e "${YELLOW}!${NC} MongoDB 端口 27017 无法访问"
    return 1
  fi
}

check_mongodb_container() {
  if docker ps --format '{{.Names}}' | grep -q "stock_mongodb\|mongodb"; then
    echo -e "${GREEN}✓${NC} 已存在 MongoDB 容器"
    return 0
  else
    echo -e "${YELLOW}!${NC} 无 MongoDB 容器"
    return 1
  fi
}

check_1panel() {
  if command -v 1pctl &> /dev/null && systemctl is-active --quiet 1panel; then
    echo -e "${GREEN}✓${NC} 1Panel 已安装并运行"
    return 0
  else
    echo -e "${YELLOW}!${NC} 1Panel 未运行"
    return 1
  fi
}

# 主检测流程
echo "📊 开始环境检测..."
echo "================================"

DEPLOY_MODE="unknown"
MONGO_AVAILABLE=false

# 基础检查
check_docker || exit 1
check_docker_compose || exit 1

echo ""
echo "📦 MongoDB 检测:"
echo "--------------------------------"

if check_mongodb_native; then
  MONGO_AVAILABLE=true
  DEPLOY_MODE="host-mongo"
elif check_mongodb_port; then
  MONGO_AVAILABLE=true
  DEPLOY_MODE="host-mongo"
elif check_mongodb_container; then
  MONGO_AVAILABLE=true
  DEPLOY_MODE="container-mongo"
else
  DEPLOY_MODE="full-stack"
fi

echo ""
echo "🔧 其他检测:"
echo "--------------------------------"
check_1panel

echo ""
echo "================================"
echo "📋 检测结果汇总:"
echo "--------------------------------"
echo "  部署模式：${DEPLOY_MODE}"
echo "  MongoDB: ${MONGO_AVAILABLE:+✓ 可用}${MONGO_AVAILABLE:-✗ 不可用}"
echo ""

# 根据检测结果选择 docker-compose 文件
case "$DEPLOY_MODE" in
  "host-mongo")
    echo -e "${GREEN}✓${NC} 检测到宿主机 MongoDB，使用精简模式（无 MongoDB 容器）"
    COMPOSE_FILE="docker-compose.host-mongo.yml"
    ;;
  "container-mongo")
    echo -e "${YELLOW}!${NC} 检测到已有 MongoDB 容器，使用精简模式"
    COMPOSE_FILE="docker-compose.host-mongo.yml"
    ;;
  "full-stack")
    echo -e "${YELLOW}!${NC} 未检测到 MongoDB，使用完整模式（包含 MongoDB 容器）"
    COMPOSE_FILE="docker-compose.full.yml"
    ;;
  *)
    echo -e "${RED}✗${NC} 未知部署模式"
    exit 1
    ;;
esac

echo ""
echo "================================"
echo "🚀 部署建议:"
echo "--------------------------------"

if [ "$MONGO_AVAILABLE" = true ]; then
  echo "1. 使用精简模式部署（后端 + 前端）"
  echo "2. MongoDB 连接：localhost:27017"
  echo "3. 数据库：db_stocks"
  echo ""
  echo "启动命令:"
  echo "  ./start.sh"
else
  echo "1. 使用完整模式部署（MongoDB + 后端 + 前端）"
  echo "2. 首次启动需要 5-10 分钟下载镜像"
  echo "3. MongoDB 数据将持久化到 Docker volume"
  echo ""
  echo "启动命令:"
  echo "  ./start.sh --full"
fi

echo ""
echo "================================"

# 导出环境变量
export DEPLOY_MODE
export MONGO_AVAILABLE
export COMPOSE_FILE

# 保存检测结果到临时文件
cat > /tmp/deploy_env.$$ << EOF
DEPLOY_MODE=$DEPLOY_MODE
MONGO_AVAILABLE=$MONGO_AVAILABLE
COMPOSE_FILE=$COMPOSE_FILE
EOF

echo ""
echo -e "${GREEN}✓${NC} 检测完成！环境变量已保存"

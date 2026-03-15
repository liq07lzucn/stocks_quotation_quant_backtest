#!/bin/bash
# 停止服务脚本

echo "🛑 停止股票量化系统..."

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# 优先尝试 Docker Compose 停止
if command -v docker &> /dev/null && command -v docker-compose &> /dev/null; then
  if [ -f "$PROJECT_ROOT/deploy/docker-compose.yml" ]; then
    echo "🐳 使用 Docker Compose 停止..."
    cd "$PROJECT_ROOT/deploy"
    docker-compose down
    echo "✅ Docker 容器已停止"
  fi
fi

# 杀死后端进程（包括 .venv 下运行的）
pkill -f "uvicorn backend.api.fastapi.main:app" 2> /dev/null && echo "✅ 后端进程已停止" || echo "⚠️  后端未运行"

# 杀死前端进程
pkill -f "vite" 2> /dev/null && echo "✅ 前端进程已停止" || echo "⚠️  前端未运行"

# 杀死 Docker 容器（备用）
docker stop stock_backend stock_frontend 2> /dev/null && echo "✅ Docker 容器已停止" || true

# 清理日志
if [ -d "$PROJECT_ROOT/logs" ]; then
  echo "🗑️  清理日志..."
  rm -f "$PROJECT_ROOT/logs"/*.log
fi

echo "✅ 所有服务已停止"

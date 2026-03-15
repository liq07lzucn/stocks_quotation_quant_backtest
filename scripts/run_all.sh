#!/bin/bash
# 一键运行脚本 - 环境准备 + Build + UT + 启动服务
set -e

echo "🚀 开始一键部署股票量化系统..."
echo "================================"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT"

# 创建日志目录
mkdir -p logs

# 1. 环境准备
echo ""
echo "📦 步骤 1/5: 准备环境..."
echo "--------------------------------"

# 检查 Python
if ! command -v python3 &> /dev/null; then
  echo "❌ Python3 未安装"
  exit 1
fi
echo "✅ Python: $(python3 --version)"

# 检查 Node.js
if ! command -v node &> /dev/null; then
  echo "❌ Node.js 未安装"
  exit 1
fi
echo "✅ Node.js: $(node --version)"

# 检查 Docker
if command -v docker &> /dev/null; then
  echo "✅ Docker: $(docker --version)"
  echo "📁 Docker 配置：deploy/"
else
  echo "⚠️  Docker 未安装（可选）"
fi

# 2. 后端 Build
echo ""
echo "🔨 步骤 2/5: 构建后端..."
echo "--------------------------------"
bash "$SCRIPT_DIR/build_backend.sh"

# 3. 前端 Build
echo ""
echo "🔨 步骤 3/5: 构建前端..."
echo "--------------------------------"
bash "$SCRIPT_DIR/build_frontend.sh"

# 4. 运行测试
echo ""
echo "🧪 步骤 4/5: 运行测试..."
echo "--------------------------------"

echo "📊 前端测试..."
bash "$SCRIPT_DIR/test_frontend.sh"

echo ""
echo "📊 后端测试..."
bash "$SCRIPT_DIR/test_backend.sh"

# 5. 使用 Docker Compose 启动服务
echo ""
echo "🚀 步骤 5/5: Docker Compose 启动服务..."
echo "--------------------------------"

# 检查 Docker
if ! command -v docker &> /dev/null || ! command -v docker-compose &> /dev/null; then
  echo "⚠️  Docker 不可用，使用传统方式启动..."

  if [ ! -f "/.dockerenv" ]; then
    # 启动后端（使用虚拟环境）
    echo "📡 启动后端服务（使用 .venv 环境）..."
    cd "$PROJECT_ROOT"
    nohup .venv/bin/python -m uvicorn backend.api.fastapi.main:app --host 0.0.0.0 --port 8000 > logs/backend.log 2>&1 &
    BACKEND_PID=$!
    echo "✅ 后端已启动 (PID: $BACKEND_PID)"

    # 启动前端
    echo "🌐 启动前端服务..."
    cd "$PROJECT_ROOT/frontend"
    nohup npm run dev > ../logs/frontend.log 2>&1 &
    FRONTEND_PID=$!
    echo "✅ 前端已启动 (PID: $FRONTEND_PID)"
  fi
else
  # 使用 Docker Compose 启动
  echo "🐳 使用 Docker Compose 启动..."
  cd "$PROJECT_ROOT/deploy"

  # 选择配置文件
  if [ -f "docker-compose.yml" ]; then
    COMPOSE_FILE="docker-compose.yml"
  elif [ -f "docker-compose.full.yml" ]; then
    COMPOSE_FILE="docker-compose.full.yml"
  else
    echo "❌ 未找到 docker-compose 配置文件"
    exit 1
  fi

  # 构建并启动
  docker-compose -f "$COMPOSE_FILE" build
  docker-compose -f "$COMPOSE_FILE" up -d

  echo "✅ Docker 服务已启动"
  echo ""
  echo "📊 容器状态:"
  docker-compose -f "$COMPOSE_FILE" ps
fi

# 完成
echo ""
echo "================================"
echo "✅ 部署完成！"
echo ""
echo "📊 访问地址:"
echo "   前端：http://localhost:5173"
echo "   后端：http://localhost:8000"
echo "   API 文档：http://localhost:8000/docs"
echo ""
echo "🛑 停止服务：Ctrl+C 或运行 stop.sh"
echo "================================"

# 保持运行
if [ -z "$/.dockerenv" ]; then
  wait
fi

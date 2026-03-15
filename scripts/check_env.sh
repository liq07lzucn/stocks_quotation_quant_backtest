#!/bin/bash
# 环境检查脚本

echo "🔍 环境检查..."
echo "================================"

cd "$(dirname "$0")/.."

# 检查 Python
echo ""
echo "🐍 Python 环境..."
if [ -d ".venv" ]; then
  echo "✅ 虚拟环境：.venv/"
  echo "Python 版本：$(.venv/bin/python --version)"
  echo "pip 版本：$(.venv/bin/pip --version)"
else
  echo "❌ 虚拟环境不存在"
fi

# 检查 Node.js
echo ""
echo "📦 Node.js 环境..."
if command -v node &> /dev/null; then
  echo "✅ Node.js: $(node --version)"
  echo "✅ npm: $(npm --version)"
else
  echo "❌ Node.js 未安装"
fi

# 检查 Docker
echo ""
echo "🐳 Docker 环境..."
if command -v docker &> /dev/null; then
  echo "✅ Docker: $(docker --version)"
else
  echo "⚠️  Docker 未安装（可选）"
fi

# 检查后端依赖
echo ""
echo "📚 后端依赖..."
if [ -d ".venv" ]; then
  .venv/bin/pip list | grep -E "fastapi|uvicorn|pymongo|akshare" | head -5
else
  echo "⚠️  虚拟环境不存在，跳过检查"
fi

# 检查前端依赖
echo ""
echo "📚 前端依赖..."
if [ -d "frontend/node_modules" ]; then
  echo "✅ node_modules 存在"
  echo "包数量：$(ls frontend/node_modules | wc -l)"
else
  echo "❌ node_modules 不存在"
fi

# 检查服务状态
echo ""
echo "📡 服务状态..."
if curl -s http://localhost:8000/api/health > /dev/null 2>&1; then
  echo "✅ 后端：运行中 (8000)"
else
  echo "❌ 后端：未运行"
fi

if curl -s http://localhost:5173 > /dev/null 2>&1; then
  echo "✅ 前端：运行中 (5173)"
else
  echo "❌ 前端：未运行"
fi

echo ""
echo "================================"
echo "✅ 环境检查完成"

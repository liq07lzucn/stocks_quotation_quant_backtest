#!/bin/bash
# 健康检查脚本

echo "🏥 健康检查..."
echo "================================"

# 检查后端
echo ""
echo "📡 后端服务..."
if curl -s http://localhost:8000/api/health > /dev/null 2>&1; then
  echo "✅ 后端运行正常"
  curl -s http://localhost:8000/api/health | python3 -m json.tool
else
  echo "❌ 后端未运行或无法访问"
fi

# 检查前端
echo ""
echo "🌐 前端服务..."
if curl -s http://localhost:5173 > /dev/null 2>&1; then
  echo "✅ 前端运行正常"
else
  echo "❌ 前端未运行或无法访问"
fi

# 检查 MongoDB
echo ""
echo "🗄️  MongoDB 数据库..."
if command -v mongosh > /dev/null 2>&1; then
  if mongosh --eval "db.adminCommand('ping')" > /dev/null 2>&1; then
    echo "✅ MongoDB 连接正常"
  else
    echo "❌ MongoDB 无法连接"
  fi
else
  echo "⚠️  mongosh 未安装，跳过检查"
fi

# 检查进程
echo ""
echo "📊 进程状态..."
echo "后端进程:"
ps aux | grep "uvicorn backend.api.fastapi.main:app" | grep -v grep || echo "  未找到后端进程"

echo ""
echo "前端进程:"
ps aux | grep "vite" | grep -v grep || echo "  未找到前端进程"

# 检查虚拟环境
echo ""
echo "🔌 Python 环境..."
if [ -d ".venv" ]; then
  echo "✅ 虚拟环境存在"
  echo "Python 版本：$(.venv/bin/python --version)"
else
  echo "❌ 虚拟环境不存在"
fi

echo ""
echo "================================"
echo "✅ 健康检查完成"

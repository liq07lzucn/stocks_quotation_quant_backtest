#!/bin/bash
# 前端 Build 脚本
set -e

echo "🔨 开始构建前端..."

cd "$(dirname "$0")/../frontend"

# 检查 Node.js
if ! command -v node &> /dev/null; then
  echo "❌ Node.js 未安装，请先安装 Node.js 18+"
  exit 1
fi

echo "✅ Node.js 版本：$(node --version)"
echo "✅ npm 版本：$(npm --version)"

# 安装依赖
if [ ! -d "node_modules" ]; then
  echo "📦 安装前端依赖..."
  npm install
fi

# 运行测试
echo "🧪 运行前端测试..."
npm run test:run

# 构建
echo "🏗️  构建前端..."
npm run build

echo "✅ 前端构建完成！"
echo "📁 构建产物：dist/"

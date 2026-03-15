#!/bin/bash
# 前端 UT 测试脚本
set -e

echo "🧪 开始运行前端测试..."

cd "$(dirname "$0")/../frontend"

# 检查依赖
if [ ! -d "node_modules" ]; then
  echo "📦 安装依赖..."
  npm install
fi

# 运行测试
echo "🏃 运行测试..."
npm run test:run

# 可选：运行覆盖率
if [ "$1" == "--coverage" ]; then
  echo "📊 生成覆盖率报告..."
  npm run test:coverage
  echo "📁 覆盖率报告：coverage/"
fi

echo "✅ 前端测试完成！"

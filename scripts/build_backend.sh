#!/bin/bash
# 后端 Build 脚本
set -e

echo "🔨 开始构建后端..."

cd "$(dirname "$0")/.."

# 检查 Python
if ! command -v python3 &> /dev/null; then
  echo "❌ Python3 未安装"
  exit 1
fi

echo "✅ Python 版本：$(python3 --version)"

# 创建/激活虚拟环境
if [ ! -d ".venv" ]; then
  echo "📦 创建虚拟环境..."
  python3 -m venv .venv
fi

echo "🔌 激活虚拟环境..."
source .venv/bin/activate

# 安装依赖
echo "📦 安装后端依赖..."
pip install --upgrade pip -q
pip install -r requirements.txt -q

# 安装测试依赖
pip install pytest pytest-cov pytest-asyncio httpx -q

# 语法检查
echo "🔍 检查 Python 语法..."
python -m py_compile backend/api/fastapi/main.py
python -m py_compile backend/api/stock_service_mongodb.py

# 运行测试
echo "🧪 运行后端测试..."
python -m pytest tests/test_check_progress.py tests/test_stock_api_free.py -v

echo "✅ 后端构建完成！"
echo "📁 虚拟环境：.venv/"

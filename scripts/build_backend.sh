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

# 语法检查（Python compile，不生成 __pycache__）
echo "🔍 检查 Python 语法..."
python -B -m py_compile backend/api/fastapi/main.py
python -B -m py_compile backend/api/stock_service_mongodb.py
python -B -m py_compile backend/api/strategies/magic_five_lines.py
python -B -m py_compile backend/api/strategies/td_sequential.py
python -B -m py_compile backend/api/fastapi/routers/signals.py

echo "✅ 后端构建完成！"
echo "📁 虚拟环境：.venv/"

#!/bin/bash
# 后端 UT 测试脚本
set -e

echo "🧪 开始运行后端测试..."

cd "$(dirname "$0")/.."

# 检查虚拟环境
if [ ! -d ".venv" ]; then
  echo "❌ 虚拟环境不存在，请先运行 build_backend.sh"
  exit 1
fi

# 激活虚拟环境
source .venv/bin/activate

# 安装测试依赖（如果未安装）
pip install -q pytest pytest-cov pytest-asyncio httpx 2>/dev/null || true

# 运行测试
echo "🏃 运行测试..."
python -m pytest tests/test_check_progress.py tests/test_stock_api_free.py -v

# 可选：运行覆盖率
if [ "$1" == "--coverage" ]; then
  echo "📊 生成覆盖率报告..."
  python -m pytest tests/ --cov=backend --cov-report=html --cov-report=term
  echo "📁 覆盖率报告：htmlcov/"
fi

echo "✅ 后端测试完成！"

#!/bin/bash
# 自动连续执行：日线数据 → 财务指标
# 使用方法：./auto_fetch_all.sh

set -e  # 遇到错误立即退出

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="/home/qiangge/.conda/envs/myenv/bin/python3"
LOG_DIR="/tmp/stock_fetch_logs"

# 创建日志目录
mkdir -p "$LOG_DIR"

echo "=========================================="
echo "🚀 自动数据获取任务"
echo "=========================================="
echo "开始时间：$(date '+%Y-%m-%d %H:%M:%S')"
echo ""

# 1. 检查日线数据下载进度
echo "📊 步骤 1: 检查日线数据进度..."
DAYLINE_PROGRESS=$($PYTHON << 'PYEOF'
from pymongo import MongoClient
client = MongoClient('mongodb://mongo_ptdYMX:mongo_ps83jE@localhost:27017/')
db = client['db_stocks']
col = db['stocks_table']
count = col.count_documents({})
codes = len(col.distinct('code'))
expected = 5337
progress = codes / expected * 100
print(f"{progress:.1f}")
PYEOF
)

echo "   当前日线进度：${DAYLINE_PROGRESS}%"

# 如果日线进度 < 95%，等待完成
if (( $(echo "$DAYLINE_PROGRESS < 95" | bc -l) )); then
    echo "⏳ 日线数据未完成，等待..."
    
    while true; do
        sleep 300  # 每 5 分钟检查一次
        
        DAYLINE_PROGRESS=$($PYTHON << 'PYEOF'
from pymongo import MongoClient
client = MongoClient('mongodb://mongo_ptdYMX:mongo_ps83jE@localhost:27017/')
db = client['db_stocks']
col = db['stocks_table']
codes = len(col.distinct('code'))
expected = 5337
progress = codes / expected * 100
print(f"{progress:.1f}")
PYEOF
)
        
        echo "   当前进度：${DAYLINE_PROGRESS}%"
        
        if (( $(echo "$DAYLINE_PROGRESS >= 95" | bc -l) )); then
            echo "✅ 日线数据已完成！"
            break
        fi
    done
else
    echo "✅ 日线数据已完成！"
fi

echo ""
echo "📊 日线数据最终统计:"
$PYTHON << 'PYEOF'
from pymongo import MongoClient
client = MongoClient('mongodb://mongo_ptdYMX:mongo_ps83jE@localhost:27017/')
db = client['db_stocks']
col = db['stocks_table']

count = col.count_documents({})
codes = len(col.distinct('code'))
dates = len(col.distinct('date'))

print(f"   总记录数：{count:,} 条")
print(f"   股票数：{codes} 只")
print(f"   日期数：{dates} 天")
PYEOF

echo ""
echo "=========================================="
echo "📈 步骤 2: 获取财务指标数据"
echo "=========================================="
echo "开始时间：$(date '+%Y-%m-%d %H:%M:%S')"
echo ""

# 运行财务指标获取脚本
echo "🚀 启动财务指标获取..."
$PYTHON "$SCRIPT_DIR/fetch_financial_data.py" 2020 2026 2>&1 | tee "$LOG_DIR/financial_$(date +%Y%m%d_%H%M%S).log"

FINANCIAL_EXIT_CODE=${PIPESTATUS[0]}

echo ""
echo "=========================================="
if [ $FINANCIAL_EXIT_CODE -eq 0 ]; then
    echo "✅ 所有任务完成！"
else
    echo "⚠️  财务指标获取出现错误（退出码：$FINANCIAL_EXIT_CODE）"
fi
echo "完成时间：$(date '+%Y-%m-%d %H:%M:%S')"
echo "=========================================="

# 发送通知（可选）
echo ""
echo "💡 提示：日志已保存到 $LOG_DIR/"

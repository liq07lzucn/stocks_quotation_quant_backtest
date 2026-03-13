#!/home/qiangge/.conda/envs/myenv/bin/python3
"""
快速查看数据下载进度
使用方法：python3 check_progress.py
"""

from pymongo import MongoClient
from datetime import datetime

# MongoDB 连接
import os
from pymongo import MongoClient

# MongoDB 配置
MONGO_USERNAME = os.getenv("MONGO_USERNAME", "mongo_ptdYMX")
MONGO_PASSWORD = os.getenv("MONGO_PASSWORD", "mongo_ps83jE")

client = MongoClient(f'mongodb://{MONGO_USERNAME}:{MONGO_PASSWORD}@localhost:27017/')
db = client['db_stocks']
col = db['stocks_table']

# 统计数据
count = col.count_documents({})
dates = sorted(col.distinct('date'))
codes = col.distinct('code')

# 预期总量
expected_stocks = 5337
expected_days = 250
expected_total = expected_stocks * expected_days

print("=" * 60)
print("📊 A 股数据下载进度")
print("=" * 60)
print(f"⏰ 检查时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print()

print(f"📦 总记录数：{count:,} 条")
print()

if count > 0:
    print(f"📅 日期数：{len(dates)} 天")
    print(f"📈 股票数：{len(codes)} 只 / {expected_stocks} 只")
    print()
    
    # 进度
    progress = count / expected_total * 100
    stock_progress = len(codes) / expected_stocks * 100
    
    print(f"📊 进度:")
    print(f"   数据量：{progress:.1f}% ({count:,} / {expected_total:,})")
    print(f"   股票数：{stock_progress:.1f}% ({len(codes)} / {expected_stocks})")
    print()
    
    if dates:
        print(f"📅 日期范围：{dates[0]} ~ {dates[-1]}")
        print()
    
    # 估算剩余时间（基于每只股票 1.5 秒）
    remaining_stocks = expected_stocks - len(codes)
    estimated_seconds = remaining_stocks * 1.5
    estimated_minutes = estimated_seconds / 60
    estimated_hours = estimated_minutes / 60
    
    print(f"⏱️  预计剩余:")
    if estimated_hours >= 1:
        print(f"   约 {estimated_hours:.1f} 小时")
    else:
        print(f"   约 {estimated_minutes:.0f} 分钟")
    print()
    
    # 最近下载的股票
    print(f"📈 最近更新的股票 (前 5 只):")
    latest_stocks = {}
    for doc in col.find().sort('date', -1).limit(100):
        if doc['code'] not in latest_stocks:
            latest_stocks[doc['code']] = doc
        if len(latest_stocks) >= 5:
            break
    
    for code, doc in latest_stocks.items():
        name = doc.get('name', 'N/A') or 'N/A'
        close = doc.get('close', 0)
        pct_chg = doc.get('pct_chg', 0)
        date = doc.get('date', 'N/A')
        print(f"   {code} ({name}): {date} 收盘={close}, 涨跌={pct_chg}%")

else:
    print("⚠️  暂无数据，下载可能还未开始或已失败")

print()
print("=" * 60)
print("💡 提示：将此脚本添加到 PATH 可随时查看进度")
print("   或运行：conda activate myenv && python3 check_progress.py")
print("=" * 60)

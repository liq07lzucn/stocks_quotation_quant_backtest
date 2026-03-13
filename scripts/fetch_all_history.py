#!/usr/bin/env python3
"""
批量下载 A 股历史数据（全市场）
支持断点续传，避免重复下载
"""

import sys
import os
from datetime import datetime, timedelta
from pymongo import MongoClient
import tushare as ts
import time

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

# 加载环境变量
from dotenv import load_dotenv
load_dotenv()

# MongoDB 配置
MONGO_CONFIG = {
    "host": os.getenv("MONGO_HOST", "localhost"),
    "port": int(os.getenv("MONGO_PORT", "27017")),
    "username": os.getenv("MONGO_USERNAME", "mongo_ptdYMX"),
    "password": os.getenv("MONGO_PASSWORD", "mongo_ps83jE"),
    "database": os.getenv("MONGO_DATABASE", "db_stocks")
}

# Tushare Token
TUSHARE_TOKEN = os.getenv("TUSHARE_TOKEN", "")

# 初始化 Tushare
ts.set_token(TUSHARE_TOKEN)
pro = ts.pro_api()

# 速率限制：Tushare 免费版每分钟约 60 次请求
REQUEST_DELAY = 1.0  # 秒

def connect_mongodb():
    """连接 MongoDB"""
    uri = f"mongodb://{MONGO_CONFIG['username']}:{MONGO_CONFIG['password']}@{MONGO_CONFIG['host']}:{MONGO_CONFIG['port']}/"
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    db = client[MONGO_CONFIG['database']]
    return db

def fetch_daily_data(code, start_date, end_date):
    """获取单只股票的日线数据"""
    try:
        df = pro.daily(ts_code=code, start_date=start_date, end_date=end_date)
        if df is None or df.empty:
            return []
        
        records = []
        for _, row in df.iterrows():
            record = {
                'code': row['ts_code'].split('.')[0],
                'name': '',
                'date': row['trade_date'],
                'open': float(row['open']) if row['open'] else 0,
                'high': float(row['high']) if row['high'] else 0,
                'low': float(row['low']) if row['low'] else 0,
                'close': float(row['close']) if row['close'] else 0,
                'pre_close': float(row['pre_close']) if row['pre_close'] else 0,
                'change': float(row['change']) if row['change'] else 0,
                'pct_chg': float(row['pct_chg']) if row['pct_chg'] else 0,
                'vol': float(row['vol']) if row['vol'] else 0,
                'amount': float(row['amount']) if row['amount'] else 0,
                '_created_at': datetime.utcnow()
            }
            records.append(record)
        
        return records
    except Exception as e:
        print(f"❌ 获取 {code} 数据失败：{e}")
        return []

def fetch_index_data(ts_code, start_date, end_date):
    """获取指数数据"""
    try:
        df = pro.index_daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
        if df is None or df.empty:
            return []
        
        records = []
        for _, row in df.iterrows():
            record = {
                'code': row['ts_code'].split('.')[0],
                'name': row['ts_code'],
                'date': row['trade_date'],
                'open': float(row['open']) if row['open'] else 0,
                'high': float(row['high']) if row['high'] else 0,
                'low': float(row['low']) if row['low'] else 0,
                'close': float(row['close']) if row['close'] else 0,
                'pre_close': float(row['pre_close']) if row['pre_close'] else 0,
                'change': float(row['change']) if row['change'] else 0,
                'pct_chg': float(row['pct_chg']) if row['pct_chg'] else 0,
                'vol': float(row['vol']) if row['vol'] else 0,
                'amount': float(row['amount']) if row['amount'] else 0,
                '_created_at': datetime.utcnow()
            }
            records.append(record)
        
        return records
    except Exception as e:
        print(f"❌ 获取指数 {ts_code} 数据失败：{e}")
        return []

def fetch_all_stocks(start_year=None, end_date=None):
    """
    下载全市场股票历史数据
    start_year: 从哪一年开始下载（如果为 None，则从 1 年前开始）
    end_date: 结束日期（默认今天）
    """
    print("=" * 70)
    print("🚀 批量下载 A 股历史数据（最近 1 年）")
    print("=" * 70)
    
    # 连接 MongoDB
    db = connect_mongodb()
    print(f"\n✅ MongoDB 连接成功")
    
    # 日期范围：最近 1 年
    if end_date is None:
        end_date = datetime.now()
    if start_year is None:
        start_date = end_date.replace(year=end_date.year - 1)
    else:
        start_date = datetime(start_year, 1, 1)
    
    start_date_str = start_date.strftime('%Y%m%d')
    end_date_str = end_date.strftime('%Y%m%d')
    
    print(f"\n📅 日期范围：{start_date.strftime('%Y-%m-%d')} ~ {end_date.strftime('%Y-%m-%d')}")
    
    # 获取股票列表
    print("\n📋 获取股票列表...")
    try:
        df = pro.stock_basic(exchange='', list_status='L', 
                            fields='ts_code,symbol,name,area,industry,market,list_date')
        stocks = df.to_dict('records')
        print(f"✅ 获取到 {len(stocks)} 只股票")
    except Exception as e:
        print(f"❌ 获取股票列表失败：{e}")
        return
    
    # 获取已有数据
    col = db['stocks_table']
    existing_dates = set(col.distinct('date'))
    existing_codes = set(col.distinct('code'))
    
    print(f"📊 当前已有 {len(existing_dates)} 天数据，{len(existing_codes)} 只股票")
    
    # 下载数据
    total_inserted = 0
    success_count = 0
    error_count = 0
    
    for i, stock in enumerate(stocks, 1):
        ts_code = stock['ts_code']
        code = ts_code.split('.')[0]
        name = stock.get('name', '')
        list_date = stock.get('list_date', '')
        
        print(f"\n[{i:4d}/{len(stocks)}] {code} ({name})")
        
        # 如果股票上市时间晚于开始日期，从上市时间开始
        if list_date and int(list_date) > int(start_date_str):
            actual_start = list_date
        else:
            actual_start = start_date_str
        
        # 检查是否已有数据
        existing_count = col.count_documents({"code": code})
        if existing_count > 100:  # 如果已有较多数据，跳过
            print(f"  ⏭️  已有 {existing_count} 条记录，跳过")
            success_count += 1
            continue
        
        # 获取日线数据
        records = fetch_daily_data(ts_code, actual_start, end_date_str)
        
        if not records:
            print(f"  ⚠️  无数据")
            error_count += 1
            time.sleep(REQUEST_DELAY)
            continue
        
        # 补充股票名称
        for record in records:
            record['name'] = name
        
        # 插入数据库（使用 upsert 避免重复）
        try:
            inserted = 0
            for record in records:
                result = col.update_one(
                    {"code": code, "date": record['date']},
                    {"$set": record},
                    upsert=True
                )
                if result.upserted_id:
                    inserted += 1
            
            print(f"  ✅ 插入 {inserted}/{len(records)} 条新记录")
            total_inserted += inserted
            success_count += 1
        except Exception as e:
            print(f"  ❌ 插入失败：{e}")
            error_count += 1
        
        # 速率限制
        time.sleep(REQUEST_DELAY)
        
        # 每 100 只股票显示进度
        if i % 100 == 0:
            print(f"\n📊 进度：{i}/{len(stocks)}，已插入 {total_inserted} 条记录")
    
    print("\n" + "=" * 70)
    print(f"🎉 完成！")
    print(f"   成功：{success_count} 只")
    print(f"   失败：{error_count} 只")
    print(f"   新增：{total_inserted} 条记录")
    print("=" * 70)
    
    # 最终统计
    print("\n📊 最终数据状态:")
    total_count = col.count_documents({})
    date_count = len(col.distinct('date'))
    code_count = len(col.distinct('code'))
    print(f"  总记录数：{total_count:,}")
    print(f"  日期数：{date_count}")
    print(f"  股票数：{code_count}")

def fetch_indices():
    """下载主要指数数据"""
    print("=" * 70)
    print("📊 下载指数数据")
    print("=" * 70)
    
    db = connect_mongodb()
    col = db['stocks_table']
    
    # 主要指数
    indices = [
        ('000001.SH', '上证指数'),
        ('399001.SZ', '深证成指'),
        ('399006.SZ', '创业板指'),
        ('000016.SH', '上证 50'),
        ('000300.SH', '沪深 300'),
    ]
    
    start_date = '20200101'
    end_date = datetime.now().strftime('%Y%m%d')
    
    for ts_code, name in indices:
        print(f"\n下载 {name} ({ts_code})...")
        
        records = fetch_index_data(ts_code, start_date, end_date)
        
        if not records:
            print(f"  ⚠️  无数据")
            continue
        
        # 插入数据库
        for record in records:
            record['name'] = name
            col.update_one(
                {"code": record['code'], "date": record['date']},
                {"$set": record},
                upsert=True
            )
        
        print(f"  ✅ 插入 {len(records)} 条记录")
        time.sleep(REQUEST_DELAY)
    
    print("\n✅ 指数数据下载完成")

if __name__ == "__main__":
    # 参数：开始年份
    start_year = int(sys.argv[1]) if len(sys.argv) > 1 else 2020
    
    print("\n⚠️  警告：下载全市场数据需要较长时间（约 1-2 小时）")
    print(f"   从 {start_year} 年开始下载")
    print("\n按 Ctrl+C 可随时中断，下次运行会自动跳过已下载的数据\n")
    
    # 先下载指数
    fetch_indices()
    
    # 下载股票数据
    fetch_all_stocks(start_year=start_year)

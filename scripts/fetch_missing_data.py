#!/usr/bin/env python3
"""
补充缺失的 A 股历史数据
使用 Tushare 接口下载日线数据
"""

import sys
import os
from datetime import datetime, timedelta
from pymongo import MongoClient
import tushare as ts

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

def connect_mongodb():
    """连接 MongoDB"""
    uri = f"mongodb://{MONGO_CONFIG['username']}:{MONGO_CONFIG['password']}@{MONGO_CONFIG['host']}:{MONGO_CONFIG['port']}/"
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    db = client[MONGO_CONFIG['database']]
    return db

def get_trading_dates(start_date, end_date, count=1000):
    """获取交易日列表"""
    try:
        df = pro.trade_cal(exchange='SSE', start_date=start_date, end_date=end_date, is_open='1')
        dates = df['cal_date'].tolist()
        return dates
    except Exception as e:
        print(f"⚠️  获取交易日失败：{e}")
        # 返回手动计算的交易日（排除周末）
        dates = []
        current = datetime.strptime(start_date, '%Y%m%d')
        end = datetime.strptime(end_date, '%Y%m%d')
        while current <= end:
            if current.weekday() < 5:
                dates.append(current.strftime('%Y%m%d'))
            current += timedelta(days=1)
        return dates

def fetch_daily_data(code, start_date, end_date):
    """获取单只股票的日线数据"""
    try:
        df = pro.daily(ts_code=code, start_date=start_date, end_date=end_date)
        if df is None or df.empty:
            return []
        
        records = []
        for _, row in df.iterrows():
            record = {
                'code': row['ts_code'].split('.')[0],  # 去掉市场后缀
                'name': '',  # 后续补充
                'date': row['trade_date'],
                'open': float(row['open']) if row['open'] else 0,
                'high': float(row['high']) if row['high'] else 0,
                'low': float(row['low']) if row['low'] else 0,
                'close': float(row['close']) if row['close'] else 0,
                'pre_close': float(row['pre_close']) if row['pre_close'] else 0,
                'change': float(row['change']) if row['change'] else 0,
                'pct_chg': float(row['pct_chg']) if row['pct_chg'] else 0,
                'vol': float(row['vol']) if row['vol'] else 0,  # 成交量（手）
                'amount': float(row['amount']) if row['amount'] else 0,  # 成交额（千元）
                '_created_at': datetime.utcnow()
            }
            records.append(record)
        
        return records
    except Exception as e:
        print(f"❌ 获取 {code} 数据失败：{e}")
        return []

def get_stock_list():
    """获取股票列表"""
    try:
        df = pro.stock_basic(exchange='', list_status='L', fields='ts_code,symbol,name,area,industry,market,list_date')
        return df
    except Exception as e:
        print(f"❌ 获取股票列表失败：{e}")
        return None

def fetch_all_missing_data(limit_stocks=10, days=30):
    """
    补充缺失的数据
    limit_stocks: 限制处理的股票数量（测试用）
    days: 下载多少天的数据
    """
    print("=" * 70)
    print("🚀 开始补充 A 股历史数据")
    print("=" * 70)
    
    # 连接 MongoDB
    db = connect_mongodb()
    print(f"\n✅ MongoDB 连接成功：{MONGO_CONFIG['database']}")
    
    # 计算日期范围
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    start_date_str = start_date.strftime('%Y%m%d')
    end_date_str = end_date.strftime('%Y%m%d')
    
    print(f"\n📅 日期范围：{start_date.strftime('%Y-%m-%d')} ~ {end_date.strftime('%Y-%m-%d')}")
    
    # 获取股票列表
    print("\n📋 获取股票列表...")
    stock_list = get_stock_list()
    if stock_list is None:
        print("❌ 无法获取股票列表，使用 co_stocks 中的股票")
        codes = list(db['co_stocks'].distinct('code'))[:limit_stocks]
    else:
        codes = [row['ts_code'].split('.')[0] for _, row in stock_list.iterrows()][:limit_stocks]
    
    print(f"📊 准备处理 {len(codes)} 只股票")
    
    # 获取已有数据
    col = db['stocks_table']
    existing_dates = set(col.distinct('date'))
    
    print(f"📊 当前已有 {len(existing_dates)} 天的数据")
    
    # 获取交易日
    trading_dates = get_trading_dates(start_date_str, end_date_str)
    missing_dates = [d for d in trading_dates if d not in existing_dates]
    
    print(f"❌ 需要补充 {len(missing_dates)} 天的数据")
    
    if not missing_dates:
        print("\n✅ 没有缺失的数据！")
        return
    
    # 下载数据
    total_inserted = 0
    for i, code in enumerate(codes, 1):
        print(f"\n[{i}/{len(codes)}] 处理 {code}...")
        
        # 获取股票名称
        stock_info = db['co_stocks'].find_one({"code": code})
        stock_name = stock_info.get('name', '') if stock_info else ''
        
        # 获取日线数据
        records = fetch_daily_data(code, start_date_str, end_date_str)
        
        if not records:
            print(f"  ⚠️  无数据")
            continue
        
        # 补充股票名称
        for record in records:
            record['name'] = stock_name
        
        # 过滤掉已存在的日期
        new_records = [r for r in records if r['date'] not in existing_dates]
        
        if not new_records:
            print(f"  ✅ 数据已存在")
            continue
        
        # 插入数据库
        try:
            # 使用 update_one 避免重复
            for record in new_records:
                col.update_one(
                    {"code": code, "date": record['date']},
                    {"$set": record},
                    upsert=True
                )
            
            print(f"  ✅ 插入 {len(new_records)} 条记录")
            total_inserted += len(new_records)
        except Exception as e:
            print(f"  ❌ 插入失败：{e}")
    
    print("\n" + "=" * 70)
    print(f"🎉 完成！共插入 {total_inserted} 条记录")
    print("=" * 70)
    
    # 显示统计
    print("\n📊 当前数据状态:")
    total_count = col.count_documents({})
    date_count = len(col.distinct('date'))
    code_count = len(col.distinct('code'))
    print(f"  总记录数：{total_count:,}")
    print(f"  日期数：{date_count}")
    print(f"  股票数：{code_count}")

if __name__ == "__main__":
    # 参数：处理股票数量，下载天数
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    days = int(sys.argv[2]) if len(sys.argv) > 2 else 30
    
    fetch_all_missing_data(limit_stocks=limit, days=days)

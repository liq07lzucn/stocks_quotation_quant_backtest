#!/home/qiangge/.conda/envs/myenv/bin/python3
"""
使用 AKShare 下载指数数据
支持：上证指数、深证成指、沪深 300 等

用法:
    python3 fetch_index_akshare.py
"""

import os
import sys
from datetime import datetime, timedelta
from pymongo import MongoClient
import akshare as ak
import time

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

# MongoDB 配置
MONGO_CONFIG = {
    "host": os.getenv("MONGO_HOST", "localhost"),
    "port": int(os.getenv("MONGO_PORT", "27017")),
    "username": os.getenv("MONGO_USERNAME", "mongo_ptdYMX"),
    "password": os.getenv("MONGO_PASSWORD", "mongo_ps83jE"),
    "database": os.getenv("MONGO_DATABASE", "db_stocks"),
}


def connect_mongodb():
    """连接 MongoDB"""
    uri = f"mongodb://{MONGO_CONFIG['username']}:{MONGO_CONFIG['password']}@{MONGO_CONFIG['host']}:{MONGO_CONFIG['port']}/"
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    db = client[MONGO_CONFIG["database"]]
    return db


def fetch_index_daily(symbol, start_date, end_date):
    """
    获取指数日线数据

    Args:
        symbol: 指数代码 (如 'sh000001')
        start_date: 开始日期 (如 '20250312')
        end_date: 结束日期 (如 '20260312')

    Returns:
        DataFrame: 指数数据
    """
    try:
        # AKShare 指数数据接口
        df = ak.index_zh_a_hist(symbol=symbol, period="daily", start_date=start_date, end_date=end_date)
        return df
    except Exception as e:
        print(f"❌ 获取 {symbol} 数据失败：{e}")
        return None


def save_to_mongodb(db, records, symbol):
    """保存数据到 MongoDB"""
    if records is None or len(records) == 0:
        return 0

    col = db["index_table"]
    inserted = 0

    for _, row in records.iterrows():
        try:
            record = {
                "symbol": symbol,
                "trade_date": str(row.get("日期", "")),
                "open": float(row.get("开盘", 0)),
                "high": float(row.get("最高", 0)),
                "low": float(row.get("最低", 0)),
                "close": float(row.get("收盘", 0)),
                "volume": float(row.get("成交量", 0)),
                "amount": float(row.get("成交额", 0)),
                "amplitude": float(row.get("振幅", 0)),
                "pct_chg": float(row.get("涨跌幅", 0)),
                "change": float(row.get("涨跌额", 0)),
                "_created_at": datetime.now(),
            }

            result = col.update_one(
                {"symbol": symbol, "trade_date": record["trade_date"]},
                {"$set": record},
                upsert=True,
            )
            if result.upserted_id:
                inserted += 1
        except Exception as e:
            print(f"❌ 保存失败：{e}")

    return inserted


def fetch_all_index_data(db, days=365):
    """批量获取指数数据"""
    print("\n" + "=" * 70)
    print("📊 使用 AKShare 下载指数数据")
    print("=" * 70)

    # 日期范围
    end_date = datetime.now() - timedelta(days=1)
    start_date = end_date - timedelta(days=days)

    start_date_str = start_date.strftime("%Y%m%d")
    end_date_str = end_date.strftime("%Y%m%d")

    print(f"\n📅 日期范围：{start_date_str} ~ {end_date_str}")

    # 主要指数代码列表（AKShare 格式）
    index_codes = {
        "sh000001": "上证指数",
        "sh000016": "上证 50",
        "sh000300": "沪深 300",
        "sh000905": "中证 500",
        "sz399001": "深证成指",
        "sz399005": "中小板指",
        "sz399006": "创业板指",
    }

    total_inserted = 0
    success_count = 0
    error_count = 0

    print(f"\n🚀 开始下载，共 {len(index_codes)} 个指数...")

    for symbol, name in index_codes.items():
        print(f"\n[{success_count + error_count + 1}/{len(index_codes)}] {symbol} - {name}")

        df = fetch_index_daily(symbol, start_date_str, end_date_str)

        if df is not None and len(df) > 0:
            inserted = save_to_mongodb(db, df, symbol)
            total_inserted += inserted
            success_count += 1
            print(f"  ✅ 插入 {inserted}/{len(df)} 条记录")
        else:
            error_count += 1
            print(f"  ❌ 无数据")

        time.sleep(0.5)  # 避免限流

    print("\n" + "=" * 70)
    print(f"🎉 指数数据下载完成！")
    print(f"   成功：{success_count}/{len(index_codes)} 个")
    print(f"   失败：{error_count} 个")
    print(f"   新增：{total_inserted} 条记录")
    print("=" * 70)


if __name__ == "__main__":
    print(f"\n🦞 龙虾 41 号 - AKShare 指数数据下载")
    print(f"📅 下载最近 365 天的指数数据")
    print("=" * 70 + "\n")

    # 连接 MongoDB
    db = connect_mongodb()
    print(f"✅ MongoDB 连接成功\n")

    # 下载指数数据
    fetch_all_index_data(db, 365)

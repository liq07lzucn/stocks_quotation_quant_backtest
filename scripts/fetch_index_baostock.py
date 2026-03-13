#!/home/qiangge/.conda/envs/myenv/bin/python3
"""
使用 Baostock 下载指数数据
支持：沪深 300、上证 50、中证 500 成分股等

用法:
    python3 fetch_index_baostock.py
"""

import os
import sys
from datetime import datetime, timedelta
from pymongo import MongoClient
import baostock as bs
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


def fetch_hs300_stocks():
    """获取沪深 300 成分股"""
    print("\n📋 获取沪深 300 成分股...")
    rs = bs.query_hs300_stocks()
    stocks = []
    while rs.next():
        row = rs.get_row_data()
        if row:
            stocks.append({
                "code": row[0],
                "name": row[1] if len(row) > 1 else "",
            })
    print(f"✅ 获取到 {len(stocks)} 只沪深 300 成分股")
    return stocks


def fetch_sz50_stocks():
    """获取上证 50 成分股"""
    print("\n📋 获取上证 50 成分股...")
    rs = bs.query_sz50_stocks()
    stocks = []
    while rs.next():
        row = rs.get_row_data()
        if row:
            stocks.append({
                "code": row[0],
                "name": row[1] if len(row) > 1 else "",
            })
    print(f"✅ 获取到 {len(stocks)} 只上证 50 成分股")
    return stocks


def fetch_zz500_stocks():
    """获取中证 500 成分股"""
    print("\n📋 获取中证 500 成分股...")
    rs = bs.query_zz500_stocks()
    stocks = []
    while rs.next():
        row = rs.get_row_data()
        if row:
            stocks.append({
                "code": row[0],
                "name": row[1] if len(row) > 1 else "",
            })
    print(f"✅ 获取到 {len(stocks)} 只中证 500 成分股")
    return stocks


def save_index_constituents(db, index_name, stocks):
    """保存指数成分股到 MongoDB"""
    if not stocks:
        return 0

    col = db["index_constituents"]
    inserted = 0

    for stock in stocks:
        try:
            record = {
                "index_name": index_name,
                "code": stock["code"],
                "name": stock["name"],
                "_created_at": datetime.now(),
            }

            result = col.update_one(
                {"index_name": index_name, "code": stock["code"]},
                {"$set": record},
                upsert=True,
            )
            if result.upserted_id:
                inserted += 1
        except Exception as e:
            print(f"❌ 保存失败：{e}")

    return inserted


def fetch_all_index_data(db):
    """批量获取指数成分股数据"""
    print("\n" + "=" * 70)
    print("📊 使用 Baostock 下载指数成分股数据")
    print("=" * 70)

    # 登录 Baostock
    print("\n📋 登录 Baostock...")
    bs.login()
    print("✅ 登录成功")

    total_inserted = 0

    # 获取沪深 300 成分股
    hs300_stocks = fetch_hs300_stocks()
    if hs300_stocks:
        inserted = save_index_constituents(db, "沪深 300", hs300_stocks)
        total_inserted += inserted
        print(f"  ✅ 保存 {inserted} 条记录")

    time.sleep(0.5)

    # 获取上证 50 成分股
    sz50_stocks = fetch_sz50_stocks()
    if sz50_stocks:
        inserted = save_index_constituents(db, "上证 50", sz50_stocks)
        total_inserted += inserted
        print(f"  ✅ 保存 {inserted} 条记录")

    time.sleep(0.5)

    # 获取中证 500 成分股
    zz500_stocks = fetch_zz500_stocks()
    if zz500_stocks:
        inserted = save_index_constituents(db, "中证 500", zz500_stocks)
        total_inserted += inserted
        print(f"  ✅ 保存 {inserted} 条记录")

    # 登出
    bs.logout()

    print("\n" + "=" * 70)
    print(f"🎉 指数成分股数据下载完成！")
    print(f"   新增：{total_inserted} 条记录")
    print("=" * 70)


if __name__ == "__main__":
    print(f"\n🦞 龙虾 41 号 - Baostock 指数数据下载")
    print(f"📅 下载指数成分股数据")
    print("=" * 70 + "\n")

    # 连接 MongoDB
    db = connect_mongodb()
    print(f"✅ MongoDB 连接成功\n")

    # 下载指数数据
    fetch_all_index_data(db)

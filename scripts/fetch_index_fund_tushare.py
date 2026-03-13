#!/home/qiangge/.conda/envs/myenv/bin/python3
"""
使用 Tushare 下载指数和基金数据
支持：上证指数、深证成指、ETF、LOF 等

用法:
    python3 fetch_index_fund_tushare.py [token]
    python3 fetch_index_fund_tushare.py your_token_here
"""
import os
import sys
import time
from datetime import datetime
from datetime import timedelta

import tushare as ts
from pymongo import MongoClient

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

# Tushare Token（从 https://tushare.pro/user/token 获取）
TUSHARE_TOKEN = os.getenv("TUSHARE_TOKEN", "your_token_here")


def connect_mongodb():
    """连接 MongoDB"""
    uri = f"mongodb://{MONGO_CONFIG['username']}:{MONGO_CONFIG['password']}@{MONGO_CONFIG['host']}:{MONGO_CONFIG['port']}/"
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    db = client[MONGO_CONFIG["database"]]
    return db


def get_index_list(pro):
    """获取指数列表"""
    print("\n📋 获取指数列表...")
    try:
        df = pro.index_classify()
        print(f"✅ 获取到 {len(df)} 个指数分类")
        return df
    except Exception as e:
        print(f"❌ 获取指数列表失败：{e}")
        return None


def fetch_index_daily(pro, ts_code, start_date, end_date):
    """获取指数日线数据"""
    try:
        df = pro.index_daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
        return df
    except Exception as e:
        print(f"❌ 获取 {ts_code} 数据失败：{e}")
        return None


def fetch_fund_daily(pro, ts_code, start_date, end_date):
    """获取基金日线数据"""
    try:
        df = pro.fund_daily(ts_code=ts_code, start_date=start_date, end_date=end_date)
        return df
    except Exception as e:
        print(f"❌ 获取 {ts_code} 数据失败：{e}")
        return None


def save_to_mongodb(db, collection_name, records):
    """保存数据到 MongoDB"""
    if not records:
        return 0

    col = db[collection_name]
    inserted = 0

    for record in records:
        try:
            result = col.update_one(
                {"ts_code": record["ts_code"], "trade_date": record["trade_date"]},
                {"$set": record},
                upsert=True,
            )
            if result.upserted_id:
                inserted += 1
        except Exception as e:
            print(f"❌ 保存失败：{e}")

    return inserted


def fetch_all_index_data(pro, db, days=365):
    """批量获取指数数据"""
    print("\n" + "=" * 70)
    print("📊 使用 Tushare 下载指数数据")
    print("=" * 70)

    # 日期范围
    end_date = datetime.now() - timedelta(days=1)
    start_date = end_date - timedelta(days=days)

    start_date_str = start_date.strftime("%Y%m%d")
    end_date_str = end_date.strftime("%Y%m%d")

    print(f"\n📅 日期范围：{start_date_str} ~ {end_date_str}")

    # 主要指数代码列表
    index_codes = [
        "000001.SH",  # 上证指数
        "000016.SH",  # 上证 50
        "000300.SH",  # 沪深 300
        "000905.SH",  # 中证 500
        "399001.SZ",  # 深证成指
        "399005.SZ",  # 中小板指
        "399006.SZ",  # 创业板指
    ]

    col = db["index_table"]
    total_inserted = 0

    print(f"\n🚀 开始下载，共 {len(index_codes)} 个指数...")

    for i, ts_code in enumerate(index_codes, 1):
        print(f"[{i}/{len(index_codes)}] {ts_code}", end=" ")

        df = fetch_index_daily(pro, ts_code, start_date_str, end_date_str)

        if df is not None and len(df) > 0:
            records = df.to_dict("records")
            inserted = save_to_mongodb(db, "index_table", records)
            total_inserted += inserted
            print(f"✅ 插入 {inserted}/{len(records)} 条")
        else:
            print("❌ 无数据")

        time.sleep(0.1)  # 避免限流

    print("\n" + "=" * 70)
    print(f"🎉 指数数据下载完成！")
    print(f"   新增：{total_inserted} 条记录")
    print("=" * 70)


def fetch_all_fund_data(pro, db, days=365):
    """批量获取基金数据"""
    print("\n" + "=" * 70)
    print("📊 使用 Tushare 下载基金数据")
    print("=" * 70)

    # 日期范围
    end_date = datetime.now() - timedelta(days=1)
    start_date = end_date - timedelta(days=days)

    start_date_str = start_date.strftime("%Y%m%d")
    end_date_str = end_date.strftime("%Y%m%d")

    print(f"\n📅 日期范围：{start_date_str} ~ {end_date_str}")

    # 获取基金列表
    print("\n📋 获取基金列表...")
    try:
        fund_df = pro.fund_basic()
        fund_codes = fund_df["ts_code"].tolist()
        print(f"✅ 获取到 {len(fund_codes)} 只基金")
    except Exception as e:
        print(f"❌ 获取基金列表失败：{e}")
        return

    col = db["fund_table"]
    total_inserted = 0
    success_count = 0
    error_count = 0

    print(f"\n🚀 开始下载，共 {len(fund_codes)} 只基金...")

    for i, ts_code in enumerate(fund_codes[:100], 1):  # 先测试前 100 只
        print(f"[{i}/100] {ts_code}", end=" ")

        df = fetch_fund_daily(pro, ts_code, start_date_str, end_date_str)

        if df is not None and len(df) > 0:
            records = df.to_dict("records")
            inserted = save_to_mongodb(db, "fund_table", records)
            total_inserted += inserted
            success_count += 1
            print(f"✅ 插入 {inserted}/{len(records)} 条")
        else:
            error_count += 1
            print("❌ 无数据")

        time.sleep(0.1)  # 避免限流

    print("\n" + "=" * 70)
    print(f"🎉 基金数据下载完成！")
    print(f"   成功：{success_count} 只")
    print(f"   失败：{error_count} 只")
    print(f"   新增：{total_inserted} 条记录")
    print("=" * 70)


if __name__ == "__main__":
    # 获取 Token
    if len(sys.argv) > 1:
        token = sys.argv[1]
    else:
        token = TUSHARE_TOKEN

    if token == "your_token_here":
        print("\n❌ 请提供 Tushare Token")
        print("   获取方式：https://tushare.pro/user/token")
        print("   用法：python3 fetch_index_fund_tushare.py your_token_here")
        sys.exit(1)

    # 初始化 Tushare
    ts.set_token(token)
    pro = ts.pro_api()

    print(f"\n🦞 龙虾 41 号 - Tushare 数据下载")
    print(f"📅 下载最近 365 天的指数和基金数据")
    print("=" * 70 + "\n")

    # 连接 MongoDB
    db = connect_mongodb()
    print(f"✅ MongoDB 连接成功\n")

    # 下载指数数据
    fetch_all_index_data(pro, db, 365)

    # 下载基金数据
    fetch_all_fund_data(pro, db, 365)

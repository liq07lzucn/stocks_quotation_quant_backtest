#!/home/qiangge/.conda/envs/myenv/bin/python3
"""
获取 ETF 基金数据
支持断点续传、失败重试

用法:
    python3 fetch_etf_data.py [days]
    python3 fetch_etf_data.py 365  # 下载最近 365 天数据
"""
import os
import random
import sys
import time
from datetime import datetime
from datetime import timedelta

import baostock as bs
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


def connect_mongodb():
    """连接 MongoDB"""
    uri = f"mongodb://{MONGO_CONFIG['username']}:{MONGO_CONFIG['password']}@{MONGO_CONFIG['host']}:{MONGO_CONFIG['port']}/"
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    db = client[MONGO_CONFIG["database"]]
    return db


def get_etf_list():
    """
    获取 ETF 基金列表

    返回:
        list: ETF 代码列表
    """
    # 查询 ETF 基本信息
    rs = bs.query_etf_info(day=datetime.now().strftime("%Y-%m-%d"))
    etf_codes = []

    if rs.error_code == "0":
        while rs.next():
            row = rs.get_row_data()
            if row:
                code = row[0]  # ETF 代码
                # 转换为 Baostock 格式 (sh.510300)
                if code.startswith("5") or code.startswith("1"):
                    if code.startswith("51") or code.startswith("50"):
                        bs_code = f"sh.{code}"
                    else:
                        bs_code = f"sz.{code}"
                    etf_codes.append(bs_code)
        print(f"✅ 获取到 {len(etf_codes)} 只 ETF 基金")
    else:
        print(f"❌ 获取 ETF 列表失败：{rs.error_msg}")

    return etf_codes


def fetch_etf_daily_data(etf_code, start_date, end_date):
    """
    获取 ETF 日线数据

    Args:
        etf_code: ETF 代码（带市场前缀）
        start_date: 开始日期 (YYYY-MM-DD)
        end_date: 结束日期 (YYYY-MM-DD)

    Returns:
        list: 日线数据列表
    """
    try:
        rs = bs.query_etf_k_data(
            etf_code,
            start_date=start_date,
            end_date=end_date,
            frequency="d",
            adjustflag="3",  # 不复权
        )

        records = []
        while rs.next():
            row = rs.get_row_data()
            if row and len(row) >= 11:
                (
                    trade_date,
                    open_p,
                    high,
                    low,
                    close,
                    preclose,
                    change,
                    pctchg,
                    volume,
                    amount,
                    turnoverrate,
                ) = row[:11]

                # 跳过停牌日（close 为空）
                if not close or close == "":
                    continue

                record = {
                    "code": etf_code.replace("sh.", "").replace("sz.", ""),
                    "market": "sh" if etf_code.startswith("sh.") else "sz",
                    "date": trade_date.replace("-", ""),
                    "open": float(open_p) if open_p else 0,
                    "high": float(high) if high else 0,
                    "low": float(low) if low else 0,
                    "close": float(close) if close else 0,
                    "preclose": float(preclose) if preclose else 0,
                    "change": float(change) if change else 0,
                    "pctchg": float(pctchg) if pctchg else 0,
                    "volume": float(volume) if volume else 0,
                    "amount": float(amount) if amount else 0,
                    "turnoverrate": float(turnoverrate) if turnoverrate else 0,
                    "_created_at": datetime.now(),
                }
                records.append(record)

        return records
    except Exception as e:
        print(f"❌ 获取 {etf_code} 数据失败：{e}")
        return []


def fetch_all_etf_data(days=365):
    """
    批量获取 ETF 数据

    Args:
        days: 下载最近 N 天的数据
    """
    print("=" * 70)
    print("🚀 使用 Baostock 下载 ETF 基金数据")
    print("=" * 70)
    print(f"\n⚠️  下载 ETF 数据需要较长时间（约 30-60 分钟）")
    print(f"   下载最近 {days} 天的数据")

    # 连接 MongoDB
    db = connect_mongodb()
    print(f"\n✅ MongoDB 连接成功")

    # 日期范围（结束日期用昨天，因为今天可能还没数据）
    end_date = datetime.now() - timedelta(days=1)
    start_date = end_date - timedelta(days=days)

    start_date_str = start_date.strftime("%Y-%m-%d")
    end_date_str = end_date.strftime("%Y-%m-%d")

    print(
        f"\n📅 日期范围：{start_date.strftime('%Y-%m-%d')} ~ {end_date.strftime('%Y-%m-%d')}"
    )

    # 登录 Baostock
    print("\n📋 登录 Baostock...")
    bs.login()
    print("✅ 登录成功")

    # 获取 ETF 列表
    print("\n📋 获取 ETF 列表...")
    etf_codes = get_etf_list()
    if not etf_codes:
        print("❌ 无法获取 ETF 列表，退出")
        return

    # 获取已有数据
    col = db["etf_table"]
    existing_dates = set(col.distinct("date"))
    existing_codes = set(col.distinct("code"))

    # 读取失败 ETF 列表（避免重复重试）
    fail_col = db["etf_failures"]
    failed_etfs = set(fail_col.distinct("code"))

    # 读取无数据 ETF 列表（连续 N 次无数据则跳过）
    nodata_col = db["etf_nodata"]
    nodata_etfs = set(nodata_col.distinct("code"))
    if nodata_etfs:
        print(f"⚠️  发现 {len(nodata_etfs)} 只历史无数据 ETF，将跳过")

    if failed_etfs:
        print(f"⚠️  发现 {len(failed_etfs)} 只历史 API 失败 ETF，将跳过")

    print(f"📊 当前已有 {len(existing_dates)} 天数据，{len(existing_codes)} 只 ETF")

    # 下载数据
    total_inserted = 0
    success_count = 0
    error_count = 0
    skip_existing_count = 0
    skip_failed_count = 0
    start_time = time.time()

    print(f"\n🚀 开始下载，共 {len(etf_codes)} 只 ETF...")
    print("=" * 70)

    for i, etf_code in enumerate(etf_codes, 1):
        # 每 50 只 ETF 显示进度统计
        if i % 50 == 0:
            elapsed = time.time() - start_time
            rate = i / elapsed if elapsed > 0 else 0
            eta = (len(etf_codes) - i) / rate if rate > 0 else 0
            print(f"\n{'='*70}")
            print(f"📊 进度：{i}/{len(etf_codes)} ({i/len(etf_codes)*100:.1f}%)")
            print(f"   已处理：{i} 只")
            print(f"   成功：{success_count} 只 ({success_count/i*100:.1f}%)")
            print(f"   跳过 (已有数据): {skip_existing_count} 只")
            print(f"   跳过 (失败/无数据): {skip_failed_count} 只")
            print(f"   新增记录：{total_inserted} 条")
            print(f"   速率：{rate:.1f} 只/秒")
            print(f"   预计剩余：{eta/60:.1f} 分钟")
            print(f"{'='*70}\n")

        code = etf_code.replace("sh.", "").replace("sz.", "")
        print(f"[{i:4d}/{len(etf_codes)}] {code}", end=" ")

        # 检查是否在失败列表中
        if code in failed_etfs:
            fail_info = fail_col.find_one({"code": code})
            fail_reason = fail_info.get("reason", "") if fail_info else ""

            if fail_reason == "api_error":
                print("⏭️ 历史 API 失败，跳过")
                continue

        # 检查是否在无数据列表中
        if code in nodata_etfs:
            print("⏭️ 历史无数据，跳过")
            continue

        # 检查是否已有数据
        existing_count = col.count_documents({"code": code})
        if existing_count > 100:  # 如果已有较多数据，跳过
            print(f"⏭️ 已有 {existing_count} 条，跳过")
            success_count += 1
            skip_existing_count += 1
            continue

        # 获取 ETF 数据（指数退避重试机制）
        records = None
        max_retries = 5
        base_delay = 2  # 基础延时 2 秒

        api_error = False

        for retry in range(max_retries):
            try:
                records = fetch_etf_daily_data(etf_code, start_date_str, end_date_str)
                if records:
                    if retry > 0:
                        print(f"✅ 重试成功 (第{retry+1}次)")
                    break
                # 无数据时，指数退避：2s, 4s, 8s, 16s, 32s
                delay = base_delay * (2**retry)
                print(
                    f"⏳ 无数据，等待{delay}秒 (重试{retry+1}/{max_retries})",
                    flush=True,
                )
                time.sleep(delay)
            except Exception as e:
                # 错误时，指数退避 + 随机抖动
                delay = base_delay * (2**retry) + random.uniform(0, 1)
                error_msg = str(e)[:50]  # 限制错误信息长度
                print(
                    f"⚠️ 重试{retry+1}/{max_retries}: {error_msg} ({delay:.1f}秒)",
                    flush=True,
                )
                time.sleep(delay)
                api_error = True  # 标记为 API 错误

        if not records:
            if api_error:
                # API 错误才加入失败列表
                print(f"❌ API 错误，加入失败列表")
                fail_col.update_one(
                    {"code": code},
                    {
                        "$set": {
                            "code": code,
                            "failed_at": datetime.now(),
                            "reason": "api_error",
                            "error_type": "baostock_api_error",
                        }
                    },
                    upsert=True,
                )
                skip_failed_count += 1
            else:
                # 无数据：记录无数据次数，连续 N 次后跳过
                nodata_info = nodata_col.find_one({"code": code})
                nodata_count = nodata_info.get("count", 0) if nodata_info else 0
                nodata_count += 1

                if nodata_count >= 3:
                    # 连续 3 次无数据，加入跳过列表
                    nodata_col.update_one(
                        {"code": code},
                        {
                            "$set": {
                                "code": code,
                                "count": nodata_count,
                                "last_attempt": datetime.now(),
                                "reason": "confirmed_no_data",
                            }
                        },
                        upsert=True,
                    )
                    print(f"❌ 无数据 (连续{nodata_count}次)，加入跳过列表")
                    skip_failed_count += 1
                else:
                    # 记录无数据次数，下次还尝试
                    nodata_col.update_one(
                        {"code": code},
                        {
                            "$set": {
                                "code": code,
                                "count": nodata_count,
                                "last_attempt": datetime.now(),
                                "reason": "temporary_no_data",
                            }
                        },
                        upsert=True,
                    )
                    print(f"❌ 无数据 (第{nodata_count}次/共 3 次)")
            error_count += 1
            continue

        # 插入数据库（使用 upsert 避免重复）
        try:
            inserted = 0
            for record in records:
                result = col.update_one(
                    {"code": record["code"], "date": record["date"]},
                    {"$set": record},
                    upsert=True,
                )
                if result.upserted_id:
                    inserted += 1

            print(f"✅ 插入 {inserted}/{len(records)} 条新记录")
            total_inserted += inserted
            success_count += 1

            # 如果之前在失败列表中，移除
            if code in failed_etfs:
                fail_col.delete_one({"code": code})
                print(f"  ✅ 从失败列表中移除")

            # 如果之前在无数据列表中，移除
            if code in nodata_etfs:
                nodata_col.delete_one({"code": code})
                print(f"  ✅ 从无数据列表中移除")
        except Exception as e:
            print(f"❌ 插入失败：{e}")
            error_count += 1

        # 每 10 只 ETF 显示进度
        if i % 10 == 0:
            print(f"\n📊 进度：{i}/{len(etf_codes)}，已插入 {total_inserted} 条记录")

        # 稳定下载：每只 ETF 后延时 1 秒（避免 API 限流）
        time.sleep(1)

    # 登出
    bs.logout()

    # 统计失败 ETF
    total_failed = fail_col.count_documents({})
    total_nodata = nodata_col.count_documents({})

    print("\n" + "=" * 70)
    print(f"🎉 完成！")
    print(f"   成功：{success_count} 只")
    print(f"   失败：{error_count} 只")
    print(f"   新增：{total_inserted} 条记录")
    print(f"   API 失败列表：{total_failed} 只 ETF（下次将跳过）")
    print(f"   无数据跳过列表：{total_nodata} 只 ETF（连续 3 次无数据）")
    print("=" * 70)


if __name__ == "__main__":
    # 默认下载最近 1 年数据
    days = int(sys.argv[1]) if len(sys.argv) > 1 else 365

    print(f"\n🦞 龙虾 41 号 ETF 数据下载")
    print(f"📅 下载最近 {days} 天的 ETF 数据")
    print("=" * 70 + "\n")

    fetch_all_etf_data(days)

#!/usr/bin/env python3
"""
使用 Baostock 下载 A 股历史数据（免费无需权限）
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

# 加载环境变量
from dotenv import load_dotenv

load_dotenv()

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


def get_latest_trade_date(db, code):
    """
    获取某只股票在 MongoDB 中的最新交易日期

    Args:
        db: MongoDB 数据库
        code: 股票代码

    Returns:
        str: 最新交易日期 (YYYY-MM-DD)，如果没有数据返回 None
    """
    col = db["stocks_table"]
    result = col.find_one({"code": code}, sort=[("date", -1)], projection={"date": 1})
    if result and "date" in result:
        # 将 YYYYMMDD 转换为 YYYY-MM-DD
        date_str = str(result["date"])
        if len(date_str) == 8:
            return f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:]}"
        return date_str
    return None


def fetch_daily_data(code, start_date, end_date):
    """获取单只股票的日线数据"""
    try:
        rs = bs.query_history_k_data_plus(
            f"sh.{code}" if code.startswith("6") else f"sz.{code}",
            "date,open,high,low,close,volume,amount,preclose,pctChg",
            start_date=start_date,
            end_date=end_date,
            frequency="d",
            adjustflag="3",  # 不复权
        )

        records = []
        while (rs.error_code == "0") and rs.next():
            row = rs.get_row_data()
            trade_date, open_p, high, low, close, vol, amt, preclose, pct_chg = row
            change = float(close) - float(preclose) if close and preclose else 0

            # 跳过停牌日（close 为空）
            if not close or close == "":
                continue

            record = {
                "code": code,
                "name": "",
                "date": trade_date.replace("-", ""),
                "open": float(open_p) if open_p else 0,
                "high": float(high) if high else 0,
                "low": float(low) if low else 0,
                "close": float(close) if close else 0,
                "pre_close": float(preclose) if preclose else 0,
                "change": float(change) if change else 0,
                "pct_chg": float(pct_chg) if pct_chg else 0,
                "vol": float(vol) if vol else 0,
                "amount": float(amt) if amt else 0,
                "_created_at": datetime.utcnow(),
            }
            records.append(record)

        return records
    except Exception as e:
        print(f"❌ 获取 {code} 数据失败：{e}")
        return []


def get_stock_list_from_mongodb(db):
    """从 MongoDB 的 co_stocks 集合获取股票列表"""
    try:
        codes = db["co_stocks"].distinct("code")
        print(f"✅ 从 MongoDB 获取到 {len(codes)} 只股票")
        return codes
    except Exception as e:
        print(f"❌ 获取股票列表失败：{e}")
        return []


def get_stock_list():
    """获取股票列表（备用方法）"""
    try:
        rs = bs.query_all_stock(day=datetime.now().strftime("%Y-%m-%d"))
        codes = []
        while (rs.error_code == "0") and rs.next():
            row = rs.get_row_data()
            code = row[0]
            if code.startswith("sh.") or code.startswith("sz."):
                codes.append(code.split(".")[1])
        if codes:
            print(f"✅ 从 Baostock 获取到 {len(codes)} 只股票")
        return codes
    except Exception as e:
        print(f"⚠️  Baostock 获取股票列表失败：{e}")
        return []


def fetch_all_stocks(days=365):
    """
    下载全市场股票历史数据
    days: 下载多少天的数据
    """
    print("=" * 70)
    print("🚀 使用 Baostock 下载 A 股历史数据（最近 1 年）")
    print("=" * 70)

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

    # 获取股票列表（优先从 MongoDB 获取）
    print("\n📋 获取股票列表...")
    codes = get_stock_list_from_mongodb(db)
    if not codes:
        codes = get_stock_list()
    if not codes:
        print("❌ 无法获取股票列表，退出")
        return

    # 过滤特殊股票（ST、*ST、退市股、指数、ETF、基金等）
    print("\n📋 过滤特殊股票...")
    filtered_codes = []
    # 只保留 A 股代码 (60/00/30 开头)
    # 过滤掉：指数 (399/000)、基金/ETF (50/15/16)、ST 股等
    skip_keywords = ["退", "指数", "ETF", "基金", "LOF", "ST"]

    # 获取股票名称
    co_col = db["co_stocks"]
    skip_count = 0
    skip_details = {}  # 记录每种类型的跳过数量

    for code in codes:
        # 从 MongoDB 获取股票信息
        stock_info = co_col.find_one({"code": code})
        if stock_info:
            name = stock_info.get("name", "")
            list_status = stock_info.get("list_status", "L")

            # 检查是否退市
            if list_status != "L":
                skip_count += 1
                skip_details["退市股"] = skip_details.get("退市股", 0) + 1
                continue

            # 只保留 A 股代码 (60/00/30 开头)
            if not (
                code.startswith("60") or code.startswith("00") or code.startswith("30")
            ):
                skip_count += 1
                if code.startswith("399") or code.startswith("000"):
                    skip_details["指数"] = skip_details.get("指数", 0) + 1
                elif (
                    code.startswith("50")
                    or code.startswith("15")
                    or code.startswith("16")
                ):
                    skip_details["基金/ETF"] = skip_details.get("基金/ETF", 0) + 1
                else:
                    skip_details["其他"] = skip_details.get("其他", 0) + 1
                continue

            # 检查是否包含跳过关键词
            should_skip = False
            matched_keyword = None
            for keyword in skip_keywords:
                if keyword in name:
                    should_skip = True
                    matched_keyword = keyword
                    break

            if should_skip:
                skip_count += 1
                key = f"含{matched_keyword}"
                skip_details[key] = skip_details.get(key, 0) + 1
                continue

            filtered_codes.append(code)
        else:
            # MongoDB 中没有信息，保留
            filtered_codes.append(code)

    print(
        f"✅ 过滤完成：{len(codes)} → {len(filtered_codes)} 只（跳过 {skip_count} 只特殊股票）"
    )
    print("📊 过滤详情:")
    for skip_type, count in sorted(
        skip_details.items(), key=lambda x: x[1], reverse=True
    ):
        print(f"   - {skip_type}: {count} 只")
    codes = filtered_codes

    # 获取已有数据
    col = db["stocks_table"]
    existing_dates = set(col.distinct("date"))
    existing_codes = set(col.distinct("code"))

    # 读取失败股票列表（避免重复重试）
    fail_col = db["fetch_failures"]
    failed_stocks = set(fail_col.distinct("code"))

    # 读取无数据股票列表（连续 N 次无数据则跳过）
    nodata_col = db["fetch_nodata"]
    nodata_stocks = set(nodata_col.distinct("code"))
    if nodata_stocks:
        print(f"⚠️  发现 {len(nodata_stocks)} 只历史无数据股票，将跳过")

    if failed_stocks:
        print(f"⚠️  发现 {len(failed_stocks)} 只历史 API 失败股票，将跳过")

    print(f"📊 当前已有 {len(existing_dates)} 天数据，{len(existing_codes)} 只股票")

    # 下载数据
    total_inserted = 0
    success_count = 0
    error_count = 0
    skip_existing_count = 0
    skip_failed_count = 0
    incremental_count = 0  # 增量下载的股票数
    start_time = time.time()

    print(f"\n🚀 开始下载，共 {len(codes)} 只股票...")
    print("=" * 70)

    for i, code in enumerate(codes, 1):
        # 每 100 只股票显示进度统计
        if i % 100 == 0:
            elapsed = time.time() - start_time
            rate = i / elapsed if elapsed > 0 else 0
            eta = (len(codes) - i) / rate if rate > 0 else 0
            print(f"\n{'='*70}")
            print(f"📊 进度：{i}/{len(codes)} ({i/len(codes)*100:.1f}%)")
            print(f"   已处理：{i} 只")
            print(f"   成功：{success_count} 只 ({success_count/i*100:.1f}%)")
            print(f"   跳过 (已有数据): {skip_existing_count} 只")
            print(f"   跳过 (失败/无数据): {skip_failed_count} 只")
            print(f"   增量更新：{incremental_count} 只")
            print(f"   新增记录：{total_inserted} 条")
            print(f"   速率：{rate:.1f} 只/秒")
            print(f"   预计剩余：{eta/60:.1f} 分钟")
            print(f"{'='*70}\n")

        print(f"[{i:4d}/{len(codes)}] {code}", end=" ")

        # 检查是否在失败列表中（只跳过 API 错误的股票）
        if code in failed_stocks:
            fail_info = fail_col.find_one({"code": code})
            fail_reason = fail_info.get("reason", "") if fail_info else ""

            if fail_reason == "api_error":
                print(f"⏭️ 历史 API 失败，跳过")
                skip_failed_count += 1
                continue

        # 检查是否在无数据列表中（跳过已确认无数据的股票）
        if code in nodata_stocks:
            print(f"⏭️ 历史无数据，跳过")
            skip_failed_count += 1
            continue

        # 🎯 智能增量下载：查询该股票的最新日期
        latest_date = get_latest_trade_date(db, code)
        current_start_str = start_date_str  # 默认使用完整日期范围

        if latest_date:
            # 已有数据，计算需要下载的日期范围
            latest_dt = datetime.strptime(latest_date, "%Y-%m-%d")
            days_diff = (end_date - latest_dt).days

            if days_diff <= 0:
                # 数据已是最新，跳过
                print(f"✅ 已是最新 ({latest_date})，跳过")
                success_count += 1
                skip_existing_count += 1
                continue
            elif days_diff <= 10:
                # 只需下载少量数据，使用增量模式
                incremental_start = latest_dt + timedelta(days=1)
                incremental_start_str = incremental_start.strftime("%Y-%m-%d")
                print(f"🔄 增量下载 ({incremental_start_str} ~ {end_date_str})", end=" ")
                incremental_count += 1
                # 更新下载日期范围
                current_start_str = incremental_start_str
            else:
                # 缺失数据较多，重新下载完整数据
                print(f"📥 下载缺失数据 ({days_diff}天)", end=" ")
        else:
            # 新股票，下载完整历史
            print(f"🆕 新股票", end=" ")

        # 获取日线数据（指数退避重试机制）
        records = None
        max_retries = 3  # 最多重试 3 次
        base_delay = 2  # 基础延时 2 秒

        api_error = False

        for retry in range(max_retries):
            try:
                records = fetch_daily_data(code, current_start_str, end_date_str)
                if records:
                    if retry > 0:
                        print(f"✅ 重试成功 (第{retry+1}次)")
                    break
                # 无数据时，指数退避：2s, 4s, 8s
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

        # 获取股票名称
        rs = bs.query_stock_basic(code)
        name = ""
        if (rs.error_code == "0") and rs.next():
            name = rs.get_row_data()[1]  # 股票名称

        # 补充股票名称
        for record in records:
            record["name"] = name

        # 插入数据库（使用 upsert 避免重复）
        try:
            inserted = 0
            for record in records:
                result = col.update_one(
                    {"code": code, "date": record["date"]},
                    {"$set": record},
                    upsert=True,
                )
                if result.upserted_id:
                    inserted += 1

            print(f"  ✅ 插入 {inserted}/{len(records)} 条新记录")
            total_inserted += inserted
            success_count += 1

            # 如果之前在失败列表中，移除
            if code in failed_stocks:
                fail_col.delete_one({"code": code})
                print(f"  ✅ 从失败列表中移除")

            # 如果之前在无数据列表中，移除
            if code in nodata_stocks:
                nodata_col.delete_one({"code": code})
                print(f"  ✅ 从无数据列表中移除")
        except Exception as e:
            print(f"  ❌ 插入失败：{e}")
            error_count += 1

        # 每 100 只股票显示进度
        if i % 100 == 0:
            print(f"\n📊 进度：{i}/{len(codes)}，已插入 {total_inserted} 条记录")

        # 稳定下载：每只股票后延时 1.5 秒（避免 API 限流）
        time.sleep(1.5)

    # 登出
    bs.logout()

    # 统计失败股票和无数据股票
    total_failed = fail_col.count_documents({})
    total_nodata = nodata_col.count_documents({})

    print("\n" + "=" * 70)
    print(f"🎉 完成！")
    print(f"   成功：{success_count} 只")
    print(f"   失败：{error_count} 只")
    print(f"   新增：{total_inserted} 条记录")
    print(f"   增量更新：{incremental_count} 只")
    print(f"   API 失败列表：{total_failed} 只股票（下次将跳过）")
    print(f"   无数据跳过列表：{total_nodata} 只股票（连续 3 次无数据）")
    print("=" * 70)

    # 最终统计
    print("\n📊 最终数据状态:")
    total_count = col.count_documents({})
    date_count = len(col.distinct("date"))
    code_count = len(col.distinct("code"))
    print(f"  总记录数：{total_count:,}")
    print(f"  日期数：{date_count}")
    print(f"  股票数：{code_count}")


if __name__ == "__main__":
    # 支持命令行参数
    incremental_mode = "--incremental" in sys.argv or "-i" in sys.argv
    
    if incremental_mode:
        print(f"\n🚀 智能增量下载模式")
        print(f"   只下载缺失的数据，自动跳过已更新的股票\n")
        fetch_all_stocks(days=10)  # 增量模式默认下载最近 10 天
    else:
        days = int(sys.argv[1]) if len(sys.argv) > 1 else 365
        print(f"\n⚠️  下载全市场数据需要较长时间（约 1-2 小时）")
        print(f"   下载最近 {days} 天的数据\n")
        fetch_all_stocks(days=days)

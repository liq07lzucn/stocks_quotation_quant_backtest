#!/home/qiangge/.conda/envs/myenv/bin/python3
"""
保存 A 股公告元数据到 MongoDB（方案 B 阶段 1）

功能:
- ✅ 使用 AKShare 查询巨潮网公告
- ✅ 提取公告元数据（标题、日期、链接、announcementId 等）
- ✅ 保存到 MongoDB financial_reports_pdf 集合
- ❌ 不下载 PDF 文件（阶段 2 再用 Playwright 实现）

用法:
    python3 save_announcement_metadata.py [start_year] [end_year]
    python3 save_announcement_metadata.py 2020 2025  # 保存 2020-2025 年公告
"""
import os
import sys
import time
from datetime import datetime

import akshare as ak
import pandas as pd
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


def get_stock_list(db):
    """从 MongoDB 获取股票列表"""
    codes = db["co_stocks"].distinct("code")
    print(f"✅ 获取到 {len(codes)} 只股票")
    return codes


def extract_announcement_info_from_url(url):
    """
    从巨潮网公告链接中提取参数

    链接格式:
    http://www.cninfo.com.cn/new/disclosure/detail?stockCode=000001&announcementId=123456&orgId=999&announcementTime=2024-03-15

    返回:
        dict: {announcementId, orgId, stockCode, announcementTime}
    """
    from urllib.parse import urlparse, parse_qs

    if not url:
        return {}

    parsed = urlparse(url)
    params = parse_qs(parsed.query)

    return {
        "announcementId": params.get("announcementId", [""])[0],
        "orgId": params.get("orgId", [""])[0],
        "stockCode": params.get("stockCode", [""])[0],
        "announcementTime": params.get("announcementTime", [""])[0],
    }


def fetch_announcements_for_stock(code, year, quarter):
    """
    获取单只股票某年的某类公告

    参数:
        code: 股票代码
        year: 年份
        quarter: 季度 (1=年报，2=一季报，3=半年报，4=三季报)

    返回:
        list: 公告列表
    """
    # 季度映射
    quarter_map = {1: "年报", 2: "一季报", 3: "半年报", 4: "三季报"}
    category = quarter_map.get(quarter, "")

    if not category:
        return []

    # 日期范围
    start_date = f"{year}0101"
    end_date = f"{year}1231"

    try:
        # 使用 AKShare 查询
        df = ak.stock_zh_a_disclosure_report_cninfo(
            symbol=code,
            market="沪深京",
            category=category,
            start_date=start_date,
            end_date=end_date,
        )

        if df is not None and len(df) > 0:
            announcements = []
            for _, row in df.iterrows():
                # 提取 URL 参数
                url = row.get("公告链接", "")
                url_info = extract_announcement_info_from_url(url)

                # 转换公告时间为时间戳
                announcement_time_str = row.get("公告时间", "")
                try:
                    dt = datetime.strptime(announcement_time_str, "%Y-%m-%d")
                    announcement_time = int(dt.timestamp() * 1000)
                except:
                    announcement_time = 0

                # 构建公告文档
                ann_doc = {
                    "code": row.get("代码", code),
                    "name": row.get("简称", ""),
                    "announcementTitle": row.get("公告标题", ""),
                    "announcementTime": announcement_time,
                    "announcementTimeStr": announcement_time_str,
                    "announcementUrl": url,
                    "announcementId": url_info.get("announcementId", ""),
                    "orgId": url_info.get("orgId", ""),
                    "stockCode": url_info.get("stockCode", code),
                    "year": year,
                    "quarter": quarter,
                    "report_type": f"{year}年{category}",
                    "crawled_at": datetime.now(),
                }
                announcements.append(ann_doc)

            return announcements

    except Exception as e:
        print(f"    ⚠️  查询失败：{e}")

    return []


def save_announcements_to_mongodb(db, announcements):
    """
    保存公告到 MongoDB

    使用 update_one + upsert 避免重复
    """
    saved = 0
    skipped = 0

    for ann in announcements:
        try:
            # 唯一键：code + report_type
            filter_key = {"code": ann["code"], "report_type": ann["report_type"]}

            # 更新或插入
            result = db["financial_reports_pdf"].update_one(
                filter_key, {"$set": ann}, upsert=True
            )

            if result.upserted_id:
                saved += 1
            elif result.modified_count > 0:
                saved += 1
            else:
                skipped += 1

        except Exception as e:
            print(f"    ❌ 保存失败：{e}")
            skipped += 1

    return saved, skipped


def save_all_announcements(start_year=2020, end_year=None):
    """
    批量保存所有股票的公告元数据

    参数:
        start_year: 开始年份
        end_year: 结束年份（默认今年）
    """
    print("=" * 70)
    print("📋 保存 A 股公告元数据（方案 B 阶段 1）")
    print("=" * 70)

    # 连接 MongoDB
    db = connect_mongodb()
    print(f"\n✅ MongoDB 连接成功")

    # 年份范围
    if end_year is None:
        end_year = datetime.now().year

    print(f"\n📅 年份范围：{start_year} ~ {end_year}")

    # 获取股票列表
    print("\n📋 获取股票列表...")
    codes = get_stock_list(db)

    # 统计
    total_stocks = len(codes)
    total_years = end_year - start_year + 1
    total_quarters = 4
    total_tasks = total_stocks * total_years * total_quarters

    print(f"\n📊 预计处理 {total_tasks} 个任务")
    print(f"   ({total_stocks} 只股票 × {total_years} 年 × {total_quarters} 季度)")
    print("\n" + "=" * 70)

    # 开始处理
    start_time = time.time()
    total_announcements = 0
    saved = 0
    skipped = 0
    failed = 0
    completed_stocks = 0

    for code in codes:
        stock_announcements = 0

        for year in range(start_year, end_year + 1):
            for quarter in [1, 2, 3, 4]:
                # 获取公告
                announcements = fetch_announcements_for_stock(code, year, quarter)

                if announcements:
                    # 保存到 MongoDB
                    s, sk = save_announcements_to_mongodb(db, announcements)
                    saved += s
                    skipped += sk
                    total_announcements += len(announcements)
                    stock_announcements += len(announcements)

                # 每 100 只股票打印进度
                if (codes.index(code) + 1) % 100 == 0:
                    elapsed = time.time() - start_time
                    rate = (codes.index(code) + 1) / elapsed if elapsed > 0 else 0
                    eta = (
                        (total_stocks - codes.index(code) - 1) / rate if rate > 0 else 0
                    )
                    print(
                        f"\n📊 进度：{codes.index(code) + 1}/{total_stocks} 只股票，"
                        + f"已处理 {total_announcements} 份公告，"
                        + f"速率：{rate:.1f} 只/秒，剩余：{eta/60:.1f} 分钟"
                    )

        completed_stocks += 1

        # 每完成 50 只股票打印一次
        if completed_stocks % 50 == 0:
            print(f"✅ 已完成 {completed_stocks} 只股票，{total_announcements} 份公告")

        # 限速：每只股票间隔 0.1 秒
        time.sleep(0.1)

    # 总结
    elapsed = time.time() - start_time

    print("\n" + "=" * 70)
    print("📊 保存完成!")
    print(f"✅ 处理股票：{completed_stocks} 只")
    print(f"✅ 公告总数：{total_announcements} 份")
    print(f"✅ 保存成功：{saved} 份")
    print(f"⏭️  跳过重复：{skipped} 份")
    print(f"⏱️  耗时：{elapsed/60:.1f} 分钟")
    print(f"📈 平均速率：{completed_stocks/elapsed:.1f} 只股票/秒")
    print("=" * 70)

    # 验证数据
    print("\n📋 验证 MongoDB 数据...")
    total_in_db = db["financial_reports_pdf"].estimated_document_count()
    print(f"✅ financial_reports_pdf 集合共有 {total_in_db} 条记录")

    return total_announcements, saved, skipped


if __name__ == "__main__":
    # 默认保存最近 5 年
    start_year = int(sys.argv[1]) if len(sys.argv) > 1 else 2020
    end_year = int(sys.argv[2]) if len(sys.argv) > 2 else datetime.now().year

    print(f"\n🦞 龙虾 41 号 公告元数据保存")
    print(f"📅 年份：{start_year} ~ {end_year}")
    print(f"🎯 方案：B 阶段 1（只保存元数据，不下载 PDF）")
    print("=" * 70 + "\n")

    save_all_announcements(start_year, end_year)

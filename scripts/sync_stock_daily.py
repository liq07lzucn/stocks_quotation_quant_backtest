#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票数据每日增量同步脚本
=======================
作者：龙虾 41 号
日期：2026-03-13

功能:
- 从 MongoDB 读取已有股票代码
- 调用免费 API 获取最新数据
- 增量入库（避免重复）
- 支持全量/增量模式

使用:
- 手动：python sync_stock_daily.py
- Cron: 0 18 * * 1-5 /path/to/sync_stock_daily.py >> /var/log/stock_sync.log 2>&1
"""
import os
import sys
from datetime import datetime
from datetime import timedelta
from typing import Dict
from typing import List

# 添加项目路径
sys.path.insert(
    0, "/data/projects/work/50-stock_quant/stocks_quotation_quant_backtest/backend"
)

from api.stock_api_free import StockAPI, get_mongo_config_from_env
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("/var/log/stock_sync.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)


class StockSync:
    """股票数据同步器"""

    def __init__(self, mongo_config: Dict = None):
        """初始化"""
        if not mongo_config:
            env_file = "/data/projects/work/50-stock_quant/stocks_quotation_quant_backtest/.env"
            mongo_config = get_mongo_config_from_env(env_file)

        self.api = StockAPI(mongo_config)
        self.db = self.api.db
        self.collection = self.db["stocks_table"]

    def get_all_stock_codes(self) -> List[str]:
        """从 MongoDB 获取所有股票代码"""
        codes = self.collection.distinct("code")
        logger.info(f"MongoDB 中共有 {len(codes)} 只股票")
        return sorted(codes)

    def get_latest_date(self, code: str) -> str:
        """获取某只股票的最新日期"""
        doc = self.collection.find_one(
            {"code": code}, sort=[("date", -1)], projection={"date": 1}
        )
        return doc["date"] if doc else None

    def sync_single_stock(self, code: str, days: int = 5) -> int:
        """
        同步单只股票（增量）

        Args:
            code: 股票代码
            days: 同步最近 N 天数据（考虑周末和节假日）

        Returns:
            新增条数
        """
        # 获取最新日期
        latest = self.get_latest_date(code)

        if not latest:
            # 新股票，获取全部数据
            logger.info(f"{code}: 新股票，获取全量数据")
            klines = self.api.get_sina_daily(code, count=300)
            if klines:
                return self.api.save_to_mongo(code, klines)
            return 0

        # 计算需要获取的日期范围
        latest_dt = datetime.strptime(latest, "%Y%m%d")
        start_dt = latest_dt - timedelta(days=days)
        beg = start_dt.strftime("%Y%m%d")
        end = datetime.now().strftime("%Y%m%d")

        logger.info(f"{code}: 最新日期={latest}, 获取范围={beg} 至 {end}")

        # 从东方财富获取数据（支持日期范围）
        klines = self.api.get_eastmoney_daily(code, beg=beg, end=end)

        if not klines:
            logger.warning(f"{code}: API 返回空数据")
            return 0

        # 过滤已有数据
        existing_dates = set(self.collection.distinct("date", {"code": code}))

        new_klines = [
            k for k in klines if k["datetime"].replace("-", "") not in existing_dates
        ]

        if new_klines:
            inserted = self.api.save_to_mongo(code, new_klines)
            logger.info(f"{code}: 新增 {inserted} 条")
            return inserted
        else:
            logger.info(f"{code}: 无新数据")
            return 0

    def sync_all_stocks(self, days: int = 5) -> Dict:
        """
        同步所有股票

        Args:
            days: 每只股票同步的天数

        Returns:
            统计信息
        """
        codes = self.get_all_stock_codes()

        stats = {
            "total": len(codes),
            "updated": 0,
            "unchanged": 0,
            "failed": 0,
            "inserted": 0,
            "start_time": datetime.now().isoformat(),
        }

        logger.info(f"开始同步 {len(codes)} 只股票...")

        for i, code in enumerate(codes):
            try:
                inserted = self.sync_single_stock(code, days)

                if inserted > 0:
                    stats["updated"] += 1
                    stats["inserted"] += inserted
                else:
                    stats["unchanged"] += 1

                # 进度汇报
                if (i + 1) % 100 == 0:
                    logger.info(f"进度：{i+1}/{len(codes)}")

                # 避免请求过快
                if i < len(codes) - 1:
                    time.sleep(0.2)

            except Exception as e:
                logger.error(f"处理失败：{code}, {e}")
                stats["failed"] += 1

        stats["end_time"] = datetime.now().isoformat()
        logger.info(f"同步完成：{stats}")
        return stats

    def close(self):
        """关闭连接"""
        if self.api:
            self.api.close()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="股票数据增量同步")
    parser.add_argument("--days", type=int, default=5, help="同步最近 N 天数据")
    parser.add_argument("--code", type=str, help="同步单只股票")
    args = parser.parse_args()

    syncer = StockSync()

    try:
        if args.code:
            # 同步单只股票
            inserted = syncer.sync_single_stock(args.code, args.days)
            print(f"{args.code}: 新增 {inserted} 条")
        else:
            # 同步所有股票
            stats = syncer.sync_all_stocks(args.days)
            print(f"\n同步完成:")
            print(f"  总数：{stats['total']}")
            print(f"  更新：{stats['updated']}")
            print(f"  新增：{stats['inserted']}")
            print(f"  未变：{stats['unchanged']}")
    finally:
        syncer.close()

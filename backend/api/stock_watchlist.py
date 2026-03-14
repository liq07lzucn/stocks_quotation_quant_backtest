#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票关注列表管理
================
作者：龙虾 41 号
日期：2026-03-13

功能:
- 记录查询过的股票
- 存储股票基本信息
- 支持自定义标签和扩展字段
- MongoDB 存储
"""
import logging
from datetime import datetime
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError

logger = logging.getLogger(__name__)


class StockWatchlist:
    """
    股票关注列表管理类

    MongoDB 集合：stock_watchlist

    文档结构:
    {
        "_id": ObjectId,
        "code": "002813",              # 股票代码 (唯一键)
        "name": "路畅科技",             # 股票名称
        "market": "sz",                # 市场 (sh/sz)
        "first_queried": ISODate,      # 首次查询时间
        "last_queried": ISODate,       # 最后查询时间
        "query_count": 10,             # 查询次数
        "tags": ["科技", "智能驾驶"],   # 自定义标签
        "notes": "关注理由",           # 备注
        "meta": {                      # 扩展字段 (任意结构)
            "industry": "计算机",
            "concept": "车联网",
            ...
        },
        "is_active": true,             # 是否活跃跟踪
        "_created_at": ISODate,
        "_updated_at": ISODate
    }
    """

    def __init__(self, mongo_config: Dict):
        """
        初始化

        Args:
            mongo_config: MongoDB 配置
        """
        uri = f"mongodb://{mongo_config.get('username', '')}:{mongo_config.get('password', '')}@{mongo_config.get('host', 'localhost')}:{mongo_config.get('port', 27017)}/"
        self.client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        self.db = self.client[mongo_config.get("database", "db_stocks")]
        self.collection = self.db["stock_watchlist"]

        # 创建索引
        self._create_indexes()

        logger.info("StockWatchlist 初始化完成")

    def _create_indexes(self):
        """创建索引"""
        from pymongo import ASCENDING, DESCENDING

        # code 唯一索引
        self.collection.create_index([("code", ASCENDING)], unique=True)

        # 名称索引
        self.collection.create_index([("name", ASCENDING)])

        # 标签索引
        self.collection.create_index([("tags", ASCENDING)])

        # 最后查询时间索引
        self.collection.create_index([("last_queried", DESCENDING)])

        # 活跃状态索引
        self.collection.create_index([("is_active", ASCENDING)])

        logger.info("索引创建完成")

    def add_stock(
        self,
        code: str,
        name: str = None,
        market: str = None,
        tags: List[str] = None,
        notes: str = None,
        meta: Dict = None,
        is_active: bool = True,
    ) -> bool:
        """
        添加股票到关注列表

        Args:
            code: 股票代码
            name: 股票名称
            market: 市场 (sh/sz)
            tags: 标签列表
            notes: 备注
            meta: 扩展元数据
            is_active: 是否活跃

        Returns:
            是否成功
        """
        now = datetime.now()

        # 自动推断市场
        if not market:
            if code.startswith(("6", "9")):
                market = "sh"
            else:
                market = "sz"

        doc = {
            "code": code,
            "name": name or "",
            "market": market,
            "first_queried": now,
            "last_queried": now,
            "query_count": 1,
            "tags": tags or [],
            "notes": notes or "",
            "meta": meta or {},
            "is_active": is_active,
            "_created_at": now,
            "_updated_at": now,
        }

        try:
            self.collection.insert_one(doc)
            logger.info(f"添加股票：{code} - {name}")
            return True
        except DuplicateKeyError:
            logger.info(f"股票已存在：{code}")
            # 更新信息
            self.update_stock(code, name=name, tags=tags, notes=notes, meta=meta)
            return True
        except Exception as e:
            logger.error(f"添加失败：{code}, {e}")
            return False

    def update_stock(
        self,
        code: str,
        name: str = None,
        tags: List[str] = None,
        notes: str = None,
        meta: Dict = None,
        is_active: bool = None,
        increment_query: bool = True,
    ) -> bool:
        """
        更新股票信息

        Args:
            code: 股票代码
            name: 股票名称
            tags: 标签列表 (覆盖)
            notes: 备注
            meta: 扩展元数据 (合并)
            is_active: 活跃状态
            increment_query: 是否增加查询次数

        Returns:
            是否成功
        """
        now = datetime.now()

        update_doc = {"_updated_at": now}

        if increment_query:
            update_doc["last_queried"] = now
            update_doc["$inc"] = {"query_count": 1}

        if name is not None:
            update_doc["name"] = name

        if tags is not None:
            update_doc["tags"] = tags

        if notes is not None:
            update_doc["notes"] = notes

        if meta is not None:
            # 合并 meta
            existing = self.get_stock(code)
            if existing:
                merged_meta = existing.get("meta", {})
                merged_meta.update(meta)
                update_doc["meta"] = merged_meta
            else:
                update_doc["meta"] = meta

        if is_active is not None:
            update_doc["is_active"] = is_active

        try:
            self.collection.update_one({"code": code}, {"$set": update_doc})
            logger.info(f"更新股票：{code}")
            return True
        except Exception as e:
            logger.error(f"更新失败：{code}, {e}")
            return False

    def get_stock(self, code: str) -> Optional[Dict]:
        """获取股票信息"""
        return self.collection.find_one({"code": code})

    def get_stocks_by_tag(self, tag: str) -> List[Dict]:
        """根据标签获取股票列表"""
        return list(self.collection.find({"tags": tag}))

    def get_active_stocks(self, limit: int = 100) -> List[Dict]:
        """获取活跃股票 (按最后查询时间排序)"""
        return list(
            self.collection.find({"is_active": True})
            .sort("last_queried", -1)
            .limit(limit)
        )

    def get_recent_stocks(self, days: int = 7, limit: int = 100) -> List[Dict]:
        """获取最近 N 天查询过的股票"""
        from datetime import timedelta

        cutoff = datetime.now() - timedelta(days=days)
        return list(
            self.collection.find({"last_queried": {"$gte": cutoff}})
            .sort("last_queried", -1)
            .limit(limit)
        )

    def search_stocks(self, keyword: str, limit: int = 50) -> List[Dict]:
        """搜索股票 (名称或代码)"""
        import re

        pattern = re.compile(keyword, re.IGNORECASE)
        return list(
            self.collection.find(
                {"$or": [{"name": {"$regex": pattern}}, {"code": {"$regex": pattern}}]}
            ).limit(limit)
        )

    def list_all(self, limit: int = 1000) -> List[Dict]:
        """列出所有股票"""
        return list(self.collection.find().limit(limit))

    def count(self) -> int:
        """获取股票总数"""
        return self.collection.count_documents({})

    def delete_stock(self, code: str) -> bool:
        """删除股票"""
        try:
            self.collection.delete_one({"code": code})
            logger.info(f"删除股票：{code}")
            return True
        except Exception as e:
            logger.error(f"删除失败：{code}, {e}")
            return False

    def add_tag(self, code: str, tag: str) -> bool:
        """添加标签"""
        try:
            self.collection.update_one(
                {"code": code},
                {"$addToSet": {"tags": tag}, "$set": {"_updated_at": datetime.now()}},
            )
            return True
        except Exception as e:
            logger.error(f"添加标签失败：{code}, {e}")
            return False

    def remove_tag(self, code: str, tag: str) -> bool:
        """移除标签"""
        try:
            self.collection.update_one(
                {"code": code},
                {"$pull": {"tags": tag}, "$set": {"_updated_at": datetime.now()}},
            )
            return True
        except Exception as e:
            logger.error(f"移除标签失败：{code}, {e}")
            return False

    def get_tags(self) -> List[str]:
        """获取所有标签"""
        tags = self.collection.distinct("tags")
        return sorted([t for t in tags if t])

    def set_market_data(self, code: str, data: Dict) -> bool:
        """
        设置行情数据快照 (存入 meta)

        Args:
            code: 股票代码
            data: 行情数据
        """
        meta = {
            "latest_price": data.get("close"),
            "change_pct": data.get("pct_chg"),
            "volume": data.get("vol"),
            "high_52w": data.get("high"),
            "low_52w": data.get("low"),
            "snapshot_time": datetime.now().isoformat(),
        }
        return self.update_stock(code, meta=meta, increment_query=False)

    def close(self):
        """关闭连接"""
        if self.client:
            self.client.close()


# ========== 便捷函数 ==========


def get_mongo_config_from_env(env_file: str = None) -> Dict:
    """从.env 文件读取 MongoDB 配置"""
    import os
    from dotenv import load_dotenv

    if env_file and os.path.exists(env_file):
        load_dotenv(env_file)

    return {
        "host": os.getenv("MONGO_HOST", "localhost"),
        "port": int(os.getenv("MONGO_PORT", 27017)),
        "username": os.getenv("MONGO_USERNAME", ""),
        "password": os.getenv("MONGO_PASSWORD", ""),
        "database": os.getenv("MONGO_DATABASE", "db_stocks"),
    }


# ========== 命令行工具 ==========

if __name__ == "__main__":
    import sys

    env_file = "/data/projects/work/50-stock_quant/stocks_quotation_quant_backtest/.env"
    config = get_mongo_config_from_env(env_file)

    watchlist = StockWatchlist(config)

    if len(sys.argv) > 1:
        cmd = sys.argv[1]

        if cmd == "add" and len(sys.argv) >= 4:
            code = sys.argv[2]
            name = sys.argv[3]
            tags = sys.argv[4:] if len(sys.argv) > 4 else []
            watchlist.add_stock(code, name, tags=tags)
            print(f"添加成功：{code} - {name}")

        elif cmd == "list":
            stocks = watchlist.list_all()
            print(f"共 {len(stocks)} 只股票:\n")
            for s in stocks[:20]:
                print(f"  {s['code']} - {s['name']} ({s['query_count']}次)")

        elif cmd == "search" and len(sys.argv) >= 3:
            keyword = sys.argv[2]
            results = watchlist.search_stocks(keyword)
            print(f"搜索结果:\n")
            for s in results:
                print(f"  {s['code']} - {s['name']}")

        elif cmd == "stats":
            print(f"总股票数：{watchlist.count()}")
            print(f"标签列表：{watchlist.get_tags()}")

        else:
            print("用法:")
            print("  python stock_watchlist.py add <代码> <名称> [标签...]")
            print("  python stock_watchlist.py list")
            print("  python stock_watchlist.py search <关键词>")
            print("  python stock_watchlist.py stats")
    else:
        print("用法：python stock_watchlist.py <命令> [参数]")

    watchlist.close()

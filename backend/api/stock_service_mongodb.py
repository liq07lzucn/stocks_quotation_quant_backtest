"""
股票数据服务层 - MongoDB 版本
从 MongoDB 读取日线数据，提供字段映射适配
"""
import datetime
import os
from typing import Dict
from typing import List
from typing import Optional

from pymongo import MongoClient

# MongoDB 连接配置（从环境变量读取，支持 Docker 部署）
MONGO_HOST = os.environ.get("MONGO_HOST", "localhost")
MONGO_PORT = int(os.environ.get("MONGO_PORT", 27017))
MONGO_USERNAME = os.environ.get("MONGO_USER", "mongo_ptdYMX")
MONGO_PASSWORD = os.environ.get("MONGO_PASS", "mongo_ps83jE")
MONGO_DATABASE = os.environ.get("MONGO_DB", "db_stocks")

# MongoDB 连接配置
MONGO_URI = f"mongodb://{MONGO_USERNAME}:{MONGO_PASSWORD}@{MONGO_HOST}:{MONGO_PORT}/"
MONGO_TIMEOUT = 10000  # 10 秒超时
MONGO_POOL_SIZE = 50  # 连接池大小

# MongoDB 连接（单例模式）
_client = None
_db = None


def get_db():
    """获取 MongoDB 数据库连接（单例模式 + 连接池）"""
    global _client, _db
    if _client is None:
        _client = MongoClient(
            MONGO_URI,
            serverSelectionTimeoutMS=MONGO_TIMEOUT,
            socketTimeoutMS=MONGO_TIMEOUT,
            connectTimeoutMS=MONGO_TIMEOUT,
            maxPoolSize=MONGO_POOL_SIZE,
            retryWrites=True,
            retryReads=True,
        )
        _db = _client[MONGO_DATABASE]

        # 预连接测试
        try:
            _db.command("ping")
            print("✅ MongoDB 连接成功")
        except Exception as e:
            print(f"❌ MongoDB 连接失败：{e}")
            raise
    return _db


def test_mongodb_connection():
    """测试 MongoDB 连接"""
    try:
        db = get_db()
        result = db.command("ping")
        return True, "connected"
    except Exception as e:
        return False, str(e)


def normalize_stock_data(doc: Dict) -> Dict:
    """
    标准化股票数据字段（适配后端接口）

    MongoDB 字段 → 后端字段映射:
    - vol → volume
    - pct_chg → change_percent
    - change → change_amount
    """
    return {
        "date": doc.get("date", ""),
        "code": doc.get("code", ""),
        "close": float(doc.get("close", 0)),
        "open": float(doc.get("open", 0)),
        "high": float(doc.get("high", 0)),
        "low": float(doc.get("low", 0)),
        "volume": float(doc.get("vol", 0)),  # vol → volume
        "amount": float(doc.get("amount", 0)),
        "change_percent": float(doc.get("pct_chg", 0)),  # pct_chg → change_percent
        "change_amount": float(doc.get("change", 0)),  # change → change_amount
        "pre_close": float(doc.get("pre_close", 0)),
        "name": doc.get("name", ""),
    }


class StockServiceMongoDB:
    """MongoDB 股票数据服务"""

    @staticmethod
    def get_stock_info(symbol: str) -> Optional[Dict]:
        """
        获取股票基本信息

        Args:
            symbol: 股票代码（如 000001）

        Returns:
            股票信息字典
        """
        try:
            db = get_db()
            col = db["stocks_table"]

            # 查询最新数据
            latest = col.find_one({"code": symbol}, sort=[("date", -1)])

            if not latest:
                return None

            # 获取股票名称（从 co_stocks）
            co_col = db["co_stocks"]
            co_info = co_col.find_one({"code": symbol})
            name = co_info.get("name", "") if co_info else ""

            return {
                "code": symbol,
                "name": name,
                "latest_date": latest.get("date", ""),
                "latest_close": float(latest.get("close", 0)),
                "update_time": datetime.datetime.now().isoformat(),
            }

        except Exception as e:
            print(f"Error fetching stock info for {symbol}: {e}")
            return None

    @staticmethod
    def get_kline_data(
        symbol: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 1000,
    ) -> List[Dict]:
        """
        获取 K 线数据

        Args:
            symbol: 股票代码
            start_date: 开始日期 YYYYMMDD
            end_date: 结束日期 YYYYMMDD
            limit: 返回数量限制

        Returns:
            K 线数据列表
        """
        try:
            db = get_db()
            col = db["stocks_table"]

            # 构建查询条件
            query = {"code": symbol}
            if start_date:
                query["date"] = {"$gte": int(start_date)}
            if end_date:
                if "date" in query:
                    query["date"]["$lte"] = int(end_date)
                else:
                    query["date"] = {"$lte": int(end_date)}

            # 查询数据
            cursor = col.find(query).sort("date", -1).limit(limit)

            # 标准化数据
            result = []
            for doc in cursor:
                normalized = normalize_stock_data(doc)
                result.append(normalized)

            # 按日期正序返回
            result.reverse()
            return result

        except Exception as e:
            print(f"Error fetching kline data for {symbol}: {e}")
            return []

    @staticmethod
    def get_stock_list() -> List[Dict]:
        """
        获取股票列表

        Returns:
            股票列表
        """
        try:
            db = get_db()
            col = db["co_stocks"]

            # 查询所有股票
            cursor = col.find({}, {"code": 1, "name": 1, "list_status": 1})

            result = []
            for doc in cursor:
                result.append(
                    {
                        "code": doc.get("code", ""),
                        "name": doc.get("name", ""),
                        "list_status": doc.get("list_status", "L"),
                    }
                )

            return result

        except Exception as e:
            print(f"Error fetching stock list: {e}")
            return []

    @staticmethod
    def get_latest_data(symbol: str) -> Optional[Dict]:
        """
        获取最新交易数据

        Args:
            symbol: 股票代码

        Returns:
            最新交易数据
        """
        try:
            db = get_db()
            col = db["stocks_table"]

            # 查询最新数据
            latest = col.find_one({"code": symbol}, sort=[("date", -1)])

            if not latest:
                return None

            return normalize_stock_data(latest)

        except Exception as e:
            print(f"Error fetching latest data for {symbol}: {e}")
            return None

    @staticmethod
    def search_stocks(keyword: str) -> List[Dict]:
        """
        搜索股票（支持代码和名称模糊匹配）
        使用 stocks_table 获取最新数据，联合 co_stocks 获取名称

        Args:
            keyword: 搜索关键词（股票代码或名称）

        Returns:
            搜索结果列表（去重）
        """
        try:
            db = get_db()
            stocks_col = db["stocks_table"]
            co_stocks_col = db["co_stocks"]

            # 构建搜索条件（代码或名称模糊匹配）
            search_query = {
                "$or": [
                    {"code": {"$regex": f"^{keyword}", "$options": "i"}},
                    {"name": {"$regex": keyword, "$options": "i"}},
                ]
            }

            # 使用 aggregate 去重，联合 co_stocks 获取名称
            pipeline = [
                {"$match": search_query},
                {"$sort": {"date": -1}},
                {
                    "$group": {
                        "_id": "$code",
                        "code": {"$first": "$code"},
                    }
                },
                {
                    "$lookup": {
                        "from": "co_stocks",
                        "localField": "code",
                        "foreignField": "code",
                        "as": "co_info",
                    }
                },
                {
                    "$project": {
                        "code": 1,
                        "name": {
                            "$cond": [
                                {"$gt": [{"$size": "$co_info"}, 0]},
                                {"$arrayElemAt": ["$co_info.name", 0]},
                                "",
                            ]
                        },
                    }
                },
                {"$sort": {"code": 1}},
                {"$limit": 20},
            ]

            results = list(stocks_col.aggregate(pipeline))

            return [
                {
                    "code": doc.get("code", ""),
                    "name": doc.get("name", ""),
                    "code_location": (
                        "sh" if doc.get("code", "").startswith("6") else "sz"
                    ),
                }
                for doc in results
            ]

        except Exception as e:
            print(f"Error searching stocks: {e}")
            return []


# 测试代码
if __name__ == "__main__":
    print("测试 MongoDB 股票服务...")

    service = StockServiceMongoDB()

    # 测试获取股票信息
    print("\n1. 测试获取股票信息（000001）")
    info = service.get_stock_info("000001")
    print(f"   结果：{info}")

    # 测试获取 K 线数据
    print("\n2. 测试获取 K 线数据（000001，最近 10 条）")
    kline = service.get_kline_data("000001", limit=10)
    print(f"   结果：{len(kline)} 条数据")
    if kline:
        print(f"   第一条：{kline[0]}")

    # 测试获取股票列表
    print("\n3. 测试获取股票列表（前 5 只）")
    stocks = service.get_stock_list()
    print(f"   结果：{len(stocks)} 只股票")
    for stock in stocks[:5]:
        print(f"   - {stock['code']} {stock['name']}")

    # 测试获取最新数据
    print("\n4. 测试获取最新数据（000001）")
    latest = service.get_latest_data("000001")
    print(f"   结果：{latest}")

    print("\n✅ 测试完成！")

"""
MongoDB 数据库适配层
兼容原有 TinyDB 接口，实际使用 MongoDB
"""
import os
from typing import Any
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

# MongoDB 连接
_client = None
_db = None


def get_db():
    """获取 MongoDB 数据库连接（单例模式）"""
    global _client, _db
    if _client is None:
        uri = f"mongodb://{MONGO_USERNAME}:{MONGO_PASSWORD}@{MONGO_HOST}:{MONGO_PORT}/"
        _client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        _db = _client[MONGO_DATABASE]
    return _db


class MongoCollection:
    """MongoDB 集合包装器，模拟 TinyDB 接口"""

    def __init__(self, collection_name: str):
        self.db = get_db()
        self.collection = self.db[collection_name]
        self.name = collection_name

    def __len__(self) -> int:
        """返回文档数量"""
        return self.collection.count_documents({})

    def all(self) -> List[Dict]:
        """返回所有文档"""
        return list(self.collection.find({}, {"_id": 0}))

    def search(self, query: Dict) -> List[Dict]:
        """查询文档"""
        return list(self.collection.find(query, {"_id": 0}))

    def insert(self, document: Dict) -> int:
        """插入文档"""
        result = self.collection.insert_one(document)
        return result.inserted_id

    def update(self, doc_ids: List, fields: Dict) -> int:
        """更新文档"""
        count = 0
        for doc_id in doc_ids:
            result = self.collection.update_one({"_id": doc_id}, {"$set": fields})
            if result.modified_count > 0:
                count += 1
        return count

    def remove(self, doc_ids: List) -> int:
        """删除文档"""
        result = self.collection.delete_many({"_id": {"$in": doc_ids}})
        return result.deleted_count


# 创建集合实例（兼容原有接口）
stocks_table = MongoCollection("stocks_table")
signals_table = MongoCollection("signals_table")
strategies_table = MongoCollection("strategies_table")
backtest_results_table = MongoCollection("backtest_results_table")
settings_table = MongoCollection("settings_table")


# 数据模型类（兼容原有接口）
class Stock:
    """股票模型"""

    @staticmethod
    def from_dict(data: Dict) -> Dict:
        return data


class Signal:
    """信号模型"""

    date = "date"

    @staticmethod
    def from_dict(data: Dict) -> Dict:
        return data


class Strategy:
    """策略模型"""

    @staticmethod
    def from_dict(data: Dict) -> Dict:
        return data


class BacktestResult:
    """回测结果模型"""

    @staticmethod
    def from_dict(data: Dict) -> Dict:
        return data


class Setting:
    """设置模型"""

    @staticmethod
    def from_dict(data: Dict) -> Dict:
        return data

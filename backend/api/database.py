"""
Database module - MongoDB implementation
迁移自 TinyDB，现在使用 MongoDB 作为后端存储
"""
import os
from datetime import datetime

from dotenv import load_dotenv
from pymongo import MongoClient

# 加载环境变量
load_dotenv()

# MongoDB 连接配置
MONGO_HOST = os.getenv("MONGO_HOST", "localhost")
MONGO_PORT = int(os.getenv("MONGO_PORT", "27017"))
MONGO_USERNAME = os.getenv("MONGO_USERNAME", "mongo_ptdYMX")
MONGO_PASSWORD = os.getenv("MONGO_PASSWORD", "mongo_ps83jE")
MONGO_DATABASE = os.getenv("MONGO_DATABASE", "db_stocks")

# MongoDB 连接 URI
MONGO_URI = f"mongodb://{MONGO_USERNAME}:{MONGO_PASSWORD}@{MONGO_HOST}:{MONGO_PORT}/"

# 全局 MongoDB 客户端和数据库
_client = None
_db = None

# 集合名称映射（保持与 TinyDB 表名兼容）
COLLECTIONS = {
    "stocks_table": "stocks_table",
    "signals_table": "signals_table",
    "strategies_table": "strategies_table",
    "backtest_results_table": "backtest_results_table",
    "settings_table": "settings_table",
}


def get_client():
    """获取 MongoDB 客户端（单例模式）"""
    global _client
    if _client is None:
        _client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    return _client


def get_db():
    """获取数据库实例（单例模式）"""
    global _db
    if _db is None:
        client = get_client()
        _db = client[MONGO_DATABASE]
    return _db


def test_connection():
    """测试 MongoDB 连接"""
    try:
        client = get_client()
        client.server_info()
        return True
    except Exception as e:
        print(f"MongoDB 连接失败：{e}")
        return False


class MongoCollection:
    """
    MongoDB 集合包装器
    提供类似 TinyDB 的 API 以便迁移
    """

    def __init__(self, collection_name):
        self.db = get_db()
        self.collection = self.db[collection_name]
        self.name = collection_name

    def insert(self, document):
        """插入单个文档"""
        if isinstance(document, dict):
            document["_created_at"] = datetime.utcnow()
        result = self.collection.insert_one(document)
        return result.inserted_id

    def insert_many(self, documents):
        """批量插入文档"""
        if not documents:
            return []

        # 添加时间戳
        for doc in documents:
            if isinstance(doc, dict) and "_created_at" not in doc:
                doc["_created_at"] = datetime.utcnow()

        result = self.collection.insert_many(documents)
        return result.inserted_ids

    def search(self, query=None):
        """查询文档（支持条件查询）"""
        if query is None:
            query = {}

        # 将 TinyDB 查询条件转换为 MongoDB 查询
        mongo_query = self._convert_query(query)
        cursor = self.collection.find(mongo_query)
        return list(cursor)

    def get(self, doc_id):
        """根据 _id 获取文档"""
        from bson import ObjectId

        try:
            return self.collection.find_one({"_id": ObjectId(doc_id)})
        except:
            return self.collection.find_one({"id": doc_id})

    def update(self, query, update_fields):
        """更新文档"""
        mongo_query = self._convert_query(query)
        update_data = {"$set": update_fields}
        update_data["$set"]["_updated_at"] = datetime.utcnow()
        result = self.collection.update_many(mongo_query, update_data)
        return result.modified_count

    def delete(self, query=None):
        """删除文档"""
        if query is None:
            query = {}
        mongo_query = self._convert_query(query)
        result = self.collection.delete_many(mongo_query)
        return result.deleted_count

    def count(self):
        """统计文档数量"""
        return self.collection.count_documents({})

    def _convert_query(self, query):
        """
        将 TinyDB 查询条件转换为 MongoDB 查询
        简单实现，支持基本等值查询
        """
        if not query:
            return {}

        # 如果是 Callable（TinyDB 查询对象），暂时返回空查询
        if callable(query):
            return {}

        # 如果是字典，直接使用
        if isinstance(query, dict):
            return query

        return {}

    def __len__(self):
        return self.count()


class Database:
    """
    数据库主类
    提供类似 TinyDB 的 API
    """

    def __init__(self):
        self._collections = {}

    def table(self, name):
        """获取集合（兼容 TinyDB 的 table 方法）"""
        if name not in self._collections:
            collection_name = COLLECTIONS.get(name, name)
            self._collections[name] = MongoCollection(collection_name)
        return self._collections[name]

    def __getattr__(self, name):
        """动态属性访问"""
        return self.table(name)


# 初始化数据库实例
db = Database()


# 初始化默认设置
def init_default_settings():
    """初始化默认设置"""
    settings_table = db.table("settings_table")
    if settings_table.count() == 0:
        settings_table.insert(
            {
                "id": "default",
                "database": {
                    "type": "mongodb",
                    "host": MONGO_HOST,
                    "port": MONGO_PORT,
                    "database": MONGO_DATABASE,
                },
                "api_keys": {"tushare": os.getenv("TUSHARE_TOKEN", "")},
                "features": {"enable_cache": True, "cache_ttl": 3600},
                "data_sources": {
                    "tushare": True,
                    "baostock": True,
                    "easyquotation": True,
                },
            }
        )
        print("✅ 默认设置已初始化")


# 模块加载时测试连接
if __name__ == "__main__":
    print("🔍 测试 MongoDB 连接...")
    if test_connection():
        print("✅ MongoDB 连接成功！")
        print(f"📊 数据库：{MONGO_DATABASE}")

        # 显示各集合的文档数量
        for table_name, collection_name in COLLECTIONS.items():
            count = db.table(table_name).count()
            print(f"  - {table_name}: {count} 条记录")
    else:
        print("❌ MongoDB 连接失败")

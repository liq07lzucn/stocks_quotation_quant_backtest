#!/usr/bin/env python3
"""
TinyDB → MongoDB 迁移脚本
将 TinyDB 中的数据迁移到 MongoDB
"""

import json
import os
import sys
from pymongo import MongoClient
from datetime import datetime

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

# TinyDB 数据文件路径
TINYDB_PATH = os.path.join(PROJECT_ROOT, "data", "database.json")

# MongoDB 连接配置
MONGO_CONFIG = {
    "host": os.getenv("MONGO_HOST", "localhost"),
    "port": int(os.getenv("MONGO_PORT", "27017")),
    "username": os.getenv("MONGO_USERNAME", "mongo_ptdYMX"),
    "password": os.getenv("MONGO_PASSWORD", "mongo_ps83jE"),
    "database": os.getenv("MONGO_DATABASE", "db_stocks")
}

def load_tinydb_data():
    """加载 TinyDB 数据"""
    if not os.path.exists(TINYDB_PATH):
        print(f"❌ TinyDB 文件不存在：{TINYDB_PATH}")
        return None
    
    with open(TINYDB_PATH, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    print(f"✅ 已加载 TinyDB 数据：{TINYDB_PATH}")
    return data

def connect_mongodb():
    """连接 MongoDB"""
    uri = f"mongodb://{MONGO_CONFIG['username']}:{MONGO_CONFIG['password']}@{MONGO_CONFIG['host']}:{MONGO_CONFIG['port']}/"
    
    try:
        client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        client.server_info()
        db = client[MONGO_CONFIG['database']]
        print(f"✅ MongoDB 连接成功：{MONGO_CONFIG['database']}")
        return db
    except Exception as e:
        print(f"❌ MongoDB 连接失败：{e}")
        return None

def migrate_collection(db, collection_name, data):
    """迁移单个集合"""
    if not data or not isinstance(data, list):
        print(f"⚠️  {collection_name}: 无数据或格式不正确")
        return 0
    
    collection = db[collection_name]
    
    # 清空现有数据（可选）
    # collection.delete_many({})
    
    # 插入数据
    if len(data) > 0:
        # 为每条记录添加迁移时间戳
        for doc in data:
            if isinstance(doc, dict):
                doc['_migrated_at'] = datetime.utcnow()
        
        try:
            result = collection.insert_many(data, ordered=False)
            print(f"✅ {collection_name}: 迁移 {len(result.inserted_ids)} 条记录")
            return len(result.inserted_ids)
        except Exception as e:
            print(f"⚠️  {collection_name}: 部分迁移失败 - {e}")
            return 0
    else:
        print(f"⚠️  {collection_name}: 空数据")
        return 0

def migrate_all():
    """执行完整迁移"""
    print("=" * 60)
    print("🚀 TinyDB → MongoDB 迁移开始")
    print("=" * 60)
    
    # 加载 TinyDB 数据
    tinydb_data = load_tinydb_data()
    if not tinydb_data:
        return False
    
    # 连接 MongoDB
    db = connect_mongodb()
    if not db:
        return False
    
    # 显示 TinyDB 数据结构
    print("\n📊 TinyDB 数据结构:")
    for key, value in tinydb_data.items():
        if isinstance(value, list):
            print(f"  - {key}: {len(value)} 条记录")
        else:
            print(f"  - {key}: {type(value).__name__}")
    
    # 迁移各个集合
    print("\n🔄 开始迁移:")
    total = 0
    
    collections_to_migrate = [
        'stocks_table',
        'signals_table', 
        'strategies_table',
        'backtest_results_table',
        'settings_table'
    ]
    
    for collection_name in collections_to_migrate:
        if collection_name in tinydb_data:
            count = migrate_collection(db, collection_name, tinydb_data[collection_name])
            total += count
    
    # 验证迁移结果
    print("\n✅ 迁移完成验证:")
    for collection_name in collections_to_migrate:
        count = db[collection_name].count_documents({})
        print(f"  - {collection_name}: {count} 条记录")
    
    print("\n" + "=" * 60)
    print(f"🎉 迁移完成！共迁移 {total} 条记录")
    print("=" * 60)
    
    return True

if __name__ == "__main__":
    success = migrate_all()
    sys.exit(0 if success else 1)

#!/home/qiangge/.conda/envs/myenv/bin/python3
"""
创建财务数据集合的索引
"""

from pymongo import MongoClient, ASCENDING, DESCENDING
import os
from dotenv import load_dotenv

load_dotenv()

# MongoDB 配置
MONGO_CONFIG = {
    "host": os.getenv("MONGO_HOST", "localhost"),
    "port": int(os.getenv("MONGO_PORT", "27017")),
    "username": os.getenv("MONGO_USERNAME", "mongo_ptdYMX"),
    "password": os.getenv("MONGO_PASSWORD", "mongo_ps83jE"),
    "database": os.getenv("MONGO_DATABASE", "db_stocks")
}

def create_indexes():
    """创建财务数据相关索引"""
    
    uri = f"mongodb://{MONGO_CONFIG['username']}:{MONGO_CONFIG['password']}@{MONGO_CONFIG['host']}:{MONGO_CONFIG['port']}/"
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    db = client[MONGO_CONFIG['database']]
    
    print("=" * 70)
    print("🔧 创建财务数据索引")
    print("=" * 70)
    
    # 1. 财务指标集合
    print("\n📌 financial_indicators:")
    col = db['financial_indicators']
    
    indexes = [
        ([("code", ASCENDING)], {"name": "idx_code"}),
        ([("year", DESCENDING)], {"name": "idx_year"}),
        ([("quarter", ASCENDING)], {"name": "idx_quarter"}),
        ([("code", ASCENDING), ("year", DESCENDING), ("quarter", ASCENDING)], 
         {"name": "idx_code_year_quarter", "unique": True}),
        ([("report_type", ASCENDING)], {"name": "idx_report_type"}),
    ]
    
    for index_fields, options in indexes:
        try:
            col.create_index(index_fields, **options)
            print(f"  ✅ {options['name']}: {index_fields}")
        except Exception as e:
            print(f"  ⚠️  {options['name']}: {e}")
    
    # 2. 财报 PDF 集合（预留）
    print("\n📌 financial_reports_pdf:")
    col = db['financial_reports_pdf']
    
    indexes = [
        ([("code", ASCENDING)], {"name": "idx_code"}),
        ([("report_date", DESCENDING)], {"name": "idx_report_date"}),
        ([("code", ASCENDING), ("report_type", ASCENDING)], 
         {"name": "idx_code_report_type", "unique": True}),
        ([("pdf_hash", ASCENDING)], {"name": "idx_pdf_hash", "unique": True}),
    ]
    
    for index_fields, options in indexes:
        try:
            col.create_index(index_fields, **options)
            print(f"  ✅ {options['name']}: {index_fields}")
        except Exception as e:
            print(f"  ⚠️  {options['name']}: {e}")
    
    # 显示所有索引
    print("\n\n📊 当前所有索引:")
    for col_name in db.list_collection_names():
        if 'financial' in col_name:
            col = db[col_name]
            print(f"\n  {col_name}:")
            for idx in col.list_indexes():
                print(f"    - {idx['name']}: {dict(idx['key'])}")
    
    print("\n✅ 索引创建完成！")

if __name__ == "__main__":
    create_indexes()

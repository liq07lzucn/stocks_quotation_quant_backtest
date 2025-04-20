# pip3 install easyquotation
import json
import os

import easyquotation
import pymysql  # type: ignore
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv(verbose=True)
HOST = os.getenv("HOST")
USERNAME = os.getenv("USERNAME")
PASSWORD = os.getenv("PASSWORD")
DATABASE_NAME = os.getenv("DATABASE_NAME")
COLLECTION_NAME = os.getenv("COLLECTION_NAME")


def get_all_stocks_today():
    quotation = easyquotation.use("sina")

    result = quotation.market_snapshot(
        prefix=True,
    )  # prefix 参数指定返回的行情字典中的股票代码 key 是否带 sz/sh 前缀
    # easyquotation.update_stock_codes()
    # result=quotation.real('162411') # 支持直接指定前缀，如 'sh000001'

    # print(result["sz000027"])
    return result


# 打开数据库连接
def do_connect():
    db = pymysql.Connect(
        host="192.168.0.41",
        port=3306,
        user="root",
        passwd="123456",
        db="gupiao",
        charset="utf8",
    )
    print(db)
    return db


# 使用 cursor() 方法创建一个游标对象 cursor
def print_db_version():
    db = do_connect()
    cursor = db.cursor()
    # 使用 execute()  方法执行 SQL 查询
    cursor.execute("SELECT VERSION()")
    # 使用 fetchone() 方法获取单条数据.
    data = cursor.fetchone()
    print("Database version : %s " % data)
    # 关闭数据库连接
    db.close()


demo_data = {
    "name": "深圳能源",
    "open": 8.09,
    "close": 8.1,
    "now": 8.44,
    "high": 8.44,
    "low": 8.0,
    "buy": 8.43,
    "sell": 8.44,
    "turnover": 65355422,
    "volume": 542091692.32,
    "bid1_volume": 322700,
    "bid1": 8.43,
    "bid2_volume": 205621,
    "bid2": 8.42,
    "bid3_volume": 349200,
    "bid3": 8.41,
    "bid4_volume": 109800,
    "bid4": 8.4,
    "bid5_volume": 209400,
    "bid5": 8.39,
    "ask1_volume": 198424,
    "ask1": 8.44,
    "ask2_volume": 652648,
    "ask2": 8.45,
    "ask3_volume": 166800,
    "ask3": 8.46,
    "ask4_volume": 175200,
    "ask4": 8.47,
    "ask5_volume": 285689,
    "ask5": 8.48,
    "date": "2021-12-23",
    "time": "15:00:03",
}


def create_table():
    db = do_connect()

    # 使用 cursor() 方法创建一个游标对象 cursor
    cursor = db.cursor()

    # 使用 execute() 方法执行 SQL，如果表存在则删除
    cursor.execute("DROP TABLE IF EXISTS gujia")

    # 使用预处理语句创建表
    sql = """CREATE TABLE gujia (
            id int(6) auto_increment primary key,
            gupiaoid  CHAR(20) NOT NULL,
            name  CHAR(20),
            open FLOAT,
            close FLOAT,
            now FLOAT,
            high FLOAT,
            low FLOAT,
            buy FLOAT,
            sell FLOAT,
            turnover FLOAT,
            volume FLOAT,
            bid1_volume FLOAT,
            bid1 FLOAT,
            bid2_volume FLOAT,
            bid2 FLOAT,
            bid3_volume FLOAT,
            bid3 FLOAT,
            bid4_volume FLOAT,
            bid4 FLOAT,
            bid5_volume FLOAT,
            bid5 FLOAT,
            ask1_volume FLOAT,
            ask1 FLOAT,
            ask2_volume FLOAT,
            ask2 FLOAT,
            ask3_volume FLOAT,
            ask3 FLOAT,
            ask4_volume FLOAT,
            ask4 FLOAT,
            ask5_volume FLOAT,
            ask5 FLOAT,
            date CHAR(20),
            time CHAR(20) )"""

    cursor.execute(sql)
    db.commit()

    data = cursor.fetchall()
    print(data)

    # 关闭数据库连接
    db.close()


def data_to_json_file(data_dict, file_name):
    json_data = json.dumps(data_dict, ensure_ascii=False, indent=4)
    # print(json_data)

    # 如果需要将 JSON 数据保存到文件
    with open(file_name, "w", encoding="utf-8") as f:
        f.write(json_data)
    return json_data


def filter_data(stocks_data):
    stocks_data_json = json.loads(stocks_data)
    # 定义需要保留的字段和重命名的映射
    field_mapping = {
        "name": "name",
        "open": "open_price",
        "close": "close_price",
        "now": "current_price",
        "high": "high_price",
        "low": "low_price",
        "volume": "volume",
        "date": "date",
    }

    # 转换为适合 MongoDB 的列表
    result = []
    for code_raw, stock_data in stocks_data_json.items():
        code_location = code_raw[0:2]  # 第2个字符
        code = code_raw[2:]  # 从第3个字符开始到最后
        transformed_data = {"code": code, "code_location": code_location}
        for original_key, new_key in field_mapping.items():
            if original_key in stock_data:
                transformed_data[new_key] = stock_data[original_key]
        result.append(transformed_data)

    # 输出结果
    print(result[0])
    return result


def data_to_mongodb(json_data_list):
    # 连接 MongoDB
    client = MongoClient(host=HOST, username=USERNAME, password=PASSWORD)
    db = client[DATABASE_NAME]
    collection = db[COLLECTION_NAME]

    # 准备要插入的文档列表
    documents = json_data_list

    # 查询所有已存在的文档，并获取它们的 'code', 'code_location', 和 'date' 字段
    existing_ids = set()
    for doc in collection.find({}, {"code": 1, "code_location": 1, "date": 1}):
        existing_id = (
            doc.get("code", "") + doc.get("code_location", "") + doc.get("date", "")
        )
        if existing_id:
            existing_ids.add(existing_id)

    # 在内存中去重
    documents_to_insert = []
    for doc in documents:
        doc_id = doc["code"] + doc["code_location"] + doc["date"]
        if doc_id not in existing_ids:
            documents_to_insert.append(doc)

    # 批量插入去重后的文档
    if documents_to_insert:
        result = collection.insert_many(documents_to_insert)
        print(f"Successfully inserted {len(result.inserted_ids)} documents")
    else:
        print("No new documents to insert")

    # 关闭数据库连接
    client.close()


if __name__ == "__main__":
    print("hello")
    stocks_data = get_all_stocks_today()
    json_data = data_to_json_file(stocks_data, "./stk_data/all_data_today.json")
    filtered_data = filter_data(json_data)
    json_data_list = data_to_json_file(
        filtered_data,
        "./stk_data/all_data_today_new.json",
    )
    data_to_mongodb(filtered_data)

    # print_db_version()

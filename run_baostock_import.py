#!/usr/bin/env python3
"""Baostock 首次入库执行脚本"""
import os
import sys

# 切换到项目根目录
project_root = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
os.chdir(project_root)
sys.path.insert(0, project_root)

import baostock as bs
import pandas as pd
from datetime import date, timedelta
from tinydb import Query, TinyDB

# 配置
DB_PATH = os.path.join(project_root, "data", "baostock_db.json")
DEFAULT_RETENTION_DAYS = 365
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

db = TinyDB(DB_PATH)
quotes_table = db.table("quotes")


def get_default_date_range():
    today = date.today()
    from_date = today - timedelta(days=DEFAULT_RETENTION_DAYS)
    return from_date.strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")


def parse_code(code_str):
    if "." in code_str:
        parts = code_str.split(".")
        return parts[1], parts[0]
    return code_str, ""


def transform_data(df, frequency="d"):
    if df.empty:
        return []

    documents = []
    for _, row in df.iterrows():
        code_raw = row.get("code", "")
        code, code_location = parse_code(code_raw)

        doc = {
            "code": code,
            "code_location": code_location,
            "frequency": frequency,
            "data_source": "baostock",
            "date": row.get("date"),
        }

        # 数值字段
        for field in [
            "open",
            "high",
            "low",
            "close",
            "volume",
            "amount",
            "turn",
            "pctChg",
        ]:
            if field in row and pd.notna(row[field]):
                try:
                    doc[
                        (
                            field + "_price"
                            if field in ["open", "high", "low", "close"]
                            else field
                        )
                    ] = float(row[field])
                except:
                    doc[field] = row[field]

        doc_id = f"{code}_{code_location}_{doc.get('date', '')}_{frequency}"
        doc["doc_id"] = doc_id
        documents.append(doc)

    return documents


def data_to_tinydb(documents):
    if not documents:
        return {"inserted": 0}

    Quote = Query()
    to_insert = []
    duplicates = 0

    for doc in documents:
        doc_id = doc.get("doc_id")
        if doc_id and quotes_table.get(Quote.doc_id == doc_id):
            duplicates += 1
        else:
            to_insert.append(doc)

    if to_insert:
        quotes_table.insert_multiple(to_insert)
        print(f"  Inserted: {len(to_insert)}, Skipped: {duplicates}")
        return {"inserted": len(to_insert)}
    else:
        print(f"  Skipped: {duplicates} (all duplicates)")
        return {"inserted": 0}


def update_stk_list(query_date="2024-01-02"):
    bs.login()
    try:
        rs = bs.query_all_stock(query_date)
        df = rs.get_data()
        df = df[(df["code"] >= "sh.600000") & (df["code"] <= "sz.399000")]
        return df["code"].tolist()
    finally:
        bs.logout()


def clean_old_data():
    cutoff = (date.today() - timedelta(days=DEFAULT_RETENTION_DAYS)).strftime(
        "%Y-%m-%d"
    )
    Quote = Query()
    old = quotes_table.search(Quote.date < cutoff)
    if old:
        quotes_table.remove(Quote.date < cutoff)
        print(f"Cleaned {len(old)} old records")


def download_and_save(stk_list, fromdate, todate):
    total_inserted = 0

    bs.login()
    try:
        for i, code in enumerate(stk_list):
            print(f"[{i+1}/{len(stk_list)}] {code}")

            rs = bs.query_history_k_data_plus(
                code,
                "date,code,open,high,low,close,volume,amount,turn,pctChg",
                start_date=fromdate,
                end_date=todate,
                frequency="d",
                adjustflag="2",
            )

            df = rs.get_data()
            if df.empty:
                continue

            if "volume" in df.columns:
                df = df[df["volume"] != "0"]

            docs = transform_data(df)
            if docs:
                result = data_to_tinydb(docs)
                total_inserted += result["inserted"]
    finally:
        bs.logout()

    return total_inserted


def main():
    print("=" * 60)
    print("Baostock 首次更新入库")
    print("=" * 60)

    print("\n[1/3] 获取股票列表...")
    stk_list = update_stk_list("2024-01-02")
    print(f"获取到 {len(stk_list)} 只股票")

    if not stk_list:
        print("错误：无法获取股票列表")
        return

    print("\n[2/3] 开始下载数据...")
    fromdate, todate = get_default_date_range()
    print(f"日期范围: {fromdate} 至 {todate}")

    clean_old_data()
    total = download_and_save(stk_list, fromdate, todate)

    print("\n[3/3] 统计信息...")
    print("=" * 60)
    print(f"数据库路径: {DB_PATH}")
    db_size = os.path.getsize(DB_PATH) if os.path.exists(DB_PATH) else 0
    print(f"数据库大小: {db_size:,} bytes ({db_size / 1024 / 1024:.2f} MB)")
    print(f"总记录数: {len(quotes_table):,}")
    print(f"入库股票数: {len(stk_list)}")
    print(f"新增记录数: {total:,}")
    print("=" * 60)
    print("首次更新入库完成！")


if __name__ == "__main__":
    main()

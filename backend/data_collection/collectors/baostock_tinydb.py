"""
Baostock TinyDB 入库模块
支持历史数据批量采集和去重入库
"""
import datetime
import os
import sys
from typing import List
from typing import Optional

import baostock as bs
import pandas as pd
from tinydb import Query
from tinydb import TinyDB

# 确保在项目根目录运行
if os.path.basename(os.getcwd()) != "stocks_quotation_quant_backtest":
    os.chdir(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
    )

# TinyDB 配置
DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
    "data",
    "baostock_db.json",
)

# 数据保留策略（默认365天，即一年）
DEFAULT_RETENTION_DAYS = 365

# 确保数据目录存在
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

# 初始化 TinyDB
db = TinyDB(DB_PATH)
quotes_table = db.table("quotes")


def get_default_date_range(days: int = DEFAULT_RETENTION_DAYS) -> tuple:
    """
    获取默认日期范围（最近 N 天）

    Args:
        days: 保留天数（默认30天）

    Returns:
        (fromdate, todate) 格式：(YYYY-MM-DD, YYYY-MM-DD)
    """
    today = datetime.date.today()
    from_date = today - datetime.timedelta(days=days)
    return from_date.strftime("%Y-%m-%d"), today.strftime("%Y-%m-%d")


def clean_old_data(
    retention_days: int = DEFAULT_RETENTION_DAYS,
    table: TinyDB.table = None,
) -> dict:
    """
    清理超过保留期限的旧数据

    Args:
        retention_days: 数据保留天数（默认30天）
        table: TinyDB 表对象

    Returns:
        清理结果统计
    """
    table = table or quotes_table
    Quote = Query()

    # 计算截止日期
    cutoff_date = (
        datetime.date.today() - datetime.timedelta(days=retention_days)
    ).strftime("%Y-%m-%d")

    # 查询旧数据
    old_records = table.search(Quote.date < cutoff_date)
    removed_count = len(old_records)

    # 删除旧数据
    if removed_count > 0:
        table.remove(Quote.date < cutoff_date)
        print(f"Cleaned {removed_count} old records (before {cutoff_date})")
    else:
        print(f"No old records to clean (cutoff: {cutoff_date})")

    return {
        "removed": removed_count,
        "cutoff_date": cutoff_date,
        "remaining": len(table),
    }


def parse_code(code_str: str) -> tuple:
    """
    解析 Baostock 代码格式
    'sh.600000' -> ('600000', 'sh')
    'sz.000001' -> ('000001', 'sz')
    """
    if "." in code_str:
        parts = code_str.split(".")
        return parts[1], parts[0]
    return code_str, ""


def transform_baostock_data(df: pd.DataFrame, frequency: str = "d") -> List[dict]:
    """
    将 Baostock DataFrame 转换为 TinyDB 文档格式

    Args:
        df: Baostock 返回的 DataFrame
        frequency: 数据频率

    Returns:
        转换后的文档列表
    """
    if df.empty:
        return []

    # 定义字段映射（Baostock 字段名 -> TinyDB 字段名）
    field_mapping = {
        "date": "date",
        "time": "time",  # 分钟线数据会有 time 字段
        "code": "code_raw",  # 原始代码，后续拆分
        "open": "open_price",
        "high": "high_price",
        "low": "low_price",
        "close": "close_price",
        "volume": "volume",
        "amount": "amount",
        "turn": "turnover_rate",
        "pctChg": "pct_change",
        "adjustflag": "adjust_flag",
        "preclose": "pre_close",
        "tradestatus": "trade_status",
        "isST": "is_st",
        # 财务指标
        "peTTM": "pe_ttm",
        "pbMRQ": "pb_mrq",
        "psTTM": "ps_ttm",
        "pcfNcfTTM": "pcf_ncf_ttm",
    }

    documents = []

    for _, row in df.iterrows():
        # 解析代码
        code_raw = row.get("code", "")
        code, code_location = parse_code(code_raw)

        # 构建文档
        doc = {
            "code": code,
            "code_location": code_location,
            "frequency": frequency,
            "data_source": "baostock",
        }

        # 转换字段
        for baostock_field, db_field in field_mapping.items():
            if baostock_field in row and pd.notna(row[baostock_field]):
                value = row[baostock_field]
                # 尝试转换为数值类型
                if db_field not in [
                    "date",
                    "time",
                    "code_raw",
                    "trade_status",
                    "is_st",
                ]:
                    try:
                        value = float(value)
                    except (ValueError, TypeError):
                        pass
                doc[db_field] = value

        # 生成唯一 ID
        doc_id = f"{code}_{code_location}_{doc.get('date', '')}_{doc.get('time', '')}_{frequency}"
        doc["doc_id"] = doc_id

        documents.append(doc)

    return documents


def data_to_tinydb(
    documents: List[dict],
    table: TinyDB.table = None,
) -> dict:
    """
    将数据去重后批量插入 TinyDB

    Args:
        documents: 要插入的文档列表
        table: TinyDB 表对象（默认使用 quotes_table）

    Returns:
        插入结果统计
    """
    if not documents:
        return {"inserted": 0, "message": "No documents to insert"}

    table = table or quotes_table
    Quote = Query()

    # 去重：检查 doc_id 是否已存在
    documents_to_insert = []
    duplicates = 0

    for doc in documents:
        doc_id = doc.get("doc_id")
        # 检查是否已存在
        if doc_id and table.get(Quote.doc_id == doc_id):
            duplicates += 1
        else:
            documents_to_insert.append(doc)

    # 批量插入
    result = {"inserted": 0, "duplicates": duplicates}

    if documents_to_insert:
        table.insert_multiple(documents_to_insert)
        result["inserted"] = len(documents_to_insert)
        result["message"] = (
            f"Successfully inserted {result['inserted']} documents, skipped {result['duplicates']} duplicates"
        )
        print(result["message"])
    else:
        result["message"] = "No new documents to insert (all duplicates)"
        print(result["message"])

    return result


def download_and_save(
    stk_list: List[str],
    fromdate: Optional[str] = None,
    todate: Optional[str] = None,
    datas: str = "date,code,open,high,low,close,volume,amount,turn,pctChg",
    frequency: str = "d",
    adjustflag: str = "2",
    auto_clean: bool = True,
) -> dict:
    """
    下载股票数据并保存到 TinyDB

    Args:
        stk_list: 股票代码列表，如 ["sh.600000", "sz.000001"]
        fromdate: 开始日期，格式 "YYYY-MM-DD"（默认一年前）
        todate: 结束日期，格式 "YYYY-MM-DD"（默认今天）
        datas: 数据字段
        frequency: 数据频率 (d=日, w=周, m=月, 5/15/30/60=分钟)
        adjustflag: 复权类型 (1=后复权, 2=前复权, 3=不复权)
        auto_clean: 是否自动清理旧数据（默认True）

    Returns:
        处理结果统计
    """
    # 使用默认日期范围（最近一年）
    if fromdate is None or todate is None:
        default_from, default_to = get_default_date_range()
        fromdate = fromdate or default_from
        todate = todate or default_to

    # 自动清理旧数据
    if auto_clean:
        clean_old_data()

    total_inserted = 0
    total_stocks = len(stk_list)

    print(f"Starting download for {total_stocks} stocks from {fromdate} to {todate}")
    print(f"Frequency: {frequency}, Adjust: {adjustflag}")
    print(f"Database: {DB_PATH}")

    bs.login()

    try:
        for i, code in enumerate(stk_list):
            print(f"[{i+1}/{total_stocks}] Processing: {code}")

            # 查询数据
            k_rs = bs.query_history_k_data_plus(
                code,
                datas,
                start_date=fromdate,
                end_date=todate,
                frequency=frequency,
                adjustflag=adjustflag,
            )

            # 获取 DataFrame
            out_df = k_rs.get_data()

            if out_df.empty:
                print(f"  No data for {code}")
                continue

            # 删除停盘数据（volume 为 0）
            if "volume" in out_df.columns:
                out_df = out_df[out_df["volume"] != "0"]

            if out_df.empty:
                print(f"  All data suspended for {code}")
                continue

            # 转换数据格式
            documents = transform_baostock_data(out_df, frequency)

            if not documents:
                print(f"  No valid documents for {code}")
                continue

            # 入库
            result = data_to_tinydb(documents)
            total_inserted += result.get("inserted", 0)

            print(
                f"  Inserted: {result.get('inserted', 0)}, Skipped: {result.get('duplicates', 0)}"
            )

    finally:
        bs.logout()

    summary = {
        "total_stocks": total_stocks,
        "total_inserted": total_inserted,
        "date_range": f"{fromdate} to {todate}",
        "frequency": frequency,
        "database_path": DB_PATH,
    }
    print(f"\n=== Summary ===")
    print(f"Total stocks: {total_stocks}")
    print(f"Total inserted: {total_inserted}")
    print(f"Database: {DB_PATH}")

    return summary


def update_stk_list(date: Optional[str] = None) -> List[str]:
    """
    获取指定日期的股票列表

    Args:
        date: 日期，格式 "YYYY-MM-DD"（默认今天）

    Returns:
        股票代码列表
    """
    if date is None:
        date = datetime.date.today().strftime("%Y-%m-%d")

    bs.login()
    try:
        stock_rs = bs.query_all_stock(date)
        stock_df = stock_rs.get_data()

        # 过滤只保留股票（去除指数等）
        stock_df = stock_df[
            (stock_df["code"] >= "sh.600000") & (stock_df["code"] <= "sz.399000")
        ]

        stk_list = stock_df["code"].tolist()
        print(f"Got {len(stk_list)} stocks for date {date}")
        return stk_list
    finally:
        bs.logout()


def load_stk_list_from_file(file_path: str = "./stk_data/stk_list.csv") -> List[str]:
    """从 CSV 文件加载股票列表"""
    if not os.path.exists(file_path):
        return []
    df = pd.read_csv(file_path)
    return df["code"].tolist()


def query_data(
    code: Optional[str] = None,
    code_location: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    frequency: str = "d",
    limit: int = 100,
) -> List[dict]:
    """
    从 TinyDB 查询数据

    Args:
        code: 股票代码
        code_location: 交易所 (sh/sz)
        start_date: 开始日期
        end_date: 结束日期
        frequency: 数据频率
        limit: 返回数量限制

    Returns:
        数据列表
    """
    Quote = Query()
    query = Quote.frequency == frequency

    if code:
        query = query & (Quote.code == code)
    if code_location:
        query = query & (Quote.code_location == code_location)
    if start_date:
        query = query & (Quote.date >= start_date)
    if end_date:
        query = query & (Quote.date <= end_date)

    results = quotes_table.search(query)
    return results[:limit]


def get_stats() -> dict:
    """获取数据库统计信息"""
    return {
        "total_records": len(quotes_table),
        "database_path": DB_PATH,
        "database_size": os.path.getsize(DB_PATH) if os.path.exists(DB_PATH) else 0,
    }


if __name__ == "__main__":
    """首次更新入库 - 获取最近一年的数据"""
    print("=" * 60)
    print("Baostock 首次更新入库")
    print("=" * 60)

    # 1. 获取股票列表（使用最近一个交易日）
    print("\n[1/3] 获取股票列表...")
    # 使用2024-01-02作为基准日期（确保有数据）
    stk_list = update_stk_list("2024-01-02")

    if not stk_list:
        print("错误：无法获取股票列表")
        exit(1)

    # 2. 下载并入库（最近一年）
    print("\n[2/3] 开始下载数据...")
    fromdate, todate = get_default_date_range()
    print(f"日期范围: {fromdate} 至 {todate}（最近一年）")

    result = download_and_save(
        stk_list,
        fromdate=fromdate,
        todate=todate,
        frequency="d",
        adjustflag="2",
        auto_clean=True,
    )

    # 3. 显示统计信息
    print("\n[3/3] 统计信息...")
    stats = get_stats()
    print("=" * 60)
    print(f"数据库路径: {stats['database_path']}")
    print(
        f"数据库大小: {stats['database_size']:,} bytes ({stats['database_size'] / 1024 / 1024:.2f} MB)"
    )
    print(f"总记录数: {stats['total_records']:,}")
    print(f"入库股票数: {result['total_stocks']}")
    print(f"新增记录数: {result['total_inserted']}")
    print("=" * 60)
    print("首次更新入库完成！")

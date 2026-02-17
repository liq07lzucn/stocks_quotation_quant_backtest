"""
Tushare + EasyQuotation + TinyDB 组合入库模块
整合多数据源：
- Tushare: 历史数据、财务指标、专业数据
- EasyQuotation: 实时行情数据
- TinyDB: 本地 JSON 数据库存储
"""
import datetime
import os
import site
import sys
from typing import Dict
from typing import List
from typing import Optional

# 修复导入冲突：优先使用 site-packages 中的包

sys.path.insert(0, site.getsitepackages()[0])

import easyquotation
import tushare as ts
from dotenv import load_dotenv
from tinydb import Query, TinyDB

# 加载环境变量
load_dotenv(verbose=True)

# 获取 Tushare Token
TUSHARE_TOKEN = os.getenv("TUSHARE_TOKEN", "")

# 确保在项目根目录运行
if os.path.basename(os.getcwd()) != "stocks_quotation_quant_backtest":
    os.chdir(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
    )

# TinyDB 配置
DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
    "data",
    "combined_db.json",
)

# 数据保留策略（默认365天，即一年）
DEFAULT_RETENTION_DAYS = 365

# 确保数据目录存在
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

# 初始化 TinyDB
db = TinyDB(DB_PATH)
quotes_table = db.table("quotes")
realtime_table = db.table("realtime")


def init_tushare() -> ts.pro_api:
    """
    初始化 Tushare API

    Returns:
        Tushare pro_api 实例
    """
    if not TUSHARE_TOKEN:
        raise ValueError(
            "TUSHARE_TOKEN not found in environment variables. Please check your .env file."
        )

    ts.set_token(TUSHARE_TOKEN)
    return ts.pro_api()


def get_default_date_range(days: int = DEFAULT_RETENTION_DAYS) -> tuple:
    """
    获取默认日期范围（最近 N 天）

    Args:
        days: 保留天数（默认365天）

    Returns:
        (fromdate, todate) 格式：(YYYYMMDD, YYYYMMDD)
    """
    today = datetime.date.today()
    from_date = today - datetime.timedelta(days=days)
    return from_date.strftime("%Y%m%d"), today.strftime("%Y%m%d")


def clean_old_data(
    retention_days: int = DEFAULT_RETENTION_DAYS,
    table=None,
) -> dict:
    """
    清理超过保留期限的旧数据

    Args:
        retention_days: 数据保留天数（默认365天）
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


def get_realtime_quotes() -> Dict:
    """
    使用 EasyQuotation 获取实时行情数据

    Returns:
        实时行情数据字典
    """
    quotation = easyquotation.use("sina")
    result = quotation.market_snapshot(prefix=True)
    return result


def transform_realtime_data(stocks_data: Dict) -> List[dict]:
    """
    将 EasyQuotation 实时数据转换为 TinyDB 文档格式

    Args:
        stocks_data: EasyQuotation 返回的数据字典

    Returns:
        转换后的文档列表
    """
    if not stocks_data:
        return []

    # 定义字段映射（EasyQuotation 字段名 -> TinyDB 字段名）
    field_mapping = {
        "name": "name",
        "open": "open_price",
        "close": "close_price",
        "now": "current_price",
        "high": "high_price",
        "low": "low_price",
        "buy": "buy_price",
        "sell": "sell_price",
        "turnover": "turnover",
        "volume": "volume",
        "bid1": "bid1_price",
        "bid1_volume": "bid1_volume",
        "bid2": "bid2_price",
        "bid2_volume": "bid2_volume",
        "bid3": "bid3_price",
        "bid3_volume": "bid3_volume",
        "bid4": "bid4_price",
        "bid4_volume": "bid4_volume",
        "bid5": "bid5_price",
        "bid5_volume": "bid5_volume",
        "ask1": "ask1_price",
        "ask1_volume": "ask1_volume",
        "ask2": "ask2_price",
        "ask2_volume": "ask2_volume",
        "ask3": "ask3_price",
        "ask3_volume": "ask3_volume",
        "ask4": "ask4_price",
        "ask4_volume": "ask4_volume",
        "ask5": "ask5_price",
        "ask5_volume": "ask5_volume",
        "date": "date",
        "time": "time",
    }

    documents = []
    today = datetime.date.today().strftime("%Y-%m-%d")

    for code_raw, stock_data in stocks_data.items():
        # 解析代码
        code_location = code_raw[0:2]  # sh/sz
        code = code_raw[2:]  # 股票代码

        # 构建文档
        doc = {
            "code": code,
            "code_location": code_location,
            "data_source": "easyquotation",
            "data_type": "realtime",
            "fetch_time": datetime.datetime.now().isoformat(),
        }

        # 转换字段
        for eq_field, db_field in field_mapping.items():
            if eq_field in stock_data:
                value = stock_data[eq_field]
                # 尝试转换为数值类型（除了特定字段）
                if db_field not in ["name", "date", "time"]:
                    try:
                        value = float(value)
                    except (ValueError, TypeError):
                        pass
                doc[db_field] = value

        # 如果没有日期，使用今天
        if "date" not in doc:
            doc["date"] = today

        # 生成唯一 ID
        doc_id = f"{code}_{code_location}_{doc.get('date', today)}_{doc.get('time', 'realtime')}"
        doc["doc_id"] = doc_id

        documents.append(doc)

    return documents


def fetch_tushare_daily(
    trade_date: Optional[str] = None,
    ts_code: Optional[str] = None,
) -> List[dict]:
    """
    从 Tushare 获取日线数据

    Args:
        trade_date: 交易日期，格式 YYYYMMDD（默认今天）
        ts_code: 股票代码，如 "000001.SZ"（默认获取全部）

    Returns:
        数据文档列表
    """
    pro = init_tushare()

    if trade_date is None:
        trade_date = datetime.date.today().strftime("%Y%m%d")

    try:
        if ts_code:
            # 获取单只股票数据
            df = pro.daily(ts_code=ts_code, trade_date=trade_date)
        else:
            # 获取全部股票数据
            df = pro.daily(trade_date=trade_date)

        if df is None or df.empty:
            print(f"No data from Tushare for date {trade_date}")
            return []

        documents = []
        for _, row in df.iterrows():
            # 解析代码
            ts_code_full = row.get("ts_code", "")
            if "." in ts_code_full:
                code, exchange = ts_code_full.split(".")
                code_location = exchange.lower()
            else:
                code = ts_code_full
                code_location = ""

            doc = {
                "code": code,
                "code_location": code_location,
                "date": row.get("trade_date", ""),
                "open_price": float(row.get("open", 0)),
                "high_price": float(row.get("high", 0)),
                "low_price": float(row.get("low", 0)),
                "close_price": float(row.get("close", 0)),
                "pre_close": float(row.get("pre_close", 0)),
                "price_change": float(row.get("change", 0)),
                "pct_change": float(row.get("pct_chg", 0)),
                "volume": float(row.get("vol", 0)),
                "amount": float(row.get("amount", 0)),
                "data_source": "tushare",
                "data_type": "daily",
            }

            # 生成唯一 ID
            doc_id = f"{code}_{code_location}_{doc['date']}_daily"
            doc["doc_id"] = doc_id

            documents.append(doc)

        print(f"Fetched {len(documents)} records from Tushare for {trade_date}")
        return documents

    except Exception as e:
        print(f"Error fetching Tushare data: {e}")
        return []


def data_to_tinydb(
    documents: List[dict],
    table=None,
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


def sync_realtime_to_db() -> dict:
    """
    同步实时行情数据到 TinyDB

    Returns:
        同步结果统计
    """
    print("Fetching realtime quotes from EasyQuotation...")
    realtime_data = get_realtime_quotes()

    if not realtime_data:
        return {"inserted": 0, "message": "No realtime data fetched"}

    print(f"Got {len(realtime_data)} stocks from EasyQuotation")

    # 转换数据格式
    documents = transform_realtime_data(realtime_data)

    # 入库（使用 realtime_table）
    result = data_to_tinydb(documents, table=realtime_table)

    return result


def sync_daily_to_db(
    trade_date: Optional[str] = None,
    auto_clean: bool = True,
) -> dict:
    """
    同步日线数据到 TinyDB

    Args:
        trade_date: 交易日期，格式 YYYYMMDD（默认今天）
        auto_clean: 是否自动清理旧数据（默认True）

    Returns:
        同步结果统计
    """
    if trade_date is None:
        trade_date = datetime.date.today().strftime("%Y%m%d")

    # 自动清理旧数据
    if auto_clean:
        clean_old_data()

    print(f"Fetching daily data from Tushare for {trade_date}...")

    # 获取日线数据
    documents = fetch_tushare_daily(trade_date=trade_date)

    if not documents:
        return {"inserted": 0, "message": "No daily data fetched"}

    # 入库（使用 quotes_table）
    result = data_to_tinydb(documents, table=quotes_table)

    return result


def sync_all(
    trade_date: Optional[str] = None,
    auto_clean: bool = True,
) -> dict:
    """
    同步所有数据（实时行情 + 日线数据）

    Args:
        trade_date: 交易日期，格式 YYYYMMDD（默认今天）
        auto_clean: 是否自动清理旧数据（默认True）

    Returns:
        同步结果统计
    """
    print("=" * 60)
    print("Starting Combined Data Sync")
    print("=" * 60)

    # 1. 同步日线数据
    print("\n[1/2] Syncing daily data from Tushare...")
    daily_result = sync_daily_to_db(trade_date=trade_date, auto_clean=auto_clean)

    # 2. 同步实时数据
    print("\n[2/2] Syncing realtime data from EasyQuotation...")
    realtime_result = sync_realtime_to_db()

    # 统计
    summary = {
        "daily_inserted": daily_result.get("inserted", 0),
        "realtime_inserted": realtime_result.get("inserted", 0),
        "total_inserted": daily_result.get("inserted", 0)
        + realtime_result.get("inserted", 0),
        "database_path": DB_PATH,
    }

    print("\n" + "=" * 60)
    print("Sync Summary")
    print("=" * 60)
    print(f"Daily data inserted: {summary['daily_inserted']}")
    print(f"Realtime data inserted: {summary['realtime_inserted']}")
    print(f"Total inserted: {summary['total_inserted']}")
    print(f"Database: {DB_PATH}")
    print("=" * 60)

    return summary


def query_data(
    code: Optional[str] = None,
    code_location: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    data_type: str = "daily",
    limit: int = 100,
) -> List[dict]:
    """
    从 TinyDB 查询数据

    Args:
        code: 股票代码
        code_location: 交易所 (sh/sz)
        start_date: 开始日期
        end_date: 结束日期
        data_type: 数据类型 (daily/realtime)
        limit: 返回数量限制

    Returns:
        数据列表
    """
    table = quotes_table if data_type == "daily" else realtime_table
    Quote = Query()
    query = Quote.data_type == data_type

    if code:
        query = query & (Quote.code == code)
    if code_location:
        query = query & (Quote.code_location == code_location)
    if start_date:
        query = query & (Quote.date >= start_date)
    if end_date:
        query = query & (Quote.date <= end_date)

    results = table.search(query)
    return results[:limit]


def get_stats() -> dict:
    """获取数据库统计信息"""
    return {
        "daily_records": len(quotes_table),
        "realtime_records": len(realtime_table),
        "total_records": len(quotes_table) + len(realtime_table),
        "database_path": DB_PATH,
        "database_size": os.path.getsize(DB_PATH) if os.path.exists(DB_PATH) else 0,
    }


def get_trade_dates(start_date: str, end_date: str) -> List[str]:
    """
    获取指定日期范围内的所有交易日（自动排除周末）

    Args:
        start_date: 开始日期，格式 YYYYMMDD
        end_date: 结束日期，格式 YYYYMMDD

    Returns:
        交易日列表（字符串格式 YYYYMMDD）
    """
    # 解析日期
    start = datetime.datetime.strptime(start_date, "%Y%m%d").date()
    end = datetime.datetime.strptime(end_date, "%Y%m%d").date()

    trade_dates = []
    current = start

    while current <= end:
        # 排除周末 (5=周六, 6=周日)
        if current.weekday() < 5:
            trade_dates.append(current.strftime("%Y%m%d"))
        current += datetime.timedelta(days=1)

    return trade_dates


def sync_history_data(
    days: int = 365,
    auto_clean: bool = False,
    end_date: str = None,
) -> dict:
    """
    同步指定天数的历史日线数据

    Args:
        days: 获取多少天的历史数据（默认365天）
        auto_clean: 是否自动清理旧数据（默认False，保留历史数据）
        end_date: 结束日期，格式 YYYYMMDD（默认今天）

    Returns:
        同步结果统计
    """
    print("=" * 60)
    print(f"Syncing {days} days of historical data")
    print("=" * 60)

    # 计算日期范围
    if end_date is None:
        today = datetime.date.today()
        end_date = today.strftime("%Y%m%d")
    else:
        today = datetime.datetime.strptime(end_date, "%Y%m%d").date()

    start_date = (today - datetime.timedelta(days=days)).strftime("%Y%m%d")

    print(f"\nDate range: {start_date} to {end_date}")

    # 获取交易日列表
    print("\nFetching trade calendar...")
    trade_dates = get_trade_dates(start_date, end_date)

    if not trade_dates:
        print("No trade dates found!")
        return {"total_inserted": 0, "message": "No trade dates found"}

    print(f"Found {len(trade_dates)} trade days")

    # 自动清理旧数据
    if auto_clean:
        clean_old_data(retention_days=days + 30)

    total_inserted = 0
    total_errors = 0

    # 遍历每个交易日获取数据
    for i, trade_date in enumerate(trade_dates):
        print(f"\n[{i+1}/{len(trade_dates)}] Processing {trade_date}...")

        try:
            documents = fetch_tushare_daily(trade_date=trade_date)

            if documents:
                result = data_to_tinydb(documents, table=quotes_table)
                total_inserted += result.get("inserted", 0)
            else:
                print(f"  No data for {trade_date}")

        except Exception as e:
            print(f"  Error processing {trade_date}: {e}")
            total_errors += 1
            continue

    summary = {
        "total_days": len(trade_dates),
        "total_inserted": total_inserted,
        "total_errors": total_errors,
        "date_range": f"{start_date} to {end_date}",
        "database_path": DB_PATH,
    }

    print("\n" + "=" * 60)
    print("Historical Data Sync Summary")
    print("=" * 60)
    print(f"Total trade days: {summary['total_days']}")
    print(f"Total inserted: {summary['total_inserted']}")
    print(f"Total errors: {summary['total_errors']}")
    print(f"Database: {DB_PATH}")
    print("=" * 60)

    return summary


if __name__ == "__main__":
    """主程序入口"""
    print("=" * 60)
    print("Tushare + EasyQuotation + TinyDB 组合入库")
    print("=" * 60)

    # 检查 Tushare Token
    if not TUSHARE_TOKEN:
        print("错误：未找到 TUSHARE_TOKEN 环境变量")
        print("请确保 .env 文件中包含：TUSHARE_TOKEN=your_token_here")
        sys.exit(1)

    print(f"\nDatabase path: {DB_PATH}")
    print(f"Tushare Token: {TUSHARE_TOKEN[:10]}...{TUSHARE_TOKEN[-4:]}")

    # 选择运行模式
    import argparse

    parser = argparse.ArgumentParser(description="Stock data collection tool")
    parser.add_argument(
        "--mode",
        choices=["daily", "realtime", "history", "all"],
        default="all",
        help="Sync mode: daily (today only), realtime (current quotes), history (past year), all (daily+realtime)",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=365,
        help="Number of days for history mode (default: 365)",
    )
    args = parser.parse_args()

    if args.mode == "history":
        # 导入历史数据
        result = sync_history_data(days=args.days)
    elif args.mode == "daily":
        # 仅导入今日日线数据
        result = sync_daily_to_db(auto_clean=True)
    elif args.mode == "realtime":
        # 仅导入实时数据
        result = sync_realtime_to_db()
    else:
        # 默认：导入今日日线 + 实时数据
        result = sync_all(auto_clean=True)

    # 显示统计
    print("\n[Statistics]")
    stats = get_stats()
    print(f"Daily records: {stats['daily_records']}")
    print(f"Realtime records: {stats['realtime_records']}")
    print(f"Total records: {stats['total_records']}")
    print(
        f"Database size: {stats['database_size']:,} bytes ({stats['database_size'] / 1024 / 1024:.2f} MB)"
    )

    print("\nSync completed!")

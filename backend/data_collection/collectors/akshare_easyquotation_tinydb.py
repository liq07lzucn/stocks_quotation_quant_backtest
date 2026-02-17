"""
AkShare + EasyQuotation + TinyDB 组合入库模块
整合多数据源：
- AkShare: 开源免费，无需 Token，支持历史数据、实时行情
- EasyQuotation: 实时行情数据
- TinyDB: 本地 JSON 数据库存储
"""
import datetime
import os
import sys
from typing import Dict
from typing import List
from typing import Optional

import akshare as ak
import easyquotation
from dotenv import load_dotenv
from tinydb import Query
from tinydb import TinyDB

# 加载环境变量
load_dotenv(verbose=True)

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


def fetch_akshare_daily(
    symbol: str = "000001",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    adjust: str = "qfq",
) -> List[dict]:
    """
    从 AkShare 获取日线数据

    Args:
        symbol: 股票代码，如 "000001"（平安银行）
        start_date: 开始日期，格式 YYYYMMDD（默认一年前）
        end_date: 结束日期，格式 YYYYMMDD（默认今天）
        adjust: 复权类型 (qfq=前复权, hfq=后复权, 空字符串=不复权)

    Returns:
        数据文档列表
    """
    if start_date is None or end_date is None:
        start_date, end_date = get_default_date_range()

    try:
        # 使用 AkShare 获取历史数据
        df = ak.stock_zh_a_hist(
            symbol=symbol,
            period="daily",
            start_date=start_date,
            end_date=end_date,
            adjust=adjust,
        )

        if df is None or df.empty:
            print(f"No data from AkShare for {symbol}")
            return []

        documents = []
        for _, row in df.iterrows():
            # AkShare 字段说明:
            # 日期, 股票代码, 开盘, 收盘, 最高, 最低, 成交量, 成交额,
            # 振幅, 涨跌幅, 涨跌额, 换手率
            code = row.get("股票代码", symbol)
            # 根据代码前缀判断交易所
            if code.startswith("6"):
                code_location = "sh"
            else:
                code_location = "sz"

            # 处理日期格式（AkShare 返回的可能是 date 对象）
            date_value = row.get("日期", "")
            if hasattr(date_value, "strftime"):
                date_str = date_value.strftime("%Y-%m-%d")
            else:
                date_str = str(date_value)

            doc = {
                "code": code,
                "code_location": code_location,
                "date": date_str,
                "open_price": float(row.get("开盘", 0)),
                "high_price": float(row.get("最高", 0)),
                "low_price": float(row.get("最低", 0)),
                "close_price": float(row.get("收盘", 0)),
                "volume": float(row.get("成交量", 0)),
                "amount": float(row.get("成交额", 0)),
                "amplitude": float(row.get("振幅", 0)),
                "pct_change": float(row.get("涨跌幅", 0)),
                "price_change": float(row.get("涨跌额", 0)),
                "turnover": float(row.get("换手率", 0)),
                "data_source": "akshare",
                "data_type": "daily",
                "adjust": adjust,
            }

            # 生成唯一 ID
            doc_id = f"{code}_{code_location}_{doc['date']}_daily"
            doc["doc_id"] = doc_id

            documents.append(doc)

        print(f"Fetched {len(documents)} records from AkShare for {symbol}")
        return documents

    except Exception as e:
        print(f"Error fetching AkShare data for {symbol}: {e}")
        return []


def fetch_akshare_all_stocks(
    start_date: Optional[str] = None, end_date: Optional[str] = None
) -> List[dict]:
    """
    获取所有 A 股的历史数据

    Args:
        start_date: 开始日期，格式 YYYYMMDD
        end_date: 结束日期，格式 YYYYMMDD

    Returns:
        所有股票的日线数据列表
    """
    try:
        # 获取股票列表
        print("Fetching stock list...")
        stock_df = ak.stock_zh_a_spot_em()
        symbols = stock_df["代码"].tolist()
        print(f"Found {len(symbols)} stocks")

        all_documents = []
        total_stocks = len(symbols)

        # 限制只获取前 N 只股票（用于测试）
        limit = int(os.getenv("AKSHARE_STOCK_LIMIT", "100"))
        if limit > 0:
            symbols = symbols[:limit]
            print(
                f"Limited to first {limit} stocks (set AKSHARE_STOCK_LIMIT=0 for all)"
            )

        for i, symbol in enumerate(symbols):
            print(f"[{i+1}/{len(symbols)}] Processing {symbol}...")
            documents = fetch_akshare_daily(
                symbol=symbol, start_date=start_date, end_date=end_date
            )
            all_documents.extend(documents)

        print(
            f"\nTotal fetched: {len(all_documents)} records from {len(symbols)} stocks"
        )
        return all_documents

    except Exception as e:
        print(f"Error fetching all stocks: {e}")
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
    symbol: str = "000001",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    auto_clean: bool = True,
) -> dict:
    """
    同步日线数据到 TinyDB

    Args:
        symbol: 股票代码（默认平安银行）
        start_date: 开始日期，格式 YYYYMMDD
        end_date: 结束日期，格式 YYYYMMDD
        auto_clean: 是否自动清理旧数据（默认True）

    Returns:
        同步结果统计
    """
    if start_date is None or end_date is None:
        start_date, end_date = get_default_date_range()

    # 自动清理旧数据
    if auto_clean:
        clean_old_data()

    print(
        f"Fetching daily data from AkShare for {symbol} ({start_date} to {end_date})..."
    )

    # 获取日线数据
    documents = fetch_akshare_daily(
        symbol=symbol, start_date=start_date, end_date=end_date
    )

    if not documents:
        return {"inserted": 0, "message": "No daily data fetched"}

    # 入库（使用 quotes_table）
    result = data_to_tinydb(documents, table=quotes_table)

    return result


def sync_all_stocks(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    auto_clean: bool = True,
) -> dict:
    """
    同步所有 A 股的历史数据到 TinyDB

    Args:
        start_date: 开始日期，格式 YYYYMMDD
        end_date: 结束日期，格式 YYYYMMDD
        auto_clean: 是否自动清理旧数据（默认True）

    Returns:
        同步结果统计
    """
    if start_date is None or end_date is None:
        start_date, end_date = get_default_date_range()

    print("=" * 60)
    print("Syncing all A-share stocks historical data")
    print("=" * 60)
    print(f"Date range: {start_date} to {end_date}")

    # 自动清理旧数据
    if auto_clean:
        clean_old_data()

    # 获取所有股票数据
    all_documents = fetch_akshare_all_stocks(start_date=start_date, end_date=end_date)

    if not all_documents:
        return {"inserted": 0, "message": "No data fetched"}

    # 入库
    result = data_to_tinydb(all_documents, table=quotes_table)

    summary = {
        "total_inserted": result.get("inserted", 0),
        "date_range": f"{start_date} to {end_date}",
        "database_path": DB_PATH,
    }

    print("\n" + "=" * 60)
    print("Sync Summary")
    print("=" * 60)
    print(f"Total inserted: {summary['total_inserted']}")
    print(f"Database: {DB_PATH}")
    print("=" * 60)

    return summary


def sync_all(
    symbol: str = "000001",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    auto_clean: bool = True,
) -> dict:
    """
    同步所有数据（日线数据 + 实时行情）

    Args:
        symbol: 股票代码（默认平安银行）
        start_date: 开始日期，格式 YYYYMMDD
        end_date: 结束日期，格式 YYYYMMDD
        auto_clean: 是否自动清理旧数据（默认True）

    Returns:
        同步结果统计
    """
    print("=" * 60)
    print("Starting Combined Data Sync")
    print("=" * 60)

    # 1. 同步日线数据
    print("\n[1/2] Syncing daily data from AkShare...")
    daily_result = sync_daily_to_db(
        symbol=symbol, start_date=start_date, end_date=end_date, auto_clean=auto_clean
    )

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


if __name__ == "__main__":
    """主程序入口"""
    print("=" * 60)
    print("AkShare + EasyQuotation + TinyDB 组合入库")
    print("=" * 60)

    # 选择运行模式
    import argparse

    parser = argparse.ArgumentParser(
        description="Stock data collection tool (AkShare version)"
    )
    parser.add_argument(
        "--mode",
        choices=["single", "all_stocks", "realtime", "combined"],
        default="combined",
        help="Sync mode: single (one stock), all_stocks (all A-shares), realtime (current quotes), combined (single+realtime)",
    )
    parser.add_argument(
        "--symbol",
        type=str,
        default="000001",
        help="Stock symbol for single mode (default: 000001)",
    )
    parser.add_argument("--start-date", type=str, help="Start date in YYYYMMDD format")
    parser.add_argument("--end-date", type=str, help="End date in YYYYMMDD format")
    parser.add_argument(
        "--limit",
        type=int,
        default=100,
        help="Limit number of stocks for all_stocks mode (default: 100, 0=all)",
    )
    args = parser.parse_args()

    # 设置日期范围
    if args.start_date is None or args.end_date is None:
        args.start_date, args.end_date = get_default_date_range()
        print(f"Using default date range: {args.start_date} to {args.end_date}")

    # 设置股票数量限制
    if args.limit >= 0:
        os.environ["AKSHARE_STOCK_LIMIT"] = str(args.limit)

    # 根据模式执行
    if args.mode == "single":
        # 单只股票
        result = sync_daily_to_db(
            symbol=args.symbol, start_date=args.start_date, end_date=args.end_date
        )
    elif args.mode == "all_stocks":
        # 所有 A 股
        result = sync_all_stocks(start_date=args.start_date, end_date=args.end_date)
    elif args.mode == "realtime":
        # 仅实时数据
        result = sync_realtime_to_db()
    else:
        # 组合模式：单只股票 + 实时数据
        result = sync_all(
            symbol=args.symbol, start_date=args.start_date, end_date=args.end_date
        )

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

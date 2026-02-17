"""
股票数据服务层（带自动入库）
支持 AkShare 数据获取 + 内存缓存 + 自动持久化到 TinyDB
"""
import datetime
import os
import sys
import time
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

import akshare as ak
from tinydb import Query
from tinydb import TinyDB

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

# 内存缓存（60秒）
_cache = {}
_cache_time = {}
CACHE_DURATION = 60

# TinyDB 配置
DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "stock_db.json"
)
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
db = TinyDB(DB_PATH)
kline_table = db.table("kline")  # K线数据表
stock_info_table = db.table("stock_info")  # 股票信息表


def get_cache(key: str) -> Optional[Any]:
    """获取内存缓存数据"""
    if key in _cache and key in _cache_time:
        if time.time() - _cache_time[key] < CACHE_DURATION:
            return _cache[key]
        else:
            del _cache[key]
            del _cache_time[key]
    return None


def set_cache(key: str, value: Any):
    """设置内存缓存数据"""
    _cache[key] = value
    _cache_time[key] = time.time()


def clear_cache():
    """清理内存缓存"""
    _cache.clear()
    _cache_time.clear()


def get_cache_info() -> Dict:
    """获取缓存信息"""
    now = time.time()
    valid_keys = [k for k, t in _cache_time.items() if now - t < CACHE_DURATION]
    return {
        "memory_cache_keys": len(_cache),
        "valid_keys": len(valid_keys),
        "cache_duration": CACHE_DURATION,
        "db_path": DB_PATH,
        "kline_records": len(kline_table),
        "stock_info_records": len(stock_info_table),
    }


def preload_stock_list():
    """预加载股票列表（在服务器启动时调用）"""
    print("Pre-loading stock list from AkShare (this may take ~60 seconds)...")
    try:
        stock_service.get_all_stocks()
        print("Stock list pre-loaded successfully!")
    except Exception as e:
        print(f"Failed to pre-load stock list: {e}")


class StockDataService:
    """股票数据服务类 - 支持自动入库"""

    @staticmethod
    def _get_db():
        """获取数据库实例（线程安全）"""
        return db, kline_table, stock_info_table

    @staticmethod
    def get_stock_info(symbol: str, auto_save: bool = True) -> Optional[Dict]:
        """
        获取股票基本信息（自动入库）
        """
        cache_key = f"stock_info:{symbol}"

        # 1. 检查内存缓存
        cached = get_cache(cache_key)
        if cached:
            return cached

        # 2. 检查数据库
        if auto_save:
            Quote = Query()
            db_info = stock_info_table.get(Quote.code == symbol)
            if db_info:
                # 检查是否过期（1小时）
                update_time = db_info.get("update_time", "")
                if update_time:
                    try:
                        last_update = datetime.datetime.fromisoformat(update_time)
                        if (datetime.datetime.now() - last_update).seconds < 3600:
                            set_cache(cache_key, db_info)
                            return db_info
                    except:
                        pass

        # 3. 从 AkShare 获取
        try:
            df = ak.stock_zh_a_spot_em()
            stock_row = df[df["代码"] == symbol]

            if stock_row.empty:
                return None

            row = stock_row.iloc[0]
            code_location = "sh" if symbol.startswith("6") else "sz"

            info = {
                "code": symbol,
                "code_location": code_location,
                "name": row.get("名称", ""),
                "latest_price": float(row.get("最新价", 0)),
                "change": float(row.get("涨跌幅", 0)),
                "change_amount": float(row.get("涨跌额", 0)),
                "volume": float(row.get("成交量", 0)),
                "amount": float(row.get("成交额", 0)),
                "open": float(row.get("今开", 0)),
                "high": float(row.get("最高", 0)),
                "low": float(row.get("最低", 0)),
                "pre_close": float(row.get("昨收", 0)),
                "turnover": float(row.get("换手率", 0)),
                "pe": float(row.get("市盈率-动态", 0)),
                "pb": float(row.get("市净率", 0)),
                "market_cap": float(row.get("总市值", 0)),
                "update_time": datetime.datetime.now().isoformat(),
            }

            # 4. 存入内存缓存
            set_cache(cache_key, info)

            # 5. 存入数据库（自动入库）
            if auto_save:
                Quote = Query()
                existing = stock_info_table.get(Quote.code == symbol)
                if existing:
                    stock_info_table.update(info, Query().code == symbol)
                else:
                    stock_info_table.insert(info)
                print(f"[AutoSave] Stock info saved: {symbol}")

            return info

        except Exception as e:
            print(f"Error fetching stock info for {symbol}: {e}")
            return None

    @staticmethod
    def get_kline_data(
        symbol: str,
        period: str = "daily",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        adjust: str = "qfq",
        auto_save: bool = True,
    ) -> List[Dict]:
        """
        获取 K 线数据（自动入库）
        """
        cache_key = f"kline:{symbol}:{period}:{start_date}:{end_date}:{adjust}"

        # 1. 检查内存缓存
        cached = get_cache(cache_key)
        if cached:
            return cached

        # 2. 检查数据库
        if auto_save:
            Quote = Query()
            db_records = kline_table.search(
                (Quote.code == symbol)
                & (Quote.period == period)
                & (Quote.adjust == adjust)
            )
            if db_records:
                # 检查数据完整性（至少30条）
                if len(db_records) >= 30:
                    # 按日期排序
                    db_records = sorted(db_records, key=lambda x: x.get("date", ""))
                    set_cache(cache_key, db_records)
                    print(
                        f"[CacheHit] Kline from DB: {symbol} ({len(db_records)} records)"
                    )
                    return db_records

        # 3. 从 AkShare 获取
        if end_date is None:
            end_date = datetime.date.today().strftime("%Y%m%d")
        if start_date is None:
            start = datetime.datetime.strptime(
                end_date, "%Y%m%d"
            ).date() - datetime.timedelta(days=365)
            start_date = start.strftime("%Y%m%d")

        try:
            ak_period = "daily"
            if period == "weekly":
                ak_period = "weekly"
            elif period == "monthly":
                ak_period = "monthly"

            df = ak.stock_zh_a_hist(
                symbol=symbol,
                period=ak_period,
                start_date=start_date,
                end_date=end_date,
                adjust=adjust,
            )

            if df is None or df.empty:
                return []

            code_location = "sh" if symbol.startswith("6") else "sz"
            documents = []

            for _, row in df.iterrows():
                date_value = row.get("日期", "")
                if hasattr(date_value, "strftime"):
                    date_str = date_value.strftime("%Y-%m-%d")
                else:
                    date_str = str(date_value)

                doc = {
                    "code": symbol,
                    "code_location": code_location,
                    "period": period,
                    "adjust": adjust,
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
                    "update_time": datetime.datetime.now().isoformat(),
                }

                # 生成唯一ID
                doc["doc_id"] = f"{symbol}_{code_location}_{date_str}_{period}_{adjust}"
                documents.append(doc)

            # 4. 存入内存缓存
            set_cache(cache_key, documents)

            # 5. 存入数据库（自动入库，去重）
            if auto_save and documents:
                Quote = Query()
                saved_count = 0

                for doc in documents:
                    existing = kline_table.get(Quote.doc_id == doc["doc_id"])
                    if not existing:
                        kline_table.insert(doc)
                        saved_count += 1

                print(
                    f"[AutoSave] Kline saved: {symbol} ({saved_count}/{len(documents)} new records)"
                )

            return documents

        except Exception as e:
            print(f"Error fetching kline data for {symbol}: {e}")
            return []

    @staticmethod
    def search_stocks(keyword: str) -> List[Dict]:
        """搜索股票（使用预加载的股票列表）"""
        cache_key = f"search:{keyword}"
        cached = get_cache(cache_key)
        if cached:
            return cached

        # Use pre-loaded all_stocks cache instead of calling API again
        all_stocks = get_cache("all_stocks")
        if not all_stocks:
            all_stocks = StockDataService.get_all_stocks()

        # Filter by keyword
        keyword_lower = keyword.lower()
        matches = [
            stock
            for stock in all_stocks
            if keyword_lower in stock.get("code", "").lower()
            or keyword_lower in stock.get("name", "").lower()
        ]

        results = matches[:20]
        set_cache(cache_key, results)
        return results

    @staticmethod
    def get_all_stocks() -> List[Dict]:
        """获取所有 A 股列表"""
        cache_key = "all_stocks"
        cached = get_cache(cache_key)
        if cached:
            return cached

        try:
            df = ak.stock_zh_a_spot_em()
            stocks = []

            for _, row in df.iterrows():
                code = row.get("代码", "")
                code_location = "sh" if code.startswith("6") else "sz"

                stocks.append(
                    {
                        "code": code,
                        "code_location": code_location,
                        "name": row.get("名称", ""),
                        "price": float(row.get("最新价", 0)),
                        "change": float(row.get("涨跌幅", 0)),
                        "market_cap": float(row.get("总市值", 0)),
                    }
                )

            set_cache(cache_key, stocks)
            return stocks

        except Exception as e:
            print(f"Error fetching all stocks: {e}")
            return []


# 全局服务实例
stock_service = StockDataService()

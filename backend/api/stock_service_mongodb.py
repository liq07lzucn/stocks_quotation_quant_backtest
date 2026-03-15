"""
股票数据服务层 - MongoDB 版本
从 MongoDB 读取日线数据，提供字段映射适配
"""
import os
from typing import Dict
from typing import List
from typing import Optional

import pandas as pd
from pymongo import MongoClient

from backend.strategies.magic_five_lines_strategy import MagicFiveLinesStrategy
from backend.strategies.td_sequential_strategy import TDSequentialStrategy

# 导入策略模块

# MongoDB 连接配置

MONGO_HOST = os.environ.get("MONGO_HOST", "localhost")
MONGO_PORT = int(os.environ.get("MONGO_PORT", 27017))
MONGO_USERNAME = os.environ.get("MONGO_USER", "mongo_ptdYMX")
MONGO_PASSWORD = os.environ.get("MONGO_PASS", "mongo_ps83jE")
MONGO_DATABASE = os.environ.get("MONGO_DB", "db_stocks")

# MongoDB 连接配置
MONGO_URI = f"mongodb://{MONGO_USERNAME}:{MONGO_PASSWORD}@{MONGO_HOST}:{MONGO_PORT}/"
MONGO_TIMEOUT = 10000  # 10 秒超时
MONGO_POOL_SIZE = 50  # 连接池大小

# MongoDB 连接（单例模式）
_client = None
_db = None


def get_db():
    """获取 MongoDB 数据库连接（单例模式 + 连接池）"""
    global _client, _db
    if _client is None:
        _client = MongoClient(
            MONGO_URI,
            serverSelectionTimeoutMS=MONGO_TIMEOUT,
            socketTimeoutMS=MONGO_TIMEOUT,
            connectTimeoutMS=MONGO_TIMEOUT,
            maxPoolSize=MONGO_POOL_SIZE,
            retryWrites=True,
            retryReads=True,
        )
        _db = _client[MONGO_DATABASE]

        # 预连接测试
        try:
            _db.command("ping")
            print("✅ MongoDB 连接成功")
        except Exception as e:
            print(f"❌ MongoDB 连接失败：{e}")
            raise
    return _db


def test_mongodb_connection():
    """测试 MongoDB 连接"""
    try:
        db = get_db()
        result = db.command("ping")
        return True, "connected"
    except Exception as e:
        return False, str(e)


def normalize_stock_data(doc: Dict) -> Dict:
    """
    标准化股票数据字段（兼容两种数据源）

    支持两种字段格式:
    1. stocks_table: close, open, high, low
    2. co_stocks: close_price, open_price, high_price, low_price

    统一输出前端期望的格式:
    - close_price, open_price, high_price, low_price
    - vol → volume
    - pct_chg → change_percent
    - change → change_amount
    """
    # 兼容两种字段名格式
    close_price = doc.get("close_price") or doc.get("close", 0)
    open_price = doc.get("open_price") or doc.get("open", 0)
    high_price = doc.get("high_price") or doc.get("high", 0)
    low_price = doc.get("low_price") or doc.get("low", 0)

    return {
        "date": doc.get("date", ""),
        "code": doc.get("code", ""),
        "close_price": float(close_price),
        "open_price": float(open_price),
        "high_price": float(high_price),
        "low_price": float(low_price),
        "volume": float(doc.get("vol", doc.get("volume", 0))),  # vol 或 volume → volume
        "amount": float(doc.get("amount", 0)),
        "change_percent": float(doc.get("pct_chg", doc.get("change_percent", 0))),
        "change_amount": float(doc.get("change", doc.get("change_amount", 0))),
        "pre_close": float(doc.get("pre_close", 0)),
        "name": doc.get("name", ""),
    }


class StockServiceMongoDB:
    """MongoDB 股票数据服务"""

    @staticmethod
    def get_stock_info(symbol: str) -> Optional[Dict]:
        """
        获取股票基本信息

        Args:
            symbol: 股票代码（如 000001）

        Returns:
            股票信息字典
        """
        try:
            db = get_db()
            col = db["stocks_table"]

            # 查询最新数据
            latest = col.find_one({"code": symbol}, sort=[("date", -1)])

            if not latest:
                return None

            # 获取股票名称（从 co_stocks）
            co_col = db["co_stocks"]
            co_info = co_col.find_one({"code": symbol})
            name = co_info.get("name", "") if co_info else ""

            return {
                "code": symbol,
                "name": name,
                "code_location": "sh" if symbol.startswith("6") else "sz",
            }

        except Exception as e:
            print(f"Error fetching stock info for {symbol}: {e}")
            return None

    @staticmethod
    def get_kline_data(
        symbol: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 1000,
        period: str = "daily",
        adjust: str = "qfq",
    ) -> List[Dict]:
        """
        获取 K 线数据（支持周期和复权参数）

        Args:
            symbol: 股票代码
            start_date: 开始日期 YYYYMMDD
            end_date: 结束日期 YYYYMMDD
            limit: 返回数量限制
            period: 周期 (daily/weekly/monthly)
            adjust: 复权类型 (qfq/hfq)

        Returns:
            K 线数据列表
        """
        try:
            db = get_db()
            col = db["stocks_table"]

            # 构建查询条件（date 字段是字符串类型）
            query = {"code": symbol}
            if start_date:
                query["date"] = {"$gte": start_date}
            if end_date:
                if "date" in query:
                    query["date"]["$lte"] = end_date
                else:
                    query["date"] = {"$lte": end_date}

            # 查询原始数据
            cursor = col.find(query).sort("date", 1)  # 按日期正序
            daily_data = list(cursor)

            # 标准化数据
            result = [normalize_stock_data(doc) for doc in daily_data]

            # 按周期聚合（周线/月线）
            if period == "weekly":
                result = aggregate_weekly_kline(result)
            elif period == "monthly":
                result = aggregate_monthly_kline(result)

            # 应用限制
            if limit and len(result) > limit:
                result = result[-limit:]

            return result

        except Exception as e:
            print(f"Error fetching kline data for {symbol}: {e}")
            return []

    @staticmethod
    def get_realtime_quote(symbol: str) -> Optional[Dict]:
        """
        获取实时行情（包含股票名称）

        Args:
            symbol: 股票代码

        Returns:
            实时行情数据
        """
        try:
            db = get_db()
            col = db["stocks_table"]

            # 查询最新行情数据
            latest = col.find_one({"code": symbol}, sort=[("date", -1)])

            if not latest:
                return None

            # 获取股票名称（从 co_stocks 表）
            co_col = db["co_stocks"]
            co_info = co_col.find_one({"code": symbol})
            name = co_info.get("name", "") if co_info else ""

            # 标准化数据并添加名称
            quote = normalize_stock_data(latest)
            quote["name"] = name
            quote["code_location"] = "sh" if symbol.startswith("6") else "sz"

            return quote

        except Exception as e:
            print(f"Error fetching realtime quote for {symbol}: {e}")
            return None

    @staticmethod
    def get_all_stocks() -> List[Dict]:
        """
        获取所有 A 股列表

        Returns:
            所有股票列表
        """
        try:
            db = get_db()
            col = db["co_stocks"]

            # 查询所有股票，去重
            pipeline = [
                {
                    "$group": {
                        "_id": "$code",
                        "code": {"$first": "$code"},
                        "name": {"$first": "$name"},
                    }
                },
                {"$sort": {"code": 1}},
            ]

            results = list(col.aggregate(pipeline))

            return [
                {
                    "code": doc.get("code", ""),
                    "name": doc.get("name", ""),
                    "code_location": (
                        "sh" if doc.get("code", "").startswith("6") else "sz"
                    ),
                }
                for doc in results
            ]

        except Exception as e:
            print(f"Error fetching all stocks: {e}")
            return []

    @staticmethod
    def search_stocks(keyword: str) -> List[Dict]:
        """
        搜索股票（支持代码和名称）

        Args:
            keyword: 搜索关键词（代码或名称）

        Returns:
            搜索结果列表
        """
        try:
            db = get_db()
            col = db["co_stocks"]

            # 搜索代码或名称
            search_query = {
                "$or": [
                    {"code": {"$regex": f"^{keyword}", "$options": "i"}},
                    {"name": {"$regex": keyword, "$options": "i"}},
                ]
            }

            # 查询最多 20 条，去重
            pipeline = [
                {"$match": search_query},
                {
                    "$group": {
                        "_id": "$code",
                        "code": {"$first": "$code"},
                        "name": {"$first": "$name"},
                    }
                },
                {"$sort": {"code": 1}},
                {"$limit": 20},
            ]

            results = list(col.aggregate(pipeline))

            return [
                {
                    "code": doc.get("code", ""),
                    "name": doc.get("name", ""),
                    "code_location": (
                        "sh" if doc.get("code", "").startswith("6") else "sz"
                    ),
                }
                for doc in results
            ]

        except Exception as e:
            print(f"Error searching stocks: {e}")
            return []


def aggregate_weekly_kline(daily_data: List[Dict]) -> List[Dict]:
    """
    将日线数据聚合为周线

    规则:
    - open: 周一开盘价
    - close: 周五收盘价
    - high: 周内最高价
    - low: 周内最低价
    - volume: 周成交量总和
    """
    from datetime import datetime

    if not daily_data:
        return []

    weekly_data = []
    current_week = None
    week_data = []

    for day in daily_data:
        # 解析日期
        date_str = day.get("date", "")
        try:
            date_obj = datetime.strptime(date_str, "%Y%m%d")
            iso_calendar = date_obj.isocalendar()
            week_key = f"{iso_calendar[0]}-W{iso_calendar[1]:02d}"  # 年 -W 周数
        except:
            continue

        # 如果是新的一周，保存上一周数据
        if week_key != current_week:
            if week_data:
                weekly_data.append(create_weekly_kline(week_data))
            current_week = week_key
            week_data = []

        week_data.append(day)

    # 处理最后一周
    if week_data:
        weekly_data.append(create_weekly_kline(week_data))

    return weekly_data


def create_weekly_kline(week_data: List[Dict]) -> Dict:
    """从一周的日线数据创建周 K 线"""
    if not week_data:
        return {}

    # 周开盘（周一开盘）
    open_price = week_data[0].get("open_price", 0)
    # 周收盘（周五收盘）
    close_price = week_data[-1].get("close_price", 0)
    # 周最高
    high_price = max(day.get("high_price", 0) for day in week_data)
    # 周最低
    low_price = min(day.get("low_price", 0) for day in week_data)
    # 周成交量
    volume = sum(day.get("volume", 0) for day in week_data)
    # 周成交额
    amount = sum(day.get("amount", 0) for day in week_data)
    # 周日期（使用周五的日期）
    date = week_data[-1].get("date", "")

    return {
        "date": date,
        "code": week_data[0].get("code", ""),
        "open_price": open_price,
        "close_price": close_price,
        "high_price": high_price,
        "low_price": low_price,
        "volume": volume,
        "amount": amount,
        "change_percent": 0,
        "change_amount": 0,
        "pre_close": 0,
        "name": week_data[0].get("name", ""),
    }


def aggregate_monthly_kline(daily_data: List[Dict]) -> List[Dict]:
    """将日线数据聚合为月线"""
    if not daily_data:
        return []

    monthly_data = []
    current_month = None
    month_data = []

    for day in daily_data:
        date_str = day.get("date", "")
        try:
            # 提取年月 YYYYMM
            month_key = date_str[:6]
        except:
            continue

        # 如果是新的一月，保存上一月数据
        if month_key != current_month:
            if month_data:
                monthly_data.append(create_monthly_kline(month_data))
            current_month = month_key
            month_data = []

        month_data.append(day)

    # 处理最后一月
    if month_data:
        monthly_data.append(create_monthly_kline(month_data))

    return monthly_data


def create_monthly_kline(month_data: List[Dict]) -> Dict:
    """从一月的日线数据创建月 K 线"""
    if not month_data:
        return {}

    # 月开盘
    open_price = month_data[0].get("open_price", 0)
    # 月收盘
    close_price = month_data[-1].get("close_price", 0)
    # 月最高
    high_price = max(day.get("high_price", 0) for day in month_data)
    # 月最低
    low_price = min(day.get("low_price", 0) for day in month_data)
    # 月成交量
    volume = sum(day.get("volume", 0) for day in month_data)
    # 月成交额
    amount = sum(day.get("amount", 0) for day in month_data)
    # 月日期
    date = month_data[-1].get("date", "")

    return {
        "date": date,
        "code": month_data[0].get("code", ""),
        "open_price": open_price,
        "close_price": close_price,
        "high_price": high_price,
        "low_price": low_price,
        "volume": volume,
        "amount": amount,
        "change_percent": 0,
        "change_amount": 0,
        "pre_close": 0,
        "name": month_data[0].get("name", ""),
    }

    @staticmethod
    def get_stock_list() -> List[Dict]:
        """
        获取股票列表

        Returns:
            股票列表
        """
        try:
            db = get_db()
            col = db["co_stocks"]

            # 查询所有股票
            cursor = col.find({}, {"code": 1, "name": 1, "list_status": 1})

            result = []
            for doc in cursor:
                result.append(
                    {
                        "code": doc.get("code", ""),
                        "name": doc.get("name", ""),
                        "list_status": doc.get("list_status", "L"),
                    }
                )

            return result

        except Exception as e:
            print(f"Error fetching stock list: {e}")
            return []

    @staticmethod
    def get_latest_data(symbol: str) -> Optional[Dict]:
        """
        获取最新交易数据

        Args:
            symbol: 股票代码

        Returns:
            最新交易数据
        """
        try:
            db = get_db()
            col = db["stocks_table"]

            # 查询最新数据
            latest = col.find_one({"code": symbol}, sort=[("date", -1)])

            if not latest:
                return None

            return normalize_stock_data(latest)

        except Exception as e:
            print(f"Error fetching latest data for {symbol}: {e}")
            return None


# 测试代码
if __name__ == "__main__":
    print("测试 MongoDB 股票服务...")

    service = StockServiceMongoDB()

    # 测试获取股票信息
    print("\n1. 测试获取股票信息（000001）")
    info = service.get_stock_info("000001")
    print(f"   结果：{info}")

    # 测试获取 K 线数据
    print("\n2. 测试获取 K 线数据（000001，最近 10 条）")
    kline = service.get_kline_data("000001", limit=10)
    print(f"   结果：{len(kline)} 条数据")
    if kline:
        print(f"   第一条：{kline[0]}")

    # 测试获取股票列表
    print("\n3. 测试获取股票列表（前 5 只）")
    stocks = service.get_stock_list()
    print(f"   结果：{len(stocks)} 只股票")
    for stock in stocks[:5]:
        print(f"   - {stock['code']} {stock['name']}")

    # 测试获取最新数据
    print("\n4. 测试获取最新数据（000001）")
    latest = service.get_latest_data("000001")
    print(f"   结果：{latest}")

    print("\n✅ 测试完成！")


def calculate_magic_five_lines_signals(kline_data: List[Dict]) -> List[Dict]:
    """
    计算神奇五线信号

    Args:
        kline_data: K 线数据列表

    Returns:
        信号列表，每个信号包含 {date, type, price, ma_values}
    """
    try:
        # 转换为 DataFrame
        df = pd.DataFrame(kline_data)
        df = df.sort_values("date")

        # 初始化策略
        strategy = MagicFiveLinesStrategy()

        # 计算均线
        df = strategy.calculate_moving_averages(df)

        # 检测信号
        signals = []
        for idx, row in df.iterrows():
            # 检测多头排列
            if row.get("is_bullish_arrangement"):
                signals.append(
                    {
                        "date": row["date"],
                        "type": "bullish",
                        "price": float(row["close"]),
                        "ma_values": {
                            "ma5": float(row.get("ma5", 0)),
                            "ma10": float(row.get("ma10", 0)),
                            "ma20": float(row.get("ma20", 0)),
                            "ma30": float(row.get("ma30", 0)),
                            "ma60": float(row.get("ma60", 0)),
                        },
                    }
                )

            # 检测空头排列
            if row.get("is_bearish_arrangement"):
                signals.append(
                    {
                        "date": row["date"],
                        "type": "bearish",
                        "price": float(row["close"]),
                        "ma_values": {
                            "ma5": float(row.get("ma5", 0)),
                            "ma10": float(row.get("ma10", 0)),
                            "ma20": float(row.get("ma20", 0)),
                            "ma30": float(row.get("ma30", 0)),
                            "ma60": float(row.get("ma60", 0)),
                        },
                    }
                )

        return signals

    except Exception as e:
        print(f"计算神奇五线信号失败：{e}")
        return []


def calculate_td_sequential_signals(kline_data: List[Dict]) -> List[Dict]:
    """
    计算神奇九转信号

    Args:
        kline_data: K 线数据列表

    Returns:
        信号列表，每个信号包含 {date, type, count, price}
    """
    try:
        # 提取收盘价
        closes = [k["close_price"] for k in kline_data]
        dates = [k["date"] for k in kline_data]

        # 初始化策略
        strategy = TDSequentialStrategy()

        # 计算买入结构
        buy_setup = strategy.calculate_td_buy_setup(closes)

        # 计算卖出结构
        sell_setup = strategy.calculate_td_sell_setup(closes)

        # 生成信号
        signals = []
        for i in range(len(closes)):
            if buy_setup[i] >= 7:  # 7-9 转显示信号
                signals.append(
                    {
                        "date": dates[i],
                        "type": "buy",
                        "count": buy_setup[i],
                        "price": float(closes[i]),
                    }
                )

            if sell_setup[i] >= 7:  # 7-9 转显示信号
                signals.append(
                    {
                        "date": dates[i],
                        "type": "sell",
                        "count": sell_setup[i],
                        "price": float(closes[i]),
                    }
                )

        return signals

    except Exception as e:
        print(f"计算神奇九转信号失败：{e}")
        return []

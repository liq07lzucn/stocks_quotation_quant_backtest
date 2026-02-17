"""
股票数据服务层
支持 AkShare 数据获取 + 内存缓存（1分钟）
"""
import datetime
import os
import sys
import time
from functools import wraps
from typing import Any
from typing import Dict
from typing import List
from typing import Optional

import akshare as ak

# 缓存存储
_cache = {}
_cache_time = {}
CACHE_DURATION = 60  # 缓存60秒（1分钟）


def get_cache(key: str) -> Optional[Any]:
    """获取缓存数据"""
    if key in _cache and key in _cache_time:
        if time.time() - _cache_time[key] < CACHE_DURATION:
            return _cache[key]
        else:
            # 过期清理
            del _cache[key]
            del _cache_time[key]
    return None


def set_cache(key: str, value: Any):
    """设置缓存数据"""
    _cache[key] = value
    _cache_time[key] = time.time()


def clear_cache():
    """清理所有缓存"""
    _cache.clear()
    _cache_time.clear()


def get_cache_info() -> Dict:
    """获取缓存信息"""
    now = time.time()
    valid_keys = [k for k, t in _cache_time.items() if now - t < CACHE_DURATION]
    expired_keys = [k for k, t in _cache_time.items() if now - t >= CACHE_DURATION]

    return {
        "total_keys": len(_cache),
        "valid_keys": len(valid_keys),
        "expired_keys": len(expired_keys),
        "cache_duration": CACHE_DURATION,
    }


class StockDataService:
    """股票数据服务类"""

    @staticmethod
    def get_stock_info(symbol: str) -> Optional[Dict]:
        """
        获取股票基本信息

        Args:
            symbol: 股票代码，如 "000001"

        Returns:
            股票信息字典
        """
        cache_key = f"stock_info:{symbol}"
        cached = get_cache(cache_key)
        if cached:
            return cached

        try:
            # 获取实时行情数据
            df = ak.stock_zh_a_spot_em()
            stock_row = df[df["代码"] == symbol]

            if stock_row.empty:
                return None

            row = stock_row.iloc[0]

            # 根据代码前缀判断交易所
            if symbol.startswith("6"):
                code_location = "sh"
            else:
                code_location = "sz"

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

            set_cache(cache_key, info)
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
    ) -> List[Dict]:
        """
        获取 K 线数据

        Args:
            symbol: 股票代码
            period: 周期 (daily/weekly/monthly)
            start_date: 开始日期 YYYYMMDD
            end_date: 结束日期 YYYYMMDD
            adjust: 复权类型 (qfq=前复权, hfq=后复权, 空字符串=不复权)

        Returns:
            K线数据列表
        """
        cache_key = f"kline:{symbol}:{period}:{start_date}:{end_date}:{adjust}"
        cached = get_cache(cache_key)
        if cached:
            return cached

        try:
            # 默认获取最近一年数据
            if end_date is None:
                end_date = datetime.date.today().strftime("%Y%m%d")
            if start_date is None:
                start = datetime.datetime.strptime(
                    end_date, "%Y%m%d"
                ).date() - datetime.timedelta(days=365)
                start_date = start.strftime("%Y%m%d")

            # 转换周期参数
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

            # 转换为标准格式
            klines = []
            for _, row in df.iterrows():
                date_value = row.get("日期", "")
                if hasattr(date_value, "strftime"):
                    date_str = date_value.strftime("%Y-%m-%d")
                else:
                    date_str = str(date_value)

                klines.append(
                    {
                        "date": date_str,
                        "open": float(row.get("开盘", 0)),
                        "close": float(row.get("收盘", 0)),
                        "high": float(row.get("最高", 0)),
                        "low": float(row.get("最低", 0)),
                        "volume": float(row.get("成交量", 0)),
                        "amount": float(row.get("成交额", 0)),
                        "amplitude": float(row.get("振幅", 0)),
                        "pct_change": float(row.get("涨跌幅", 0)),
                        "change": float(row.get("涨跌额", 0)),
                        "turnover": float(row.get("换手率", 0)),
                    }
                )

            set_cache(cache_key, klines)
            return klines

        except Exception as e:
            print(f"Error fetching kline data for {symbol}: {e}")
            return []

    @staticmethod
    def get_realtime_quote(symbol: str) -> Optional[Dict]:
        """
        获取实时行情（单个股票）

        Args:
            symbol: 股票代码

        Returns:
            实时行情数据
        """
        cache_key = f"realtime:{symbol}"
        cached = get_cache(cache_key)
        if cached:
            return cached

        try:
            # 获取实时行情
            df = ak.stock_zh_a_spot_em()
            stock_row = df[df["代码"] == symbol]

            if stock_row.empty:
                return None

            row = stock_row.iloc[0]

            if symbol.startswith("6"):
                code_location = "sh"
            else:
                code_location = "sz"

            quote = {
                "code": symbol,
                "code_location": code_location,
                "name": row.get("名称", ""),
                "price": float(row.get("最新价", 0)),
                "open": float(row.get("今开", 0)),
                "high": float(row.get("最高", 0)),
                "low": float(row.get("最低", 0)),
                "pre_close": float(row.get("昨收", 0)),
                "change": float(row.get("涨跌额", 0)),
                "pct_change": float(row.get("涨跌幅", 0)),
                "volume": float(row.get("成交量", 0)),
                "amount": float(row.get("成交额", 0)),
                "bid1": float(row.get("买一", 0)),
                "ask1": float(row.get("卖一", 0)),
                "update_time": datetime.datetime.now().isoformat(),
            }

            set_cache(cache_key, quote)
            return quote

        except Exception as e:
            print(f"Error fetching realtime quote for {symbol}: {e}")
            return None

    @staticmethod
    def search_stocks(keyword: str) -> List[Dict]:
        """
        搜索股票

        Args:
            keyword: 搜索关键词（代码或名称）

        Returns:
            匹配的股票列表
        """
        cache_key = f"search:{keyword}"
        cached = get_cache(cache_key)
        if cached:
            return cached

        try:
            df = ak.stock_zh_a_spot_em()

            # 按代码或名称搜索
            matches = df[
                df["代码"].str.contains(keyword, case=False, na=False)
                | df["名称"].str.contains(keyword, case=False, na=False)
            ]

            results = []
            for _, row in matches.head(20).iterrows():  # 最多返回20条
                code = row.get("代码", "")
                if code.startswith("6"):
                    code_location = "sh"
                else:
                    code_location = "sz"

                results.append(
                    {
                        "code": code,
                        "code_location": code_location,
                        "name": row.get("名称", ""),
                        "price": float(row.get("最新价", 0)),
                        "change": float(row.get("涨跌幅", 0)),
                    }
                )

            set_cache(cache_key, results)
            return results

        except Exception as e:
            print(f"Error searching stocks: {e}")
            return []

    @staticmethod
    def get_all_stocks() -> List[Dict]:
        """
        获取所有 A 股列表

        Returns:
            所有股票列表
        """
        cache_key = "all_stocks"
        cached = get_cache(cache_key)
        if cached:
            return cached

        try:
            df = ak.stock_zh_a_spot_em()

            stocks = []
            for _, row in df.iterrows():
                code = row.get("代码", "")
                if code.startswith("6"):
                    code_location = "sh"
                else:
                    code_location = "sz"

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

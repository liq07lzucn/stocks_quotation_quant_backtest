#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
股票数据免费 API 封装
===================
作者：龙虾 41 号
日期：2026-03-13

支持的免费 API:
- 新浪财经 (Sina Finance)
- 东方财富 (East Money)

功能:
- 实时行情
- 日线数据
- 60 分钟 K 线
- MongoDB 入库
"""
import json
import logging
import time
from datetime import datetime
from datetime import timedelta
from typing import Dict
from typing import List
from typing import Optional
from typing import Union

import requests
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError

# 配置日志
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)


class StockAPI:
    """股票数据 API 封装类"""

    # API 基础 URL
    SINA_KLINE_URL = "http://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData"
    SINA_REALTIME_URL = "http://hq.sinajs.cn/list="
    EASTMONEY_KLINE_URL = "http://push2his.eastmoney.com/api/qt/stock/kline/get"

    def __init__(self, mongo_config: Optional[Dict] = None, auto_watch: bool = True):
        """
        初始化

        Args:
            mongo_config: MongoDB 配置字典，包含 host, port, username, password, database
            auto_watch: 是否自动记录查询过的股票到 watchlist
        """
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
        )
        self.auto_watch = auto_watch
        self.watchlist = None

        # MongoDB 连接
        if mongo_config:
            self.mongo_client = self._connect_mongo(mongo_config)
            self.db = self.mongo_client[mongo_config.get("database", "db_stocks")]
            # 懒加载 watchlist
            if auto_watch:
                try:
                    from .stock_watchlist import StockWatchlist

                    self.watchlist = StockWatchlist(mongo_config)
                except Exception as e:
                    logger.warning(f"无法初始化 watchlist: {e}")
        else:
            self.mongo_client = None
            self.db = None

    def _connect_mongo(self, config: Dict) -> MongoClient:
        """连接 MongoDB"""
        uri = f"mongodb://{config.get('username', '')}:{config.get('password', '')}@{config.get('host', 'localhost')}:{config.get('port', 27017)}/"
        try:
            client = MongoClient(uri, serverSelectionTimeoutMS=5000)
            client.server_info()
            logger.info(f"MongoDB 连接成功：{config.get('host')}:{config.get('port')}")
            return client
        except Exception as e:
            logger.error(f"MongoDB 连接失败：{e}")
            raise

    # ========== 股票代码转换 ==========

    @staticmethod
    def format_stock_code(code: str, market: str = "auto") -> str:
        """
        格式化股票代码为 API 需要的格式

        Args:
            code: 6 位股票代码
            market: 市场 ('sh', 'sz', 'auto')

        Returns:
            格式化后的代码 (如 sz002813)
        """
        if market == "auto":
            # 自动判断市场
            if code.startswith(("6", "9")):
                market = "sh"
            else:
                market = "sz"

        return f"{market}{code}"

    # ========== 新浪财经 API ==========

    def get_sina_kline(
        self,
        code: str,
        scale: int = 60,
        ma: str = "no",
        datalen: int = 50,
        retry: int = 2,
    ) -> List[Dict]:
        """
        获取新浪 K 线数据

        Args:
            code: 股票代码 (如 '002813')
            scale: K 线类型 (5, 15, 30, 60=小时线，101=日线)
            ma: 是否包含均线 ('no', 'all')
            datalen: 返回数据条数
            retry: 重试次数

        Returns:
            K 线数据列表
        """
        symbol = self.format_stock_code(code)
        params = {"symbol": symbol, "scale": scale, "ma": ma, "datalen": datalen}

        for attempt in range(retry + 1):
            try:
                # 更新 headers 避免被限制
                self.session.headers.update(
                    {
                        "Referer": "http://vip.stock.finance.sina.com.cn/",
                        "Host": "money.finance.sina.com.cn",
                    }
                )

                response = self.session.get(
                    self.SINA_KLINE_URL, params=params, timeout=10
                )

                # 检查是否被限制
                if response.status_code == 403:
                    logger.warning(f"新浪 API 返回 403 (可能被限流): {code}")
                    if attempt < retry:
                        time.sleep(2**attempt)  # 指数退避
                        continue
                    return []

                response.raise_for_status()
                data = response.json()

                if data is None or data == "null":
                    logger.warning(f"新浪 API 返回空数据：{code}")
                    return []

                # 解析数据
                klines = []
                for item in data:
                    kline = {
                        "datetime": item.get("day"),
                        "open": float(item.get("open", 0)),
                        "high": float(item.get("high", 0)),
                        "low": float(item.get("low", 0)),
                        "close": float(item.get("close", 0)),
                        "volume": int(item.get("volume", 0)),
                    }
                    klines.append(kline)

                logger.info(f"新浪 API 获取成功：{code}, {len(klines)}条")
                return klines

            except Exception as e:
                logger.error(
                    f"新浪 API 请求失败 (尝试 {attempt+1}/{retry+1}): {code}, {e}"
                )
                if attempt < retry:
                    time.sleep(2**attempt)
                else:
                    return []

        return []

    def get_sina_daily(self, code: str, count: int = 100) -> List[Dict]:
        """
        获取新浪日线数据

        Args:
            code: 股票代码
            count: 返回天数

        Returns:
            日线数据列表
        """
        return self.get_sina_kline(code, scale=101, datalen=count)

    def get_sina_realtime(self, codes: Union[str, List[str]]) -> Dict:
        """
        获取新浪实时行情

        Args:
            codes: 股票代码 (单个或列表)

        Returns:
            实时行情字典
        """
        if isinstance(codes, str):
            codes = [codes]

        symbols = [self.format_stock_code(code) for code in codes]
        symbol_str = ",".join(symbols)

        try:
            response = self.session.get(
                f"{self.SINA_REALTIME_URL}{symbol_str}", timeout=5
            )
            response.encoding = "gbk"
            lines = response.text.strip().split("\n")

            results = {}
            for line in lines:
                if "=" in line:
                    parts = line.split("=")
                    symbol = parts[0].split("_")[1]
                    values = parts[1].strip('"').split(",")

                    if len(values) >= 32:
                        results[symbol] = {
                            "name": values[0],
                            "open": float(values[1]) if values[1] else 0,
                            "high": float(values[2]) if values[2] else 0,
                            "low": float(values[3]) if values[3] else 0,
                            "close": float(values[4]) if values[4] else 0,
                            "volume": int(values[8]) if values[8] else 0,
                            "amount": float(values[9]) if values[9] else 0,
                            "bid": float(values[11]) if values[11] else 0,
                            "ask": float(values[13]) if values[13] else 0,
                            "timestamp": datetime.now(),
                        }

            return results

        except Exception as e:
            logger.error(f"新浪实时行情请求失败：{e}")
            return {}

    # ========== 东方财富 API ==========

    def get_eastmoney_kline(
        self,
        code: str,
        klt: int = 101,
        fqt: int = 0,
        beg: str = None,
        end: str = None,
        retry: int = 2,
    ) -> List[Dict]:
        """
        获取东方财富 K 线数据

        Args:
            code: 股票代码
            klt: K 线类型 (1=1 分钟，5=5 分钟，60=小时线，101=日线)
            fqt: 复权类型 (0=不复权，1=前复权，2=后复权)
            beg: 开始日期 (YYYYMMDD)
            end: 结束日期 (YYYYMMDD)
            retry: 重试次数

        Returns:
            K 线数据列表
        """
        secid = self.format_stock_code(code)

        # 默认日期范围（最近 1 年）
        if not end:
            end = datetime.now().strftime("%Y%m%d")
        if not beg:
            beg = (datetime.now() - timedelta(days=365)).strftime("%Y%m%d")

        params = {"secid": secid, "klt": klt, "fqt": fqt, "beg": beg, "end": end}

        for attempt in range(retry + 1):
            try:
                response = self.session.get(
                    self.EASTMONEY_KLINE_URL, params=params, timeout=10
                )
                response.raise_for_status()
                data = response.json()

                rc = data.get("rc", -1)

                # rc=0 表示成功
                if rc != 0:
                    logger.warning(f"东方财富 API 返回错误码 {rc}: {code}")
                    if attempt < retry:
                        time.sleep(1)
                        continue
                    return []

                kdata = data.get("data")
                if not kdata:
                    logger.warning(f"东方财富 API 返回空数据：{code}")
                    return []

                klines = []
                for item in kdata.get("klines", []):
                    # 解析格式："2026-03-12,26.98,27.58,26.81,26.86,350000,1234567.89"
                    parts = item.split(",")
                    if len(parts) >= 7:
                        kline = {
                            "datetime": parts[0],
                            "open": float(parts[1]),
                            "close": float(parts[2]),
                            "high": float(parts[3]),
                            "low": float(parts[4]),
                            "volume": int(float(parts[5])),
                            "amount": float(parts[6]),
                        }
                        klines.append(kline)

                logger.info(f"东方财富 API 获取成功：{code}, {len(klines)}条")
                return klines

            except Exception as e:
                logger.error(
                    f"东方财富 API 请求失败 (尝试 {attempt+1}/{retry+1}): {code}, {e}"
                )
                if attempt < retry:
                    time.sleep(2**attempt)
                else:
                    return []

        return []

    def get_eastmoney_daily(
        self, code: str, beg: str = None, end: str = None
    ) -> List[Dict]:
        """获取东方财富日线数据"""
        return self.get_eastmoney_kline(code, klt=101, beg=beg, end=end)

    # ========== MongoDB 入库 ==========

    def save_to_mongo(
        self,
        code: str,
        klines: List[Dict],
        collection: str = "stocks_table",
        source: str = "sina",
    ) -> int:
        """
        保存 K 线数据到 MongoDB

        Args:
            code: 股票代码
            klines: K 线数据列表
            collection: 集合名称
            source: 数据来源 ('sina', 'eastmoney')

        Returns:
            成功插入的条数
        """
        if not self.db:
            logger.error("MongoDB 未连接")
            return 0

        inserted = 0
        col = self.db[collection]

        for kline in klines:
            try:
                # 解析日期
                dt_str = kline.get("datetime", "")
                if " " in dt_str:
                    date_str = dt_str.split(" ")[0]
                else:
                    date_str = dt_str

                # 转换为 YYYYMMDD 格式
                if "-" in date_str:
                    date_code = date_str.replace("-", "")
                else:
                    date_code = date_str

                # 构建文档
                doc = {
                    "code": code,
                    "date": date_code,
                    "datetime": kline.get("datetime"),
                    "open": kline.get("open"),
                    "close": kline.get("close"),
                    "high": kline.get("high"),
                    "low": kline.get("low"),
                    "vol": kline.get("volume"),
                    "amount": kline.get("amount", 0),
                    "source": source,
                    "_created_at": datetime.now(),
                }

                # 使用 code+date 作为唯一键
                filter_doc = {"code": code, "date": date_code}

                # 更新或插入
                col.update_one(filter_doc, {"$set": doc}, upsert=True)
                inserted += 1

            except DuplicateKeyError:
                pass  # 已存在，跳过
            except Exception as e:
                logger.error(f"插入失败：{code} {kline}, {e}")

        logger.info(f"MongoDB 保存完成：{code}, 插入 {inserted}/{len(klines)} 条")
        return inserted

    def fetch_and_save(
        self,
        code: str,
        api: str = "sina",
        collection: str = "stocks_table",
        name: str = None,
        auto_record: bool = True,
    ) -> int:
        """
        获取并保存日线数据

        Args:
            code: 股票代码
            api: API 来源 ('sina', 'eastmoney')
            collection: 集合名称
            name: 股票名称 (用于 watchlist)
            auto_record: 是否自动记录到 watchlist

        Returns:
            成功插入的条数
        """
        if api == "sina":
            klines = self.get_sina_daily(code)
        elif api == "eastmoney":
            klines = self.get_eastmoney_daily(code)
        else:
            logger.error(f"不支持的 API: {api}")
            return 0

        # 自动记录到 watchlist
        if auto_record and self.watchlist and klines:
            try:
                # 从 K 线数据中提取最新价格
                latest = klines[0] if klines else {}
                self.watchlist.add_stock(
                    code=code,
                    name=name or "",
                    meta={
                        "latest_close": latest.get("close"),
                        "latest_date": latest.get("datetime"),
                        "source": api,
                    },
                )
                logger.info(f"已记录到 watchlist: {code}")
            except Exception as e:
                logger.warning(f"记录 watchlist 失败：{e}")

        if klines:
            return self.save_to_mongo(code, klines, collection, source=api)
        return 0

    def fetch_stocks_batch(
        self,
        codes: List[str],
        api: str = "sina",
        collection: str = "stocks_table",
        delay: float = 0.1,
    ) -> Dict:
        """
        批量获取并保存多只股票数据

        Args:
            codes: 股票代码列表
            api: API 来源
            collection: 集合名称
            delay: 请求间隔（秒）

        Returns:
            统计信息
        """
        stats = {"total": len(codes), "success": 0, "failed": 0, "inserted": 0}

        for i, code in enumerate(codes):
            try:
                inserted = self.fetch_and_save(code, api, collection)
                if inserted > 0:
                    stats["success"] += 1
                    stats["inserted"] += inserted
                else:
                    stats["failed"] += 1

                # 避免请求过快
                if i < len(codes) - 1:
                    time.sleep(delay)

            except Exception as e:
                logger.error(f"处理失败：{code}, {e}")
                stats["failed"] += 1

        logger.info(f"批量处理完成：{stats}")
        return stats

    def close(self):
        """关闭连接"""
        if self.mongo_client:
            self.mongo_client.close()


# ========== 便捷函数 ==========


def get_mongo_config_from_env(env_file: str = None) -> Dict:
    """从.env 文件读取 MongoDB 配置"""
    import os
    from dotenv import load_dotenv

    if env_file and os.path.exists(env_file):
        load_dotenv(env_file)

    return {
        "host": os.getenv("MONGO_HOST", "localhost"),
        "port": int(os.getenv("MONGO_PORT", 27017)),
        "username": os.getenv("MONGO_USERNAME", ""),
        "password": os.getenv("MONGO_PASSWORD", ""),
        "database": os.getenv("MONGO_DATABASE", "db_stocks"),
    }


# ========== 命令行工具 ==========

if __name__ == "__main__":
    import sys

    # 读取配置
    env_file = "/data/projects/work/50-stock_quant/stocks_quotation_quant_backtest/.env"
    config = get_mongo_config_from_env(env_file)

    # 初始化 API
    api = StockAPI(config)

    # 测试
    if len(sys.argv) > 1:
        code = sys.argv[1]
        print(f"\n获取 {code} 日线数据...")
        klines = api.get_sina_daily(code)
        print(f"获取 {len(klines)} 条数据")

        if klines:
            print("\n最近 5 条:")
            for k in klines[:5]:
                print(f"  {k['datetime']}: {k['open']:.2f} -> {k['close']:.2f}")

        # 保存到 MongoDB
        print(f"\n保存到 MongoDB...")
        inserted = api.fetch_and_save(code)
        print(f"插入 {inserted} 条记录")
    else:
        print("用法：python stock_api_free.py <股票代码>")
        print("示例：python stock_api_free.py 002813")

    api.close()

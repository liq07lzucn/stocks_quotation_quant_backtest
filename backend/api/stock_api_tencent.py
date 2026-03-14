#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
腾讯财经 API 封装
================
作者：龙虾 41 号
日期：2026-03-13

腾讯财经 API 特点:
- 实时行情数据 (秒级)
- 支持多只股票批量查询
- 无需 API Key
- 数据稳定可靠

API 文档参考:
- 实时行情：http://qt.gtimg.cn/q=<市场代码>
- 分钟 K 线：http://data.gtimg.cn/flashdata/hushen/minute/<市场代码>.js
- 日 K 线：需要解析返回数据
"""

import re
import json
import time
import logging
from datetime import datetime
from typing import List, Dict, Optional, Union
from pymongo import MongoClient

logger = logging.getLogger(__name__)


class TencentStockAPI:
    """腾讯财经 API 封装类"""
    
    # API 基础 URL
    REALTIME_URL = "http://qt.gtimg.cn/q="
    REALTIME_MULTI_URL = "http://qt.gtimg.cn/q="  # 支持多个代码逗号分隔
    
    def __init__(self, mongo_config: Optional[Dict] = None, auto_watch: bool = True):
        """
        初始化
        
        Args:
            mongo_config: MongoDB 配置
            auto_watch: 是否自动记录到 watchlist
        """
        import requests
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'http://quote.eastmoney.com/'
        })
        
        self.auto_watch = auto_watch
        self.watchlist = None
        
        # MongoDB 连接
        if mongo_config:
            self.mongo_client = self._connect_mongo(mongo_config)
            self.db = self.mongo_client[mongo_config.get('database', 'db_stocks')]
            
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
            logger.info(f"MongoDB 连接成功")
            return client
        except Exception as e:
            logger.error(f"MongoDB 连接失败：{e}")
            raise
    
    @staticmethod
    def format_stock_code(code: str) -> str:
        """
        格式化股票代码
        
        Args:
            code: 6 位股票代码
        
        Returns:
            格式化代码 (如 sz002813)
        """
        if code.startswith(('6', '9')):
            return f"sh{code}"
        else:
            return f"sz{code}"
    
    def get_realtime(self, codes: Union[str, List[str]]) -> Dict[str, Dict]:
        """
        获取实时行情数据
        
        Args:
            codes: 股票代码 (单个或列表)
        
        Returns:
            行情数据字典 {代码：{行情数据}}
        
        数据字段说明:
        v_sz002813="51~路畅科技~002813~26.34~26.38~26.38~11391~..."
        字段索引:
        0: 未知
        1: 股票名称
        2: 股票代码
        3: 当前价
        4: 收盘价 (昨收)
        5: 开盘价
        6: 成交量 (手)
        7: 外盘 (主动买入)
        8: 内盘 (主动卖出)
        9-18: 买一至买五、卖一至卖五
        19: 时间戳
        20: 涨跌额
        21: 涨跌幅%
        22: 最高价
        23: 最低价
        ...
        """
        if isinstance(codes, str):
            codes = [codes]
        
        symbols = [self.format_stock_code(code) for code in codes]
        symbol_str = ','.join(symbols)
        
        try:
            url = f"{self.REALTIME_URL}{symbol_str}"
            response = self.session.get(url, timeout=10)
            response.encoding = 'gbk'
            
            lines = response.text.strip().split('\n')
            results = {}
            
            for line in lines:
                if line.startswith('v_') and '=' in line:
                    data = self._parse_tencent_quote(line)
                    if data:
                        code = data['code']
                        results[code] = data
            
            logger.info(f"腾讯实时行情获取成功：{len(results)}只股票")
            return results
            
        except Exception as e:
            logger.error(f"腾讯实时行情请求失败：{e}")
            return {}
    
    def _parse_tencent_quote(self, line: str) -> Optional[Dict]:
        """
        解析腾讯行情数据
        
        Args:
            line: 原始数据行 v_sz002813="..."
        
        Returns:
            解析后的字典
        """
        try:
            # 提取股票代码
            match = re.match(r'v_(sh|sz)(\d+)="([^"]+)"', line)
            if not match:
                return None
            
            market = match.group(1)
            code = match.group(2)
            data_str = match.group(3)
            
            # 分割字段
            fields = data_str.split('~')
            
            if len(fields) < 30:
                return None
            
            # 解析字段 (根据实际输出调整索引)
            quote = {
                'code': code,
                'market': market,
                'name': fields[1] if len(fields) > 1 else '',
                'current': float(fields[3]) if fields[3] else 0,
                'close': float(fields[4]) if fields[4] else 0,  # 昨收
                'open': float(fields[5]) if fields[5] else 0,
                'volume': int(float(fields[6])) if fields[6] else 0,  # 手
                'outer': int(float(fields[7])) if fields[7] else 0,  # 外盘
                'inner': int(float(fields[8])) if fields[8] else 0,  # 内盘
                
                # 买盘 (卖五到卖一，买一到买五)
                'bid5': float(fields[9]) if fields[9] else 0,
                'bid5_vol': int(float(fields[10])) if fields[10] else 0,
                'bid4': float(fields[11]) if fields[11] else 0,
                'bid4_vol': int(float(fields[12])) if fields[12] else 0,
                'bid3': float(fields[13]) if fields[13] else 0,
                'bid3_vol': int(float(fields[14])) if fields[14] else 0,
                'bid2': float(fields[15]) if fields[15] else 0,
                'bid2_vol': int(float(fields[16])) if fields[16] else 0,
                'bid1': float(fields[17]) if fields[17] else 0,
                'bid1_vol': int(float(fields[18])) if fields[18] else 0,
                
                # 卖盘
                'ask1': float(fields[19]) if fields[19] else 0,
                'ask1_vol': int(float(fields[20])) if fields[20] else 0,
                'ask2': float(fields[21]) if fields[21] else 0,
                'ask2_vol': int(float(fields[22])) if fields[22] else 0,
                'ask3': float(fields[23]) if fields[23] else 0,
                'ask3_vol': int(float(fields[24])) if fields[24] else 0,
                'ask4': float(fields[25]) if fields[25] else 0,
                'ask4_vol': int(float(fields[26])) if fields[26] else 0,
                'ask5': float(fields[27]) if fields[27] else 0,
                'ask5_vol': int(float(fields[28])) if fields[28] else 0,
                
                # 时间戳 (字段 30)
                'timestamp': fields[30] if len(fields) > 30 else '',
                
                # 涨跌 (字段 31=涨跌额，32=涨跌幅%)
                'change': float(fields[31]) if len(fields) > 31 and fields[31] else 0,
                'change_pct': float(fields[32]) if len(fields) > 32 and fields[32] else 0,
                
                # 高低 (字段 33, 34)
                'high': float(fields[33]) if len(fields) > 33 and fields[33] else 0,
                'low': float(fields[34]) if len(fields) > 34 and fields[34] else 0,
                
                # 成交额 (字段 35，格式：价格/量/金额)
                'amount': 0,
                'turnover': 0,
            }
            
            # 解析成交额字段 (格式：26.34/11391/30116787)
            if len(fields) > 35 and fields[35] and '/' in fields[35]:
                amount_parts = fields[35].split('/')
                if len(amount_parts) >= 3:
                    try:
                        quote['amount'] = float(amount_parts[2])  # 成交额 (元)
                        quote['turnover'] = float(amount_parts[2]) / 100000000  # 成交额 (亿元)
                    except Exception as e:
                        logger.debug(f"解析成交额失败：{fields[35]}")
            
            quote['update_time'] = datetime.now()
            
            # 计算换手率等
            if quote['close'] > 0:
                quote['avg_price'] = quote['amount'] / (quote['volume'] * 100) if quote['volume'] > 0 else 0
            
            return quote
            
        except Exception as e:
            logger.error(f"解析腾讯行情失败：{e}")
            return None
    
    def get_realtime_batch(self, codes: List[str], chunk_size: int = 50) -> Dict[str, Dict]:
        """
        批量获取实时行情 (支持大量股票)
        
        Args:
            codes: 股票代码列表
            chunk_size: 每批数量 (建议 50-60)
        
        Returns:
            行情数据字典
        """
        all_results = {}
        
        for i in range(0, len(codes), chunk_size):
            chunk = codes[i:i + chunk_size]
            logger.info(f"获取批次 {i//chunk_size + 1}: {len(chunk)}只股票")
            
            results = self.get_realtime(chunk)
            all_results.update(results)
            
            # 避免请求过快
            if i + chunk_size < len(codes):
                time.sleep(0.1)
        
        return all_results
    
    def save_realtime_to_mongo(self, code: str, quote: Dict, 
                                collection: str = 'realtime_quotes') -> bool:
        """
        保存实时行情到 MongoDB
        
        Args:
            code: 股票代码
            quote: 行情数据
            collection: 集合名称
        
        Returns:
            是否成功
        """
        if not self.db:
            logger.error("MongoDB 未连接")
            return False
        
        try:
            doc = {
                'code': code,
                'name': quote.get('name'),
                'current': quote.get('current'),
                'open': quote.get('open'),
                'high': quote.get('high'),
                'low': quote.get('low'),
                'close': quote.get('close'),
                'change': quote.get('change'),
                'change_pct': quote.get('change_pct'),
                'volume': quote.get('volume'),
                'amount': quote.get('amount'),
                'bid1': quote.get('bid1'),
                'ask1': quote.get('ask1'),
                'timestamp': quote.get('timestamp'),
                'update_time': datetime.now()
            }
            
            # 插入当前时间片的数据 (每分钟一条)
            now = datetime.now()
            minute_key = now.strftime('%Y%m%d%H%M')
            
            self.db[collection].update_one(
                {'code': code, 'minute': minute_key},
                {'$set': doc},
                upsert=True
            )
            
            logger.info(f"保存实时行情：{code} @ {doc['current']}")
            return True
            
        except Exception as e:
            logger.error(f"保存实时行情失败：{e}")
            return False
    
    def fetch_and_watch(self, codes: Union[str, List[str]]) -> Dict[str, Dict]:
        """
        获取实时行情并自动记录到 watchlist
        
        Args:
            codes: 股票代码
        
        Returns:
            行情数据
        """
        if isinstance(codes, str):
            codes = [codes]
        
        # 获取行情
        quotes = self.get_realtime(codes)
        
        # 记录到 watchlist
        if self.watchlist:
            for code, quote in quotes.items():
                try:
                    self.watchlist.add_stock(
                        code=code,
                        name=quote.get('name', ''),
                        meta={
                            'latest_price': quote.get('current'),
                            'change_pct': quote.get('change_pct'),
                            'volume': quote.get('volume'),
                            'source': 'tencent',
                            'update_time': datetime.now().isoformat()
                        }
                    )
                except Exception as e:
                    logger.warning(f"记录 watchlist 失败 {code}: {e}")
        
        return quotes
    
    def close(self):
        """关闭连接"""
        if self.mongo_client:
            self.mongo_client.close()
        if self.watchlist:
            self.watchlist.close()


# ========== 便捷函数 ==========

def get_mongo_config_from_env(env_file: str = None) -> Dict:
    """从.env 文件读取 MongoDB 配置"""
    import os
    from dotenv import load_dotenv
    
    if env_file and os.path.exists(env_file):
        load_dotenv(env_file)
    
    return {
        'host': os.getenv('MONGO_HOST', 'localhost'),
        'port': int(os.getenv('MONGO_PORT', 27017)),
        'username': os.getenv('MONGO_USERNAME', ''),
        'password': os.getenv('MONGO_PASSWORD', ''),
        'database': os.getenv('MONGO_DATABASE', 'db_stocks')
    }


# ========== 命令行工具 ==========

if __name__ == '__main__':
    import sys
    
    env_file = '/data/projects/work/50-stock_quant/stocks_quotation_quant_backtest/.env'
    config = get_mongo_config_from_env(env_file)
    
    api = TencentStockAPI(config)
    
    if len(sys.argv) > 1:
        codes = sys.argv[1:]
        
        print(f"获取 {len(codes)} 只股票的实时行情...\n")
        
        quotes = api.fetch_and_watch(codes)
        
        for code, quote in quotes.items():
            print(f"{code} - {quote['name']}")
            print(f"  当前价：{quote['current']:.2f}")
            print(f"  涨跌：{quote['change']:+.2f} ({quote['change_pct']:+.2f}%)")
            print(f"  成交：{quote['volume']/10000:.1f}万手 / {quote['amount']/10000:.1f}万元")
            print(f"  买卖：{quote['bid1']:.2f} x {quote['bid1_vol']} | {quote['ask1']:.2f} x {quote['ask1_vol']}")
            print()
    else:
        print("用法：python stock_api_tencent.py <代码 1> [代码 2] ...")
        print("示例：python stock_api_tencent.py 002813 600519 000001")
    
    api.close()

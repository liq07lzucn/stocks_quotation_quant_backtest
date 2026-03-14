"""
股票相关 Pydantic 模型
"""
from typing import List
from typing import Optional

from pydantic import BaseModel
from pydantic import Field


class StockInfo(BaseModel):
    """股票基本信息"""

    code: str = Field(..., description="股票代码")
    name: str = Field(..., description="股票名称")
    code_location: str = Field(..., description="市场位置 (sh/sz)")


class StockSearchResponse(BaseModel):
    """股票搜索响应"""

    count: int = Field(..., description="结果数量")
    keyword: str = Field(..., description="搜索关键词")
    results: List[StockInfo] = Field(..., description="搜索结果列表")


class KlineData(BaseModel):
    """K 线数据"""

    date: str = Field(..., description="日期")
    code: str = Field(..., description="股票代码")
    open_price: float = Field(..., description="开盘价")
    close_price: float = Field(..., description="收盘价")
    high_price: float = Field(..., description="最高价")
    low_price: float = Field(..., description="最低价")
    volume: float = Field(..., description="成交量")
    amount: float = Field(..., description="成交额")


class KlineResponse(BaseModel):
    """K 线数据响应"""

    symbol: str = Field(..., description="股票代码")
    period: str = Field(..., description="周期 (daily/weekly/monthly)")
    adjust: str = Field(..., description="复权类型")
    count: int = Field(..., description="数据条数")
    data: List[KlineData] = Field(..., description="K 线数据列表")


class StockQuote(BaseModel):
    """股票实时行情"""

    code: str = Field(..., description="股票代码")
    name: str = Field(..., description="股票名称")
    open_price: float = Field(..., description="开盘价")
    close_price: float = Field(..., description="收盘价")
    high_price: float = Field(..., description="最高价")
    low_price: float = Field(..., description="最低价")
    volume: float = Field(..., description="成交量")
    amount: float = Field(..., description="成交额")


class AllStocksResponse(BaseModel):
    """所有股票列表响应"""

    count: int = Field(..., description="股票数量")
    stocks: List[StockInfo] = Field(..., description="股票列表")

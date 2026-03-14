"""
Dashboard 相关 Pydantic 模型
"""
from typing import List
from typing import Optional

from pydantic import BaseModel
from pydantic import Field


class DashboardStats(BaseModel):
    """看板统计数据"""

    marketIndex: float = Field(..., description="大盘指数")
    indexChange: float = Field(..., description="指数涨跌幅")
    signalCount: int = Field(..., description="策略信号数量")
    signalChange: int = Field(..., description="信号变化")
    stockCount: int = Field(..., description="监控股票数量")
    tradeCount: int = Field(..., description="交易次数")
    lastUpdate: str = Field(..., description="最后更新时间")


class MarketData(BaseModel):
    """大盘数据"""

    index: float = Field(..., description="大盘指数")
    change: float = Field(..., description="涨跌幅")
    time: str = Field(..., description="时间")
    chartData: List[dict] = Field(..., description="图表数据")


class Signal(BaseModel):
    """策略信号"""

    time: str = Field(..., description="信号时间")
    code: str = Field(..., description="股票代码")
    name: str = Field(..., description="股票名称")
    type: str = Field(..., description="信号类型 (buy/sell)")
    strategy: str = Field(..., description="策略名称")
    price: float = Field(..., description="价格")


class Stock(BaseModel):
    """股票信息"""

    code: str = Field(..., description="股票代码")
    name: str = Field(..., description="股票名称")
    price: float = Field(..., description="价格")
    change: float = Field(..., description="涨跌幅")
    volume: float = Field(..., description="成交量")

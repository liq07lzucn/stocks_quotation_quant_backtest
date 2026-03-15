"""
信号相关 API 路由
"""
from typing import List
from typing import Optional

from fastapi import APIRouter
from fastapi import Query

from backend.api.stock_service_mongodb import StockServiceMongoDB
from backend.api.strategies.magic_five_lines import detect_magic_five_signals
from backend.api.strategies.td_sequential import detect_td_sequential_signals

router = APIRouter()


@router.get("/stocks/{symbol}/signals/magic-five")
async def get_magic_five_signals(
    symbol: str,
    period: str = Query("daily", description="周期 (daily/weekly/monthly)"),
    limit: int = Query(1000, description="K 线数据数量限制"),
):
    """
    获取神奇五线信号

    - **symbol**: 股票代码
    - **period**: 周期
    - **limit**: 数据量限制
    """
    # 获取 K 线数据
    kline_data = StockServiceMongoDB.get_kline_data(
        symbol=symbol, period=period, limit=limit
    )

    if not kline_data:
        return {"signals": [], "count": 0}

    # 计算信号
    signals = detect_magic_five_signals(kline_data)

    return {
        "symbol": symbol,
        "period": period,
        "signals": signals,
        "count": len(signals),
    }


@router.get("/stocks/{symbol}/signals/td-sequential")
async def get_td_sequential_signals(
    symbol: str,
    period: str = Query("daily", description="周期 (daily/weekly/monthly)"),
    limit: int = Query(1000, description="K 线数据数量限制"),
):
    """
    获取神奇九转（TD 序列）信号

    - **symbol**: 股票代码
    - **period**: 周期
    - **limit**: 数据量限制
    """
    # 获取 K 线数据
    kline_data = StockServiceMongoDB.get_kline_data(
        symbol=symbol, period=period, limit=limit
    )

    if not kline_data:
        return {"signals": [], "count": 0}

    # 计算信号
    signals = detect_td_sequential_signals(kline_data)

    return {
        "symbol": symbol,
        "period": period,
        "signals": signals,
        "count": len(signals),
    }

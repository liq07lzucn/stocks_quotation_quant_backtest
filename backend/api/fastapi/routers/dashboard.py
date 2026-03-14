"""
Dashboard 相关 API 路由
"""
from datetime import datetime

from fastapi import APIRouter

from backend.api.fastapi.models.dashboard import DashboardStats
from backend.api.fastapi.models.dashboard import MarketData
from backend.api.fastapi.models.dashboard import Signal
from backend.api.fastapi.models.dashboard import Stock

router = APIRouter()


@router.get("/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats():
    """获取看板统计数据"""
    # TODO: 从数据库获取真实数据
    return {
        "marketIndex": 3275.40,
        "indexChange": 0.92,
        "signalCount": 12,
        "signalChange": 3,
        "stockCount": 156,
        "tradeCount": 8,
        "lastUpdate": datetime.now().strftime("%H:%M:%S"),
    }


@router.get("/dashboard/market", response_model=MarketData)
async def get_market_data():
    """获取大盘数据"""
    return {
        "index": 3275.40,
        "change": 0.92,
        "time": "15:00",
        "chartData": [
            {"time": "09:30", "price": 3245.8},
            {"time": "10:00", "price": 3251.2},
            {"time": "10:30", "price": 3248.6},
            {"time": "11:00", "price": 3255.4},
            {"time": "11:30", "price": 3260.1},
            {"time": "13:00", "price": 3258.3},
            {"time": "13:30", "price": 3265.7},
            {"time": "14:00", "price": 3271.2},
            {"time": "14:30", "price": 3268.9},
            {"time": "15:00", "price": 3275.4},
        ],
    }


@router.get("/dashboard/signals")
async def get_signals(limit: int = 10):
    """获取策略信号"""
    # TODO: 从数据库获取真实数据
    return {"count": limit, "signals": []}


@router.get("/dashboard/watchlist")
async def get_watchlist():
    """获取关注列表"""
    # TODO: 从数据库获取真实数据
    return []

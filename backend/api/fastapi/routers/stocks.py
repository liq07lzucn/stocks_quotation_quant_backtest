"""
股票相关 API 路由
"""
from typing import List
from typing import Optional

from fastapi import APIRouter
from fastapi import HTTPException
from fastapi import Query

from backend.api.fastapi.models.stock import AllStocksResponse
from backend.api.fastapi.models.stock import KlineResponse
from backend.api.fastapi.models.stock import StockInfo
from backend.api.fastapi.models.stock import StockQuote
from backend.api.fastapi.models.stock import StockSearchResponse
from backend.api.stock_service_mongodb import StockServiceMongoDB

router = APIRouter()


@router.get("/search", response_model=StockSearchResponse)
async def search_stocks(
    q: str = Query(..., description="股票代码或名称关键词", min_length=1)
):
    """
    搜索股票

    - **q**: 搜索关键词（代码或名称）
    - 返回最多 20 条匹配结果
    """
    results = StockServiceMongoDB.search_stocks(q)
    return {"count": len(results), "keyword": q, "results": results}


@router.get("/{symbol}/kline", response_model=KlineResponse)
async def get_kline(
    symbol: str,
    period: str = Query("daily", description="周期 (daily/weekly/monthly)"),
    start_date: Optional[str] = Query(None, description="开始日期 YYYYMMDD"),
    end_date: Optional[str] = Query(None, description="结束日期 YYYYMMDD"),
    limit: int = Query(1000, description="返回数量限制"),
    adjust: str = Query("qfq", description="复权类型 (qfq/hfq)"),
):
    """
    获取 K 线数据

    - **symbol**: 股票代码
    - **period**: 周期 (daily/weekly/monthly)
    - **start_date**: 开始日期
    - **end_date**: 结束日期
    - **limit**: 返回数量限制
    - **adjust**: 复权类型
    """
    data = StockServiceMongoDB.get_kline_data(
        symbol=symbol,
        start_date=start_date,
        end_date=end_date,
        limit=limit,
        period=period,
        adjust=adjust,
    )

    return {
        "symbol": symbol,
        "period": period,
        "adjust": adjust,
        "count": len(data),
        "data": data,
    }


@router.get("/{symbol}/info", response_model=StockInfo)
async def get_stock_info(symbol: str):
    """
    获取股票基本信息

    - **symbol**: 股票代码
    """
    from backend.api.stock_service_mongodb import StockServiceMongoDB

    info = StockServiceMongoDB.get_stock_info(symbol)
    if not info:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Stock not found")
    return info


@router.get("/{symbol}/quote", response_model=StockQuote)
async def get_stock_quote(symbol: str):
    """
    获取股票实时行情

    - **symbol**: 股票代码
    """
    quote = StockServiceMongoDB.get_realtime_quote(symbol)
    if not quote:
        raise HTTPException(status_code=404, detail="Stock not found")
    return quote


@router.get("/all", response_model=AllStocksResponse)
async def get_all_stocks():
    """
    获取所有 A 股列表
    """
    stocks = StockServiceMongoDB.get_all_stocks()
    return {"count": len(stocks), "stocks": stocks}

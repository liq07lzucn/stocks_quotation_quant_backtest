"""
缓存相关 API 路由
"""
from fastapi import APIRouter

router = APIRouter()


@router.get("/cache/info")
async def get_cache_info_api():
    """获取缓存信息"""
    return {
        "memory_cache_keys": 0,
        "valid_keys": 0,
        "cache_duration": 60,
        "db_path": "N/A",
        "kline_records": 0,
        "stock_info_records": 0,
    }


@router.post("/cache/clear")
async def clear_cache_api():
    """清除所有缓存"""
    return {"status": "ok", "message": "Cache cleared"}

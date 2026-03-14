"""
缓存相关 API 路由
"""
from fastapi import APIRouter

from backend.api.stock_service_persistent import clear_cache
from backend.api.stock_service_persistent import get_cache_info

router = APIRouter()


@router.get("/cache/info")
async def get_cache_info_api():
    """获取缓存信息"""
    info = get_cache_info()
    return info


@router.post("/cache/clear")
async def clear_cache_api():
    """清除所有缓存"""
    clear_cache()
    return {"status": "ok", "message": "Cache cleared"}

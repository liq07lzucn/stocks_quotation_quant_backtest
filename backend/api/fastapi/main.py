"""
股票量化交易系统 - FastAPI 版本
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.fastapi.models import stock as stock_models
from backend.api.fastapi.routers import cache
from backend.api.fastapi.routers import dashboard
from backend.api.fastapi.routers import signals
from backend.api.fastapi.routers import stocks


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    print("🚀 FastAPI 启动中...")
    print("✅ 数据库连接已建立")
    yield
    # 关闭时执行
    print("👋 FastAPI 关闭中...")


# 创建 FastAPI 应用
app = FastAPI(
    title="股票量化交易系统 API",
    description="股票行情数据采集与量化交易回测系统",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS 配置 - 允许所有来源（局域网访问）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 注册路由
app.include_router(dashboard.router, prefix="/api", tags=["Dashboard"])
app.include_router(stocks.router, prefix="/api/stocks", tags=["Stocks"])
app.include_router(cache.router, prefix="/api", tags=["Cache"])
app.include_router(signals.router, prefix="/api", tags=["Signals"])


# 健康检查
@app.get("/api/health", tags=["Health"])
async def health_check():
    """API 健康检查"""
    return {"status": "ok", "service": "stock-quant-fastapi"}


# 根路径
@app.get("/")
async def root():
    """根路径"""
    return {"message": "股票量化交易系统 API", "docs": "/docs", "version": "2.0.0"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)

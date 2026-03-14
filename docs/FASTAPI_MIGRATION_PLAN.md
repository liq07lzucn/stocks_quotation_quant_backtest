# 🚀 Flask 迁移到 FastAPI 方案

## 📋 迁移计划

### 阶段一：基础架构（1-2 小时）

1. ✅ 安装 FastAPI 依赖
2. ✅ 创建 FastAPI 应用结构
3. ✅ 配置 CORS 和中间件
4. ✅ 迁移核心路由

### 阶段二：API 迁移（3-4 小时）

1. Dashboard API
2. 股票相关 API
3. 策略相关 API
4. 回测相关 API
5. 设置相关 API

### 阶段三：数据层（1-2 小时）

1. MongoDB 服务层
2. 数据模型定义（Pydantic）
3. 数据验证

### 阶段四：测试和优化（1-2 小时）

1. API 测试
2. 性能优化
3. 文档生成

---

## 📦 依赖安装

```bash
# 安装 FastAPI 和相关依赖
pip install fastapi uvicorn[standard] python-multipart

# 可选：安装开发工具
pip install pytest httpx
```

**requirements.txt 更新**:

```txt
# Web 框架（替换 Flask）
fastapi>=0.109.0
uvicorn[standard]>=0.27.0
python-multipart>=0.0.6

# 保留现有依赖
pymongo>=4.16.0
tinydb>=4.8.0
python-dotenv>=1.2.2
flask-cors>=4.0.0  # 可选，FastAPI 有内置 CORS
```

---

## 🏗️ 项目结构

### 当前结构（Flask）

```
backend/
├── api/
│   ├── app.py           # Flask 应用
│   ├── routes.py        # 路由定义
│   ├── stock_service_mongodb.py  # 数据服务
│   └── database_mongodb.py       # 数据库连接
```

### 目标结构（FastAPI）

```
backend/
├── api/
│   ├── main.py          # FastAPI 应用入口
│   ├── app.py           # FastAPI 应用配置
│   ├── routers/         # 路由模块
│   │   ├── dashboard.py
│   │   ├── stocks.py
│   │   ├── strategies.py
│   │   ├── backtest.py
│   │   └── settings.py
│   ├── models/          # Pydantic 模型
│   │   ├── stock.py
│   │   ├── dashboard.py
│   │   └── response.py
│   ├── services/        # 业务逻辑层
│   │   ├── stock_service.py
│   │   └── mongo_service.py
│   └── database.py      # 数据库连接
```

---

## 🔧 代码迁移示例

### 1. Flask 路由 → FastAPI Router

**Flask 版本**:

```python
@api.route("/api/stocks/search", methods=["GET"])
def search_stocks_api():
    keyword = request.args.get("q", "")
    if not keyword:
        return jsonify({"error": "Missing keyword"}), 400
    results = stock_service.search_stocks(keyword)
    return jsonify({"count": len(results), "results": results})
```

**FastAPI 版本**:

```python
from fastapi import APIRouter, Query
from typing import List

router = APIRouter(prefix="/api/stocks", tags=["stocks"])

@router.get("/search", response_model=StockSearchResponse)
async def search_stocks(
    q: str = Query(..., description="股票代码或名称关键词", min_length=1)
):
    results = await stock_service.search_stocks(q)
    return {"count": len(results), "results": results}
```

### 2. Pydantic 模型定义

```python
from pydantic import BaseModel, Field
from typing import Optional, List

class StockInfo(BaseModel):
    code: str = Field(..., description="股票代码")
    name: str = Field(..., description="股票名称")
    code_location: str = Field(..., description="市场位置 (sh/sz)")

class StockSearchResponse(BaseModel):
    count: int = Field(..., description="结果数量")
    keyword: str = Field(..., description="搜索关键词")
    results: List[StockInfo] = Field(..., description="搜索结果列表")
```

### 3. FastAPI 应用入口

**backend/api/main.py**:

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from api.routers import dashboard, stocks, strategies, backtest, settings

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时执行
    print("🚀 FastAPI 启动中...")
    yield
    # 关闭时执行
    print("👋 FastAPI 关闭中...")

app = FastAPI(
    title="股票量化交易系统 API",
    description="股票行情数据采集与量化交易回测系统",
    version="2.0.0",
    lifespan=lifespan
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(dashboard.router)
app.include_router(stocks.router)
app.include_router(strategies.router)
app.include_router(backtest.router)
app.include_router(settings.router)

@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "stock-quant-api"}
```

---

## 📊 迁移对比

| 特性       | Flask                | FastAPI            | 优势      |
| ---------- | -------------------- | ------------------ | --------- |
| 路由装饰器 | `@app.route()`       | `@app.get()`       | 更直观    |
| 请求参数   | `request.args.get()` | `Query()`          | 自动验证  |
| 响应格式   | `jsonify()`          | Pydantic 模型      | 类型安全  |
| API 文档   | Flasgger（手动）     | Swagger UI（自动） | 自动生成  |
| 异步支持   | 有限                 | 原生 async/await   | 性能更好  |
| 数据验证   | 手动                 | Pydantic 自动      | 更安全    |
| 性能       | ⭐⭐⭐               | ⭐⭐⭐⭐⭐         | 快 2-3 倍 |

---

## 🎯 迁移步骤

### Step 1: 创建 FastAPI 基础结构

```bash
cd backend/api
mkdir routers models services
touch main.py routers/__init__.py
```

### Step 2: 迁移核心路由

1. 创建 `routers/stocks.py`
2. 迁移股票相关 API
3. 定义 Pydantic 模型
4. 测试 API

### Step 3: 迁移数据服务

1. 保留 `stock_service_mongodb.py`
2. 添加异步支持（可选）
3. 优化数据库连接

### Step 4: 更新启动脚本

**Dockerfile.backend**:

```dockerfile
# 替换启动命令
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

---

## ✅ 迁移检查清单

- [ ] 安装 FastAPI 依赖
- [ ] 创建项目结构
- [ ] 迁移 Dashboard API
- [ ] 迁移股票 API
- [ ] 迁移策略 API
- [ ] 迁移回测 API
- [ ] 迁移设置 API
- [ ] 定义 Pydantic 模型
- [ ] 配置 CORS
- [ ] 更新 Docker 配置
- [ ] 测试所有 API
- [ ] 验证 Swagger UI
- [ ] 性能测试
- [ ] 更新文档

---

## 📈 预期收益

### 性能提升

- **API 响应速度**: 提升 30-50%
- **并发能力**: 提升 2-3 倍
- **启动速度**: 提升 50%

### 开发体验

- **自动 API 文档**: ✅ Swagger UI
- **类型检查**: ✅ Pydantic 验证
- **代码提示**: ✅ IDE 自动补全
- **异步支持**: ✅ async/await

### 维护性

- **代码结构**: 更清晰
- **数据验证**: 更严格
- **错误处理**: 更规范
- **测试覆盖**: 更容易

---

## ⚠️ 注意事项

1. **向后兼容**

   - 保持 API 路径不变
   - 保持请求/响应格式不变
   - 前端无需修改

2. **数据迁移**

   - MongoDB 连接保持不变
   - 数据服务层可复用
   - 逐步迁移，确保稳定

3. **测试验证**
   - 每个 API 迁移后立即测试
   - 对比 Flask 和 FastAPI 响应
   - 确保功能一致

---

## 🚀 快速开始

```bash
# 1. 安装依赖
pip install fastapi uvicorn[standard] python-multipart

# 2. 创建基础结构
mkdir -p backend/api/{routers,models,services}

# 3. 创建 FastAPI 应用
# 参考上面的代码示例

# 4. 测试启动
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

# 5. 访问文档
# http://localhost:8000/docs
```

---

🦞 龙虾 41 号建议：先迁移核心 API（股票查询、K 线数据），验证可行后再迁移其他功能！

# 股票量化系统 - 自动化脚本

## 📋 脚本列表

| 脚本                | 功能                                               | 命令                          |
| ------------------- | -------------------------------------------------- | ----------------------------- |
| `run_all.sh`        | **一键运行**（环境+Build+UT+ Docker Compose 启动） | `./scripts/run_all.sh`        |
| `docker_start.sh`   | **Docker Compose 启动**（推荐）                    | `./scripts/docker_start.sh`   |
| `build_frontend.sh` | 前端 Build                                         | `./scripts/build_frontend.sh` |
| `build_backend.sh`  | 后端 Build                                         | `./scripts/build_backend.sh`  |
| `test_frontend.sh`  | 前端 UT                                            | `./scripts/test_frontend.sh`  |
| `test_backend.sh`   | 后端 UT                                            | `./scripts/test_backend.sh`   |
| `stop.sh`           | 停止服务                                           | `./scripts/stop.sh`           |
| `health_check.sh`   | 健康检查                                           | `./scripts/health_check.sh`   |
| `check_env.sh`      | 环境检查                                           | `./scripts/check_env.sh`      |
| `deploy_docker.sh`  | Docker 交互式部署                                  | `./scripts/deploy_docker.sh`  |

---

## 🚀 快速开始

### 方式 1：Docker Compose 启动（最推荐）⭐

```bash
cd /data/projects/work/50-stock_quant/stocks_quotation_quant_backtest
./scripts/docker_start.sh
```

**优势**：

- ✅ 环境完全隔离
- ✅ 一键启动前后端 + MongoDB
- ✅ 易于管理和扩展
- ✅ 生产环境推荐

### 方式 2：一键运行（包含 Build+UT）

```bash
cd /data/projects/work/50-stock_quant/stocks_quotation_quant_backtest
./scripts/run_all.sh
```

**执行流程**：

1. ✅ 检查环境（Python, Node.js, Docker）
2. 🔨 构建后端（创建 venv, 安装依赖，运行测试）
3. 🔨 构建前端（安装依赖，运行测试，打包）
4. 🧪 运行前后端测试
5. 🐳 **Docker Compose 启动服务**（优先）或传统方式

**访问地址**：

- 前端：http://localhost:5173
- 后端：http://localhost:8000
- API 文档：http://localhost:8000/docs

**Docker Compose 模式**：

- ✅ 自动检测 Docker 环境
- ✅ 使用 `deploy/docker-compose.yml`
- ✅ 容器化运行，环境隔离

---

### 方式 2：分步执行

```bash
# 1. 构建后端
./scripts/build_backend.sh

# 2. 构建前端
./scripts/build_frontend.sh

# 3. 运行测试
./scripts/test_frontend.sh
./scripts/test_backend.sh

# 4. 手动启动服务（后端使用 .venv 环境）
cd /data/projects/work/50-stock_quant/stocks_quotation_quant_backtest

# 后端（使用虚拟环境）
.venv/bin/python -m uvicorn backend.api.fastapi.main:app --host 0.0.0.0 --port 8000 &

# 前端
cd frontend
npm run dev &
```

---

## 📦 环境要求

### 必需

- **Python 3.11+** - 后端运行
- **Node.js 18+** - 前端构建

### 可选

- **Docker** - 容器化部署
- **Git** - 代码管理

### 检查环境

```bash
python3 --version
node --version
docker --version  # 可选
```

---

## 🧪 测试

### 前端测试

```bash
# 基本测试
./scripts/test_frontend.sh

# 带覆盖率
./scripts/test_frontend.sh --coverage
```

### 后端测试

```bash
# 基本测试
./scripts/test_backend.sh

# 带覆盖率
./scripts/test_backend.sh --coverage
```

---

## 🛑 停止服务

```bash
./scripts/stop.sh
```

---

## 📁 目录结构

```
项目根目录/
├── scripts/           # 自动化脚本
│   ├── README.md
│   ├── run_all.sh
│   ├── build_frontend.sh
│   ├── build_backend.sh
│   ├── test_frontend.sh
│   ├── test_backend.sh
│   ├── stop.sh
│   ├── health_check.sh
│   ├── check_env.sh
│   └── deploy_docker.sh
├── deploy/            # Docker 部署配置
│   ├── README.md
│   ├── Dockerfile.backend
│   ├── Dockerfile.frontend
│   ├── docker-compose.yml
│   └── ...
├── backend/           # 后端代码
├── frontend/          # 前端代码
└── tests/             # 后端测试
```

---

## ⚙️ 配置

### 环境变量

创建 `.env` 文件（项目根目录）：

```bash
# MongoDB 配置
MONGO_HOST=localhost
MONGO_PORT=27017
MONGO_USER=mongo_ptdYMX
MONGO_PASS=mongo_ps83jE
MONGO_DB=db_stocks

# API 配置
API_HOST=0.0.0.0
API_PORT=8000
LOG_LEVEL=INFO
```

### 端口配置

- 前端：`5173` (Vite 默认)
- 后端：`8000` (FastAPI)

修改端口请编辑对应脚本。

---

## 🐛 常见问题

### Q: 虚拟环境创建失败

```bash
# 手动创建
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Q: 前端依赖安装失败

```bash
cd frontend
rm -rf node_modules package-lock.json
npm install
```

### Q: 测试失败

```bash
# 查看详细错误
./scripts/test_frontend.sh -v
./scripts/test_backend.sh -v
```

### Q: 端口被占用

```bash
# 查看占用端口的进程
lsof -i :8000
lsof -i :5173

# 杀死进程
kill -9 <PID>

# 或运行停止脚本
./scripts/stop.sh
```

---

## 📊 测试覆盖率

生成覆盖率报告：

```bash
# 前端
cd frontend
npm run test:coverage

# 后端
./scripts/test_backend.sh --coverage
```

报告位置：

- 前端：`frontend/coverage/`
- 后端：`htmlcov/`

---

## 🔄 更新依赖

### 后端

```bash
source .venv/bin/activate
pip install --upgrade -r requirements.txt
pip freeze > requirements.txt
```

### 前端

```bash
cd frontend
npm update
npm install
```

---

## 📝 提交前检查

提交代码前请确保：

```bash
# 1. Build 通过
./scripts/build_frontend.sh
./scripts/build_backend.sh

# 2. 测试通过
./scripts/test_frontend.sh
./scripts/test_backend.sh

# 3. 服务能正常启动
./scripts/run_all.sh
```

---

## 📞 支持

如有问题，请检查：

1. 环境要求是否满足
2. 依赖是否完整安装
3. 端口是否被占用
4. 查看详细错误日志

祝使用愉快！🎉

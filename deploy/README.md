# Docker 部署目录

本目录包含所有 Docker 相关的配置文件和 Dockerfile。

---

## 📁 文件结构

```
deploy/
├── README.md              # 本文档
├── Dockerfile.backend     # 后端镜像（完整版）
├── Dockerfile.backend.slim # 后端镜像（精简版）
├── Dockerfile.frontend    # 前端镜像
├── docker-compose.yml     # 标准部署配置
├── docker-compose.full.yml # 完整部署配置（包含 MongoDB）
├── docker-compose.host-mongo.yml # 使用主机 MongoDB
└── fastapi.service        # systemd 服务文件
```

---

## 🚀 快速部署

### 方式 1：使用部署脚本（推荐）

```bash
cd /data/projects/work/50-stock_quant/stocks_quotation_quant_backtest
./scripts/deploy_docker.sh
```

脚本会自动：

- 检查 Docker 环境
- 选择部署模式
- 构建并启动服务

### 方式 2：Docker Compose（手动）

```bash
cd deploy

# 标准部署（使用外部 MongoDB）
docker-compose up -d

# 完整部署（包含 MongoDB）
docker-compose -f docker-compose.full.yml up -d

# 使用主机 MongoDB
docker-compose -f docker-compose.host-mongo.yml up -d
```

### 方式 2：单独构建

```bash
cd deploy

# 构建后端镜像
docker build -f Dockerfile.backend -t stock-backend:latest ..

# 构建前端镜像
docker build -f Dockerfile.frontend -t stock-frontend:latest ../frontend

# 启动容器
docker-compose up -d
```

---

## 🔧 配置说明

### 环境变量

创建 `.env` 文件（与 docker-compose.yml 同目录）：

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

### 端口映射

| 服务     | 容器端口 | 主机端口 | 说明       |
| -------- | -------- | -------- | ---------- |
| 后端 API | 8000     | 8000     | FastAPI    |
| 前端     | 5173     | 5173     | Vite       |
| MongoDB  | 27017    | 27017    | 仅完整部署 |

---

## 📊 部署配置对比

| 配置文件                        | MongoDB | 适用场景          |
| ------------------------------- | ------- | ----------------- |
| `docker-compose.yml`            | 外部    | 已有 MongoDB 环境 |
| `docker-compose.full.yml`       | 容器内  | 全新部署          |
| `docker-compose.host-mongo.yml` | 主机    | 开发环境          |

---

## 🔍 常用命令

### 查看状态

```bash
docker-compose ps
docker-compose logs -f
```

### 重启服务

```bash
docker-compose restart
docker-compose restart backend  # 只重启后端
docker-compose restart frontend # 只重启前端
```

### 停止服务

```bash
docker-compose down
docker-compose down -v  # 同时删除数据卷
```

### 更新镜像

```bash
docker-compose pull
docker-compose up -d --build
```

---

## 🐛 故障排查

### 后端无法启动

```bash
# 查看日志
docker-compose logs backend

# 检查 MongoDB 连接
docker-compose exec backend ping mongo
```

### 前端无法访问

```bash
# 查看日志
docker-compose logs frontend

# 检查端口占用
lsof -i :5173
```

### MongoDB 连接失败

```bash
# 测试连接
docker-compose exec backend python -c "from pymongo import MongoClient; MongoClient('mongodb://mongo:27017/').admin.command('ping')"
```

---

## 📝 systemd 服务

使用 `fastapi.service` 文件设置开机自启：

```bash
# 复制服务文件
sudo cp fastapi.service /etc/systemd/system/

# 重新加载 systemd
sudo systemctl daemon-reload

# 启用服务
sudo systemctl enable fastapi

# 启动服务
sudo systemctl start fastapi

# 查看状态
sudo systemctl status fastapi
```

---

## 🔄 镜像构建优化

### 使用国内源

Dockerfile 已配置：

- apt 源：阿里云
- PyPI 源：清华源

### 多阶段构建

```dockerfile
# 构建阶段
FROM python:3.11-slim as builder
RUN pip install --user --no-cache-dir -r requirements.txt

# 运行阶段
FROM python:3.11-slim
COPY --from=builder /root/.local /root/.local
```

### 镜像大小

| 镜像                    | 大小   | 说明   |
| ----------------------- | ------ | ------ |
| `stock-backend:latest`  | ~500MB | 完整版 |
| `stock-backend:slim`    | ~200MB | 精简版 |
| `stock-frontend:latest` | ~100MB | 前端   |

---

## 📞 支持

如有问题，请检查：

1. Docker 和 Docker Compose 版本
2. 端口是否被占用
3. 环境变量配置
4. 查看容器日志

祝部署顺利！🎉

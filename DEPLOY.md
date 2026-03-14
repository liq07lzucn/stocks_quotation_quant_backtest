# 🚀 Docker 双模式部署方案

## 📋 概述

本项目支持两种部署模式，智能检测自动选择：

### 模式一：精简模式（推荐）

- **使用场景**: 宿主机已有 MongoDB（1Panel 部署/原生安装）
- **容器数量**: 2 个（后端 + 前端）
- **启动速度**: 快（~30 秒）
- **资源占用**: 低

### 模式二：完整模式

- **使用场景**: 全新部署，宿主机无 MongoDB
- **容器数量**: 3 个（MongoDB + 后端 + 前端）
- **启动速度**: 中（~2-5 分钟，含镜像下载）
- **资源占用**: 中

## 🔍 自动检测机制

执行 `./start.sh` 时自动检测：

1. **检测 MongoDB 客户端**: `mongosh` / `mongo`
2. **检测 MongoDB 端口**: `localhost:27017`
3. **检测现有容器**: 是否有 MongoDB 容器
4. **选择模式**: 优先使用宿主机 MongoDB

## 📦 配置文件

| 文件                            | 说明     | 适用场景           |
| ------------------------------- | -------- | ------------------ |
| `docker-compose.host-mongo.yml` | 精简模式 | 宿主机有 MongoDB   |
| `docker-compose.full.yml`       | 完整模式 | 全新部署           |
| `docker-compose.yml`            | 默认配置 | 自动检测（已废弃） |

## 🚀 快速开始

### 方式一：自动检测（推荐）

```bash
# 自动检测环境并选择合适的模式
./start.sh
```

### 方式二：手动指定

```bash
# 强制使用精简模式（宿主机 MongoDB）
./start.sh --host-mongo

# 强制使用完整模式（容器 MongoDB）
./start.sh --full
```

### 方式三：脚本检测

```bash
# 运行检测脚本查看建议
./scripts/detect_and_deploy.sh
```

## 🏗️ 架构对比

### 精简模式架构

```
┌─────────────────────────────────────────────┐
│           1Panel 管理的 Docker               │
│  ┌───────────┐    ┌───────────┐            │
│  │ Frontend  │───▶│  Backend  │            │
│  │  :5173    │    │  :8000    │            │
│  └───────────┘    └─────┬─────┘            │
│                          │                  │
│                          ▼                  │
│              host.docker.internal:27017     │
└──────────────────────────│──────────────────┘
                           │
                    ┌──────▼──────┐
                    │ 宿主机 MongoDB │
                    │  (1Panel 部署) │
                    └─────────────┘
```

### 完整模式架构

```
┌─────────────────────────────────────────────┐
│           1Panel 管理的 Docker               │
│  ┌───────────┐    ┌───────────┐            │
│  │ Frontend  │───▶│  Backend  │            │
│  │  :5173    │    │  :8000    │            │
│  └───────────┘    └─────┬─────┘            │
│                          │                  │
│                          ▼                  │
│                    ┌───────────┐            │
│                    │  MongoDB  │            │
│                    │  :27017   │            │
│                    └─────┬─────┘            │
│                          │                  │
│                    Docker Volume            │
│                    (数据持久化)              │
└─────────────────────────────────────────────┘
```

## 🔧 环境变量配置

`.env` 文件配置：

```bash
# MongoDB 配置
MONGO_HOST=localhost          # 精简模式自动覆盖为 host.docker.internal
MONGO_PORT=27017
MONGO_USER=mongo_ptdYMX
MONGO_PASS=mongo_ps83jE
MONGO_DB=db_stocks

# 应用配置
DEBUG=True
LOG_LEVEL=INFO
```

## 📊 模式选择建议

| 场景                  | 推荐模式 | 理由         |
| --------------------- | -------- | ------------ |
| 1Panel 已部署 MongoDB | 精简模式 | 复用现有资源 |
| 原生安装 MongoDB      | 精简模式 | 避免重复部署 |
| 开发环境测试          | 精简模式 | 快速启动     |
| 全新服务器            | 完整模式 | 一键部署     |
| 隔离测试环境          | 完整模式 | 数据独立     |

## 🛠️ 故障排查

### MongoDB 连接失败

```bash
# 检查宿主机 MongoDB 状态
systemctl status mongod

# 检查端口
netstat -tlnp | grep 27017

# 测试连接
mongosh --eval "db.adminCommand('ping')"
```

### Docker 网络问题

```bash
# 检查 host.docker.internal 解析
docker run --rm alpine ping -c 1 host.docker.internal

# 重启 Docker
sudo systemctl restart docker
```

### 切换模式

```bash
# 停止当前服务
./stop.sh

# 清除容器（可选）
docker-compose -f docker-compose.host-mongo.yml down
docker-compose -f docker-compose.full.yml down

# 切换模式启动
./start.sh --full          # 或 --host-mongo
```

## 📝 注意事项

1. **数据持久化**: 精简模式数据在宿主机，完整模式在 Docker volume
2. **端口占用**: 确保 5173、8000、27017 端口未被占用
3. **防火墙**: 确保 Docker 容器能访问宿主机 27017 端口
4. **备份**: 定期备份 MongoDB 数据

---

🦞 龙虾 41 号祝您部署顺利！

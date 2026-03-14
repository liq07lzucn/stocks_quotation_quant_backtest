# 🐳 Docker 部署指南

快速使用 Docker Compose 部署股票行情管理系统。

## 📋 前置要求

- Docker 20.10+
- Docker Compose 2.0+

## 🚀 快速启动

### 1. 配置环境变量

```bash
# 复制示例配置
cp .env.example .env

# 编辑 .env 文件，确认 MongoDB 密码等配置
```

### 2. 一键启动

```bash
# 开发模式（前台运行，查看日志）
./start.sh

# 生产模式（后台运行）
./start.sh prod

# 后台查看日志
docker-compose logs -f
```

### 3. 访问服务

| 服务     | 地址                       | 说明         |
| -------- | -------------------------- | ------------ |
| 前端     | http://localhost:5173      | React 界面   |
| 后端 API | http://localhost:8000      | Flask API    |
| API 文档 | http://localhost:8000/docs | Swagger 文档 |
| MongoDB  | localhost:27017            | 数据库       |

## 🛑 停止服务

```bash
# 正常停止（保留数据）
./stop.sh

# 清理模式（删除所有数据卷）
./stop.sh --clean
```

## 🔄 重启服务

```bash
# 重启
./restart.sh

# 清理后重启
./restart.sh --clean
```

## 📦 服务说明

### MongoDB

- 镜像：`mongo:7.0`
- 数据持久化：Docker volume
- 端口：27017

### Backend (Flask)

- 镜像：自定义构建
- Python 3.11
- 端口：8000
- 热重载：开发模式下启用

### Frontend (React + Vite)

- 镜像：自定义构建
- Node 20
- 端口：5173
- 热重载：开发模式下启用

### Data Collector

- 定时任务调度器
- 自动获取股票数据
- 依赖 MongoDB

## 🔧 常用命令

```bash
# 查看服务状态
docker-compose ps

# 查看特定服务日志
docker-compose logs backend
docker-compose logs frontend
docker-compose logs mongodb

# 进入容器
docker-compose exec backend bash
docker-compose exec frontend sh
docker-compose exec mongodb mongosh -u mongo_ptdYMX -p mongo_ps83jE

# 重建容器
docker-compose up -d --build

# 清理未使用的资源
docker system prune -a
```

## 📝 环境变量

| 变量       | 默认值       | 说明           |
| ---------- | ------------ | -------------- |
| MONGO_USER | mongo_ptdYMX | MongoDB 用户名 |
| MONGO_PASS | mongo_ps83jE | MongoDB 密码   |
| MONGO_DB   | db_stocks    | 数据库名       |
| LOG_LEVEL  | INFO         | 日志级别       |
| DEBUG      | True         | 调试模式       |

## ⚠️ 注意事项

1. **首次启动**：MongoDB 初始化需要 10-30 秒
2. **数据持久化**：数据存储在 Docker volume 中，`--clean` 会删除所有数据
3. **端口冲突**：确保 5173、8000、27017 端口未被占用
4. **内存要求**：建议至少 4GB 可用内存

## 🐛 故障排查

### 后端无法连接 MongoDB

```bash
# 检查 MongoDB 是否启动
docker-compose ps mongodb

# 查看 MongoDB 日志
docker-compose logs mongodb

# 测试连接
docker-compose exec backend python -c "from pymongo import MongoClient; c = MongoClient('mongodb://mongo_ptdYMX:mongo_ps83jE@mongodb:27017/'); print(c.list_database_names())"
```

### 前端无法访问后端

- 检查 `.env` 中 `VITE_API_URL` 配置
- 确认后端服务正常运行
- 查看浏览器控制台错误信息

### 端口被占用

```bash
# 查找占用端口的进程
lsof -i :5173
lsof -i :8000
lsof -i :27017

# 修改 docker-compose.yml 中的端口映射
```

---

🦞 龙虾 41 号祝您使用愉快！

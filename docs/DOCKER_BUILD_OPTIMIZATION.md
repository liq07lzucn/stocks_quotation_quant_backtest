# 🐳 Docker 构建优化指南

## 📊 构建慢的原因分析

### 问题定位

通过 `docker history` 分析，构建慢的主要瓶颈：

| 步骤                              | 大小  | 耗时       | 原因             |
| --------------------------------- | ----- | ---------- | ---------------- |
| `pip install -r requirements.txt` | 382MB | 15-20 分钟 | 科学计算包体积大 |
| `apt-get install gcc g++`         | 255MB | 3-5 分钟   | 系统包下载       |
| 其他步骤                          | <10MB | <1 分钟    | -                |

### 根本原因

1. **科学计算包体积大**：

   - `pandas`: ~40MB
   - `numpy`: ~20MB
   - `matplotlib`: ~30MB
   - `akshare`: 依赖众多

2. **网络下载慢**：

   - 即使使用清华源，大文件下载仍需时间
   - 无 Docker 层缓存时每次都要重新下载

3. **编译耗时**：
   - 部分包需要编译 C 扩展
   - `gcc/g++` 安装增加基础镜像大小

## 🚀 优化方案

### 方案一：分层安装（推荐）

**原理**：将依赖分层安装，利用 Docker 缓存

```dockerfile
# 先安装轻量级包（变化少）
RUN pip install flask pymongo requests ...

# 再安装重量级包（变化多）
RUN pip install pandas numpy matplotlib ...
```

**优势**：

- 轻量级包缓存命中率高
- 只重新安装变化的包
- 构建时间减少 40-60%

### 方案二：使用预构建镜像

**原理**：基于预编译科学计算包的镜像

```dockerfile
FROM python:3.11-slim
# 或使用
FROM continuumio/miniconda3
```

**优势**：

- `numpy`、`pandas` 等已预编译
- 无需编译 C 扩展
- 构建时间减少 70-80%

### 方案三：多阶段构建

**原理**：在构建阶段安装依赖，最终镜像只复制结果

```dockerfile
FROM python:3.11-slim as builder
RUN pip install --user --no-cache-dir -r requirements.txt

FROM python:3.11-slim
COPY --from=builder /root/.local /root/.local
```

**优势**：

- 最终镜像更小
- 构建层可复用

### 方案四：本地构建后导入

**原理**：本地构建一次，导出镜像，其他机器导入

```bash
# 本地构建
docker build -t stock-backend:latest .

# 导出镜像
docker save stock-backend:latest | gzip > stock-backend.tar.gz

# 目标机器导入
docker load < stock-backend.tar.gz
```

**优势**：

- 只需构建一次
- 分发速度快

## ⚡ 快速优化建议

### 立即生效的优化

1. **确保使用镜像加速**：

```bash
# 检查 /etc/docker/daemon.json
{
  "registry-mirrors": ["https://docker.1panel.live"]
}
```

2. **使用 `.dockerignore` 排除无关文件**：

```
.git
*.pyc
__pycache__
*.log
.env
venv/
node_modules/
```

3. **优化 requirements.txt 顺序**：

```txt
# 轻量级包在前
flask
requests
pymongo

# 重量级包在后
numpy
pandas
matplotlib
akshare
```

### 长期优化

1. **维护私有镜像仓库**：

   - 预构建基础镜像
   - 团队共享

2. **使用 BuildKit 缓存**：

```bash
DOCKER_BUILDKIT=1 docker build --cache-from=stock-backend:latest .
```

3. **定期更新基础镜像**：
   - 获取最新安全补丁
   - 利用预编译包更新

## 📈 优化效果对比

| 方案       | 构建时间   | 镜像大小 | 推荐场景    |
| ---------- | ---------- | -------- | ----------- |
| 原始方案   | 20-25 分钟 | 784MB    | -           |
| 分层安装   | 10-15 分钟 | 750MB    | ✅ 开发环境 |
| 预构建镜像 | 5-8 分钟   | 700MB    | ✅ 生产环境 |
| 多阶段构建 | 8-12 分钟  | 500MB    | ✅ CI/CD    |
| 本地导入   | 1-2 分钟   | 750MB    | ✅ 团队分发 |

## 🔧 当前配置

项目已优化：

- ✅ PyPI 清华镜像源
- ✅ 分层安装依赖
- ✅ 精简系统包
- ✅ `.dockerignore` 排除

预计构建时间：**10-15 分钟**（首次），后续**5-8 分钟**（有缓存）

---

🦞 龙虾 41 号优化建议

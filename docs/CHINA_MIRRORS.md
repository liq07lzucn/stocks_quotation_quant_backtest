# 🇨🇳 国内源配置清单

## ✅ 已配置的国内源

### 1. Docker 镜像加速

**配置位置**: `/etc/docker/daemon.json`

```json
{
  "registry-mirrors": ["https://docker.1panel.live"]
}
```

**状态**: ✅ 已配置（1Panel 自动部署）

**其他可用镜像源**:

- 阿里云：`https://<your-id>.mirror.aliyuncs.com`
- 腾讯云：`https://mirror.ccs.tencentyun.com`
- 网易：`https://hub-mirror.c.163.com`
- 中科大：`https://docker.mirrors.ustc.edu.cn`

---

### 2. PyPI Python 包

**配置位置**: Dockerfile 内配置

```dockerfile
RUN pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple && \
    pip config set global.trusted-host pypi.tuna.tsinghua.edu.cn
```

**状态**: ✅ 已配置（清华源）

**其他可用源**:

- 阿里云：`https://mirrors.aliyun.com/pypi/simple/`
- 中科大：`https://pypi.mirrors.ustc.edu.cn/simple/`
- 豆瓣：`https://pypi.doubanio.com/simple/`
- 华为云：`https://repo.huaweicloud.com/repository/pypi/simple/`

---

### 3. APT Debian 包

**配置位置**: Dockerfile 内配置（构建时替换）

```dockerfile
RUN sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list.d/debian.sources
```

**状态**: ✅ 已配置（阿里云源）

**其他可用源**:

- 清华源：`https://mirrors.tuna.tsinghua.edu.cn/debian/`
- 中科大：`https://mirrors.ustc.edu.cn/debian/`
- 网易：`https://mirrors.163.com/debian/`

---

## 📋 完整配置检查清单

### 宿主机配置

```bash
# 1. 检查 Docker 镜像源
cat /etc/docker/daemon.json
# 应包含 registry-mirrors

# 2. 重启 Docker 使配置生效
sudo systemctl daemon-reload
sudo systemctl restart docker

# 3. 验证 Docker 源
docker info | grep -A 5 "Registry Mirrors"
```

### Dockerfile 配置

```dockerfile
# ✅ apt 源（阿里云）
RUN sed -i 's/deb.debian.org/mirrors.aliyun.com/g' /etc/apt/sources.list.d/debian.sources

# ✅ PyPI 源（清华）
RUN pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple

# ✅ 安装依赖
RUN apt-get update && apt-get install -y gcc g++
RUN pip install -r requirements.txt
```

---

## 🚀 测试国内源速度

### 测试 PyPI 源

```bash
# 测试清华源
curl -I https://pypi.tuna.tsinghua.edu.cn/simple/

# 测试阿里云
curl -I https://mirrors.aliyun.com/pypi/simple/

# 预期响应时间：< 100ms
```

### 测试 Docker 源

```bash
# 拉取小镜像测试
time docker pull alpine:latest

# 预期速度：> 5MB/s
```

### 测试 apt 源

```bash
# 在容器内测试
docker run --rm debian:latest bash -c "apt-get update && time apt-get install -y curl"

# 预期速度：> 1MB/s
```

---

## ⚠️ 常见问题排查

### 问题 1: Docker 构建仍然慢

**检查**:

```bash
# 1. 确认 Docker 源生效
docker info | grep -A 5 "Registry Mirrors"

# 2. 查看构建日志，确认使用的是哪个源
docker build --progress=plain . 2>&1 | grep -E "pypi|debian|aliyun"
```

**解决**:

```bash
# 强制使用国内源重建
docker build --no-cache --build-arg PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple .
```

### 问题 2: pip 仍然从官方源下载

**检查**:

```bash
# 查看当前 pip 配置
pip config list

# 或在 Dockerfile 中添加调试
RUN pip config list -v
```

**解决**:

```dockerfile
# 确保在 requirements.txt 之前配置
RUN pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
COPY requirements.txt .
RUN pip install -r requirements.txt
```

### 问题 3: apt 源无法连接

**解决**:

```dockerfile
# 使用多个备选源
RUN echo "deb https://mirrors.aliyun.com/debian bookworm main contrib non-free non-free-firmware" > /etc/apt/sources.list && \
    echo "deb https://mirrors.tuna.tsinghua.edu.cn/debian bookworm main contrib non-free non-free-firmware" >> /etc/apt/sources.list && \
    apt-get update
```

---

## 📊 速度对比

| 资源类型    | 官方源       | 国内源     | 提升     |
| ----------- | ------------ | ---------- | -------- |
| Docker 镜像 | 1-2 MB/s     | 10-20 MB/s | **10x**  |
| PyPI 包     | 50-100 KB/s  | 5-10 MB/s  | **100x** |
| APT 包      | 100-200 KB/s | 5-8 MB/s   | **50x**  |

**构建时间对比**:

- 无国内源：25-30 分钟
- 全链路国内源：8-12 分钟
- **提升**: 60-70% ⬆️

---

## 🔧 一键配置脚本（宿主机）

```bash
#!/bin/bash
# 配置 Docker 国内镜像源

cat > /etc/docker/daemon.json << EOF
{
  "registry-mirrors": [
    "https://docker.1panel.live",
    "https://hub-mirror.c.163.com",
    "https://mirror.ccs.tencentyun.com"
  ]
}
EOF

systemctl daemon-reload
systemctl restart docker

echo "✅ Docker 国内源配置完成"
docker info | grep -A 5 "Registry Mirrors"
```

---

🦞 龙虾 41 号提示：项目 Dockerfile 已全链路配置国内源，构建速度应该显著提升！

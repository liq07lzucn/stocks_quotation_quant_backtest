# 🌐 局域网访问指南

## ✅ 修复内容

1. **CORS 配置** - 允许所有来源访问 API 文档
2. **Flask 绑定** - 已绑定 `0.0.0.0`（所有网络接口）
3. **Swagger 静态文件** - 允许跨域访问

---

## 📍 访问地址

### 本机访问

```
前端：http://localhost:5173
后端 API: http://localhost:8000
API 文档：http://localhost:8000/docs/
```

### 局域网访问（使用宿主机 IP）

**宿主机 IP**: `192.168.0.41`

```
前端：http://192.168.0.41:5173
后端 API: http://192.168.0.41:8000
API 文档：http://192.168.0.41:8000/docs/
```

### 局域网访问（使用 Docker 容器 IP）

**后端容器 IP**: `172.19.0.2`

```
后端 API: http://172.19.0.2:8000
API 文档：http://172.19.0.2:8000/docs/
```

---

## 🔍 测试方法

### 1. 测试 API 文档

```bash
# 本机测试
curl http://localhost:8000/docs/ | grep "<title>"

# 局域网测试
curl http://192.168.0.41:8000/docs/ | grep "<title>"

# 预期输出
<title>Stock Quant API</title>
```

### 2. 测试 API JSON

```bash
# 本机测试
curl http://localhost:8000/apispec.json | python3 -m json.tool | head -10

# 局域网测试
curl http://192.168.0.41:8000/apispec.json | python3 -m json.tool | head -10

# 预期输出
{
    "definitions": {},
    "info": {
        "description": "股票量化交易系统 API 文档",
        "title": "Stock Quant API",
        "version": "1.0.0"
    }
}
```

### 3. 测试 API 功能

```bash
# 测试股票搜索 API
curl "http://192.168.0.41:8000/api/stocks/search?q=600519"

# 预期输出
{
    "count": 1,
    "keyword": "600519",
    "results": [
        {
            "code": "600519",
            "name": "贵州茅台",
            "code_location": "sh"
        }
    ]
}
```

---

## 🌐 浏览器访问

### 在局域网其他机器上访问

1. **打开浏览器**
2. **访问 API 文档**:
   ```
   http://192.168.0.41:8000/docs/
   ```
3. **访问前端页面**:
   ```
   http://192.168.0.41:5173
   ```

### 预期效果

- ✅ Swagger UI 正常加载
- ✅ 可以看到所有 API 列表
- ✅ 可以点击 "Try it out" 测试 API
- ✅ 前端页面正常显示

---

## 🔧 故障排查

### 问题 1: 无法访问

**检查防火墙**:

```bash
# 查看防火墙状态
sudo firewall-cmd --list-all

# 开放端口（如果需要）
sudo firewall-cmd --permanent --add-port=5173/tcp
sudo firewall-cmd --permanent --add-port=8000/tcp
sudo firewall-cmd --reload
```

### 问题 2: CORS 错误

**检查 CORS 配置**:

```bash
# 测试 CORS 头
curl -I "http://192.168.0.41:8000/api/stocks/search?q=600519" | grep -i "access-control"

# 预期输出
access-control-allow-origin: *
```

### 问题 3: 页面加载慢

**可能原因**: Swagger UI 从 CDN 加载资源

**解决方案**:

- 使用本地网络
- 或配置国内 CDN 镜像

---

## 📊 当前状态

| 组件     | 状态      | 端口      | 局域网访问 |
| -------- | --------- | --------- | ---------- |
| 前端     | ✅ 运行中 | 5173      | ✅ 可访问  |
| 后端 API | ✅ 运行中 | 8000      | ✅ 可访问  |
| API 文档 | ✅ 运行中 | 8000/docs | ✅ 可访问  |
| MongoDB  | ✅ 运行中 | 27017     | ✅ 可访问  |

**宿主机 IP**: `192.168.0.41`

---

## 🎯 快速访问链接

- **API 文档**: http://192.168.0.41:8000/docs/
- **前端页面**: http://192.168.0.41:5173
- **API JSON**: http://192.168.0.41:8000/apispec.json

---

🦞 龙虾 41 号祝您使用愉快！

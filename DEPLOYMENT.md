# 部署说明

## ⚠️ 重要：后端运行环境

**后端必须运行在 `.venv` 虚拟环境下！**

---

## ✅ 正确的启动方式

### 方式 1：使用一键运行脚本（推荐）

```bash
./scripts/run_all.sh
```

脚本会自动：

- ✅ 使用 `.venv/bin/python` 启动后端
- ✅ 日志输出到 `logs/backend.log`
- ✅ 后台运行

### 方式 2：手动启动

```bash
cd /data/projects/work/50-stock_quant/stocks_quotation_quant_backtest

# 使用虚拟环境的 Python
.venv/bin/python -m uvicorn backend.api.fastapi.main:app --host 0.0.0.0 --port 8000

# 或后台运行
nohup .venv/bin/python -m uvicorn backend.api.fastapi.main:app > logs/backend.log 2>&1 &
```

### 方式 3：激活虚拟环境

```bash
cd /data/projects/work/50-stock_quant/stocks_quotation_quant_backtest

# 激活虚拟环境
source .venv/bin/activate

# 验证 Python 路径
which python
# 应该输出：/data/projects/work/50-stock_quant/stocks_quotation_quant_backtest/.venv/bin/python

# 启动后端
python -m uvicorn backend.api.fastapi.main:app --host 0.0.0.0 --port 8000
```

---

## ❌ 错误的启动方式

```bash
# ❌ 使用系统 Python
python -m uvicorn backend.api.fastapi.main:app

# ❌ 使用错误的虚拟环境
source venv/bin/activate  # 这是旧环境
python -m uvicorn backend.api.fastapi.main:app
```

---

## 🔍 如何检查后端是否在正确的环境下运行

### 方法 1：检查进程

```bash
ps aux | grep uvicorn
```

**正确输出**（包含 `.venv`）：

```
qiangge  12345  0.0  0.0  /data/projects/work/50-stock_quant/stocks_quotation_quant_backtest/.venv/bin/python -m uvicorn ...
```

**错误输出**（系统 Python）：

```
root     12345  0.0  0.0  /usr/bin/python -m uvicorn ...
```

### 方法 2：检查 Python 路径

```bash
# 获取后端 PID
PID=$(pgrep -f "uvicorn backend.api.fastapi.main:app")

# 检查 Python 路径
ls -l /proc/$PID/exe
```

**正确输出**：

```
/proc/12345/exe -> /data/projects/work/50-stock_quant/stocks_quotation_quant_backtest/.venv/bin/python
```

**错误输出**：

```
/proc/12345/exe -> /usr/bin/python
```

### 方法 3：使用健康检查脚本

```bash
./scripts/health_check.sh
```

---

## 🛑 停止当前运行的后端

```bash
# 停止所有 uvicorn 进程
pkill -f "uvicorn backend.api.fastapi.main:app"

# 或使用停止脚本
./scripts/stop.sh
```

---

## 📋 检查清单

启动后端前，请确认：

- [ ] 虚拟环境存在：`ls -d .venv`
- [ ] 使用 `.venv/bin/python` 启动
- [ ] 日志输出到 `logs/backend.log`
- [ ] 健康检查通过：`curl http://localhost:8000/api/health`

---

## 🔄 如果已经用错误方式启动了

1. **停止当前进程**

   ```bash
   pkill -f "uvicorn backend.api.fastapi.main:app"
   ```

2. **使用正确方式重启**

   ```bash
   .venv/bin/python -m uvicorn backend.api.fastapi.main:app --host 0.0.0.0 --port 8000 &
   ```

3. **验证**
   ```bash
   ./scripts/health_check.sh
   ```

---

## 📞 常见问题

### Q: 为什么要用 .venv？

A: 虚拟环境确保：

- 依赖版本一致
- 不污染系统 Python
- 避免权限问题

### Q: .venv 不存在怎么办？

A: 运行构建脚本自动创建：

```bash
./scripts/build_backend.sh
```

### Q: 如何确认依赖已安装？

A: 检查已安装的包：

```bash
.venv/bin/pip list | grep -E "fastapi|uvicorn|pymongo"
```

---

## 📊 环境对比

| 项目        | 系统 Python       | .venv              |
| ----------- | ----------------- | ------------------ |
| Python 路径 | `/usr/bin/python` | `.venv/bin/python` |
| 包管理      | `pip`             | `.venv/bin/pip`    |
| 依赖隔离    | ❌ 全局共享       | ✅ 项目独立        |
| 推荐度      | ❌ 不推荐         | ✅ 推荐            |

---

**记住：始终使用 `.venv/bin/python` 启动后端！** 🎯

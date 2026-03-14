# 股票数据免费 API 封装

> 🦞 龙虾 41 号 2026-03-13

## 📚 概述

本模块封装了免费的股票数据 API，支持：

- **新浪财经 API** - 实时行情、K 线数据
- **东方财富 API** - K 线数据（支持日期范围）
- **MongoDB 入库** - 自动去重、增量更新

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install python-dotenv pymongo requests
```

### 2. 配置 MongoDB

编辑 `.env` 文件：

```bash
MONGO_HOST=localhost
MONGO_PORT=27017
MONGO_USERNAME=mongo_ptdYMX
MONGO_PASSWORD=mongo_ps83jE
MONGO_DATABASE=db_stocks
```

### 3. 基本使用

```python
from backend.api.stock_api_free import StockAPI, get_mongo_config_from_env

# 读取配置
config = get_mongo_config_from_env('.env')

# 初始化 API
api = StockAPI(config)

# 获取日线数据
klines = api.get_sina_daily('002813', count=100)

# 获取小时线数据
klines_60m = api.get_sina_kline('002813', scale=60)

# 保存到 MongoDB
api.save_to_mongo('002813', klines, source='sina')

# 获取并保存（一步完成）
api.fetch_and_save('002813', api='eastmoney')

# 批量处理
codes = ['002813', '600519', '000001']
stats = api.fetch_stocks_batch(codes, delay=0.2)

# 关闭连接
api.close()
```

## 📊 API 说明

### 新浪财经 API

| 方法                  | 说明          | 参数                  |
| --------------------- | ------------- | --------------------- |
| `get_sina_kline()`    | 获取 K 线数据 | scale: 5/15/30/60/101 |
| `get_sina_daily()`    | 获取日线      | count: 返回天数       |
| `get_sina_realtime()` | 实时行情      | codes: 股票代码列表   |

**K 线类型 (scale)**:

- `5` - 5 分钟
- `15` - 15 分钟
- `30` - 30 分钟
- `60` - 60 分钟（小时线）
- `101` - 日线

### 东方财富 API

| 方法                    | 说明      | 参数          |
| ----------------------- | --------- | ------------- |
| `get_eastmoney_kline()` | 获取 K 线 | klt, beg, end |
| `get_eastmoney_daily()` | 获取日线  | beg, end      |

**K 线类型 (klt)**:

- `1` - 1 分钟
- `5` - 5 分钟
- `60` - 60 分钟
- `101` - 日线

**优势**: 支持日期范围查询，适合增量同步

## 🔄 增量同步

### 手动同步单只股票

```bash
cd /data/projects/work/50-stock_quant/stocks_quotation_quant_backtest
python3 scripts/sync_stock_daily.py
```

### 定时任务 (Cron)

编辑 crontab:

```bash
crontab -e
```

添加每日收盘后同步（工作日 18:00）:

```bash
0 18 * * 1-5 /usr/bin/python3 /data/projects/work/50-stock_quant/stocks_quotation_quant_backtest/scripts/sync_stock_daily.py >> /var/log/stock_sync.log 2>&1
```

## 📁 目录结构

```
backend/api/
├── stock_api_free.py      # API 封装主模块
├── README.md              # 本文档
└── __init__.py

scripts/
├── sync_stock_daily.py    # 增量同步脚本
└── ...
```

## 🛠️ 高级用法

### 1. 查询 MongoDB

```python
from pymongo import MongoClient

client = MongoClient("mongodb://user:pass@localhost:27017/")
db = client['db_stocks']

# 查询某股票最近数据
result = db.stocks_table.find(
    {'code': '002813'},
    sort=[('date', -1)],
    limit=10
)

for doc in result:
    print(f"{doc['date']}: {doc['close']}")
```

### 2. 数据导出

```python
# 导出为 CSV
import pandas as pd

data = list(db.stocks_table.find(
    {'code': '002813'},
    {'_id': 0}
).sort('date', -1))

df = pd.DataFrame(data)
df.to_csv('002813_daily.csv', index=False)
```

### 3. 实时监控股价

```python
# 监控多只股票
codes = ['002813', '600519', '000001']
realtime = api.get_sina_realtime(codes)

for symbol, data in realtime.items():
    print(f"{symbol}: {data['name']} - {data['close']}元")
```

## ⚠️ 注意事项

### API 限制

| API      | 限制     | 建议                |
| -------- | -------- | ------------------- |
| 新浪     | 频率限制 | 请求间隔 0.1-0.2 秒 |
| 东方财富 | 频率限制 | 请求间隔 0.2-0.5 秒 |

### 错误处理

```python
try:
    klines = api.get_sina_daily('002813')
    if not klines:
        print("API 返回空数据，可能被限流")
except Exception as e:
    print(f"请求失败：{e}")
```

### 数据质量

- 新浪数据可能存在延迟
- 东方财富数据更准确，支持复权
- 建议交叉验证重要数据

## 📝 更新日志

- **2026-03-13**: 初始版本，支持新浪/东方财富 API
- 待添加：更多 API 源、数据校验、缓存机制

## 🦞 技术支持

有问题联系：龙虾 41 号

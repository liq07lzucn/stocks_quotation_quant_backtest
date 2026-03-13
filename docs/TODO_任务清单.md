# 📋 股票数据入库 TODO 清单

**创建时间**: 2026-03-13 07:00
**最后更新**: 2026-03-13 07:40

**统一环境**: miniconda myenv (`/home/qiangge/.conda/envs/myenv`)
**项目负责人**: 龙虾指挥官
**执行 AI**: 龙虾 41 号 🦞

---

## 🎯 项目总览

**项目路径**: `/data/projects/work/50-stock_quant/stocks_quotation_quant_backtest`

**目标**: 完成 A 股全市场数据入库（日线 + 财务 + PDF）

**预计完成时间**: 2026-03-13 12:00（财务数据完成）

---

## 📊 当前进度总览

| 任务         | 进度                      | 状态      | 预计完成 |
| ------------ | ------------------------- | --------- | -------- |
| 日线数据入库 | 72.8% (971,218/1,334,250) | 🔄 进行中 | 07:30    |
| 财务指标抓取 | 481/5337 (9.0%)           | 🔄 进行中 | 12:00    |
| PDF 爬虫开发 | 0%                        | ⏳ 待开始 | -        |
| PDF 批量下载 | 0%                        | ⏳ 待开始 | -        |

---

## 🔴 第一阶段：紧急任务（今天完成）

### 1.1 日线数据入库 ⏱️

**状态**: 🔄 进行中 (72.8%)

**详情**:

- ✅ 已入库：971,218 条记录
- ✅ 已完成：4,046 只股票
- ⏳ 剩余：1,291 只股票
- 📅 日期范围：20250312 ~ 20260312 (243 天)

**预计完成**: 07:30（约 30 分钟）

**监控方式**:

```bash
cd /data/projects/work/50-stock_quant/stocks_quotation_quant_backtest
./venv/bin/python scripts/check_progress.py
```

**自动提醒**: 已设置 07:21 触发（任务 ID: `d6abe7a2-45d7-4159-8024-f973176383d4`）

**下一步**:

- [ ] 等待自动完成
- [ ] 验证 100% 完成
- [ ] 抽检数据质量

---

### 1.2 财务指标抓取 📈

**状态**: ✅ 已完成！(07:22)

**详情**:

- ✅ 已完成：5,337 只股票
- ✅ 新增：105,764 条记录
- 📅 年份范围：2020 ~ 2025
- 📊 季度：Q1, Q2, Q3, Q4

**完成时间**: 07:22

**数据来源**: Baostock 接口

**财务接口**:

- `query_profit_data()` - 盈利能力
- `query_operation_data()` - 营运能力
- `query_growth_data()` - 成长能力
- `query_balance_data()` - 偿债能力

**下一步**:

- [ ] 监控进程运行
- [ ] 处理可能的失败
- [ ] 完成后验证数据

---

## 🟡 第二阶段：重要任务（本周完成）

### 2.1 + 2.2 整合方案 - PDF 爬虫（方案 B） 🎯

**优先级**: 🔴 **高**（指挥官指定）

**状态**: ✅ 代码整合完成 (07:28)

**脚本位置**: `scripts/fetch_pdf_reports.py`

**说明**: 2.1 和 2.2 已整合到同一个脚本，支持两种模式

**使用方式**:

```bash
# 模式 1：只保存公告元数据（快速，推荐）- 方案 B 阶段 1
python3 fetch_pdf_reports.py --metadata-only 2020 2025

# 模式 2：元数据 + 下载 PDF（慢速）- 方案 B 阶段 2
python3 fetch_pdf_reports.py --download 2023 2025 2

# 默认：只保存元数据
python3 fetch_pdf_reports.py 2020 2025
```

**功能**:

- ✅ 巨潮资讯网公告搜索（AKShare）
- ✅ 定期报告筛选（年报/季报）
- ✅ MongoDB 元数据记录（方案 B 阶段 1）
- ⏳ PDF 下载（Playwright，方案 B 阶段 2）
- ✅ 断点续传（跳过已下载）
- ✅ SHA256 去重

**反爬策略**:

- 🎭 随机 User-Agent 轮换（4 种浏览器）
- 🕐 全局速率限制（0.5 请求/秒）
- 🔁 指数退避重试（最多 5 次）
- 🧵 并发控制（2-4 线程）
- ⏱️ 请求超时保护

**开源复用**:

- ✅ 复用 AKShare 查询接口（更稳定）
- ✅ 原生接口作为 fallback
- ✅ 自动检测 AKShare 可用性

**策略**: 先保存公告信息，PDF 下载以后再说

#### 阶段 1：保存公告元数据（✅ 已实现）

**目标**: 用 AKShare 获取所有公告信息，保存到 MongoDB

**功能**:

- ✅ 用 AKShare 查询所有股票的公告
- ✅ 提取公告元数据（标题、日期、链接、announcementId）
- ✅ 保存到 MongoDB `financial_reports_pdf` 集合
- ✅ 不下载 PDF 文件，只保存链接

**优点**:

- ✅ 无需浏览器，直接可用
- ✅ 快速完成数据收集
- ✅ 后续可以随时下载 PDF
- ✅ 不影响日线进程

**MongoDB 设计**:

```javascript
{
  code: "000001",
  name: "平安银行",
  report_type: "2023 年年报",
  year: 2023,
  quarter: 1,
  announcementId: "1219306493",
  orgId: "gssz0000001",
  announcementTitle: "2023 年年度报告",
  announcementTime: "2024-03-15",
  announcementUrl: "http://www.cninfo.com.cn/...",
  pdfUrl: "",  // 后续用 Playwright 获取
  pdfPath: "",  // 后续下载
  crawled_at: ISODate("2026-03-13...")
}
```

#### 阶段 2：PDF 下载（⏳ 以后实施）

**目标**: 用 Playwright 获取真实 PDF 链接并下载

**技术方案**:

```python
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page()
    page.goto(announcement_url)
    # 等待 PDF 加载
    page.wait_for_selector('embed[type="application/pdf"]')
    # 获取 PDF URL
    pdf_url = page.query_selector('embed').get_attribute('src')
    # 下载 PDF
    page.goto(pdf_url)
```

**优点**:

- ✅ 可以获取真实 PDF 链接
- ✅ 绕过 JavaScript 渲染
- ✅ 稳定可靠

**缺点**:

- ⚠️ 需要安装 Playwright（~300MB）
- ⚠️ 下载速度较慢
- ⚠️ 需要额外磁盘空间

**说明**: 等日线完成后，可以先执行阶段 1，阶段 2 以后有时间再实现

**技术要点**:

```python
# 巨潮网 API 示例
# http://www.cninfo.com.cn/new/commonUrl?url=disclosure/list/notice

# 需要处理:
# 1. 请求头模拟
# 2. 公告列表解析
# 3. PDF URL 提取
# 4. 文件下载与校验
```

**参考文档**: `docs/财报数据方案.md`

---

### 2.2 PDF 批量下载 📥

**状态**: ⏳ 待开始

**预计工作量**: 10-20 小时（可后台运行）

**存储方案**:

```
/data/financial_reports/
├── 000001/
│   ├── 2024_annual.pdf
│   ├── 2024_q1.pdf
│   └── ...
├── 000002/
└── ...
```

**数据量估算**:

- 总文件数：~150,000 份
- 总存储：~750 GB
- **建议**: 先下载最近 3 年（~300 GB）

**MongoDB 集合**: `financial_reports_pdf`

**字段设计**:

- `code`: 股票代码
- `report_type`: "2024 年年报"
- `pdf_path`: 本地路径
- `pdf_url`: 原始 URL
- `pdf_hash`: SHA256 去重
- `publish_date`: 披露日期

**下一步**:

- [ ] 完成爬虫开发
- [ ] 测试单只股票下载
- [ ] 批量执行（后台）
- [ ] 监控下载进度

---

## 🟢 第三阶段：优化任务（有空再做）

### 3.1 数据质量验证 ✅

**状态**: ⏳ 待开始

**工作内容**:

- [ ] 日线数据完整性检查
- [ ] 财务数据一致性验证
- [ ] PDF 文件可用性测试
- [ ] 生成质量报告

**验证脚本**:

```bash
# 检查缺失数据
python3 scripts/fetch_missing_data.py

# 验证数据完整性
python3 scripts/verify_data.py
```

---

### 3.2 索引优化 🔧

**状态**: ⏳ 待开始

**MongoDB 索引**:

**financial_indicators**:

```javascript
// 唯一索引
{code: 1, year: -1, quarter: 1}  // unique

// 查询优化
{code: 1}
{year: -1}
{report_type: 1}
```

**financial_reports_pdf**:

```javascript
// 唯一索引
{code: 1, report_type: 1}  // unique
{pdf_hash: 1}  // unique

// 查询优化
{code: 1}
{report_date: -1}
```

**执行脚本**: `scripts/create_financial_indexes.py`

---

### 3.3 数据分析功能 📊

**状态**: ⏳ 未来规划

**可能方向**:

- 财务指标对比
- 估值模型
- 行业分析
- 可视化展示

---

## 📅 时间表

| 时间       | 任务           | 里程碑             |
| ---------- | -------------- | ------------------ |
| **07:30**  | 日线数据完成   | 100% 入库 ✅       |
| **07:22**  | 财务指标完成   | 5337/5337 ✅       |
| **待实施** | PDF 元数据保存 | 方案 B 阶段 1 🔴   |
| **以后**   | PDF 下载       | Playwright 方案 🌐 |
| **明天**   | 数据验证       | 质量报告 📊        |

---

## 🔧 常用命令

### 检查进度

```bash
cd /data/projects/work/50-stock_quant/stocks_quotation_quant_backtest
./venv/bin/python scripts/check_progress.py
```

### 查看进程

```bash
ps aux | grep fetch
```

### 查看日志

```bash
tail -f /tmp/financial_restart.log
tail -f /tmp/financial_stable.log
```

### MongoDB 查询

```bash
# 连接 MongoDB
mongosh "mongodb://mongo_ptdYMX:mongo_ps83jE@localhost:27017/db_stocks"

# 查询记录数
db.daily_quotes.estimatedDocumentCount()
db.financial_indicators.estimatedDocumentCount()
```

---

## 📝 会议记录

### 2026-03-13 06:47 - 进度检查

- 发现日线进度 72.8%
- 财务进度 9.0%
- 设置 07:21 自动提醒

### 2026-03-13 06:54 - 任务扩展

- 确认 PDF 爬虫需求
- 查阅设计文档 `docs/财报数据方案.md`
- 确定三阶段实施计划

### 2026-03-13 07:00 - TODO 清单创建

- 创建详细任务清单
- 保存到 `docs/TODO_任务清单.md`
- 明确优先级和时间表

---

## 📞 联系人

| 角色       | 称呼          | 备注     |
| ---------- | ------------- | -------- |
| 项目负责人 | 龙虾指挥官    | 决策者   |
| 执行 AI    | 龙虾 41 号 🦞 | 任务执行 |

---

## 🚨 风险与问题

| 风险             | 影响         | 缓解措施           |
| ---------------- | ------------ | ------------------ |
| 网络不稳定       | 下载失败     | 断点续传、重试机制 |
| MongoDB 空间不足 | 入库失败     | 监控磁盘使用       |
| 巨潮网反爬       | PDF 下载失败 | 限速、模拟浏览器   |
| 数据质量问题     | 分析错误     | 完成后验证         |

---

**最后更新**: 2026-03-13 07:00
**下次更新**: 日线完成时（预计 07:30）

---

_🦞 龙虾 41 号 制作_

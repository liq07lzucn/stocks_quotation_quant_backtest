# 文件重组说明

## 📁 新的目录结构

```
stocks_quotation_quant_backtest/
├── src/                         # 源代码目录
│   ├── data_collection/          # 数据采集模块
│   │   ├── collectors/          # 各数据源采集器
│   │   │   ├── baostock.py     # Baostock数据采集
│   │   │   ├── easyquotation.py # EasyQuotation数据采集
│   │   │   └── tushare.py     # Tushare数据采集
│   │   └── processors/         # 数据处理器
│   ├── visualization/           # 可视化模块
│   │   └── plot_kline.py       # K线图生成
│   └── strategies/              # 量化策略模块
├── config/                      # 配置文件统一管理
│   ├── database/               # 数据库配置
│   ├── docker/                 # Docker配置
│   └── environment/           # 环境配置
├── data/                        # 数据文件目录
│   ├── raw/                    # 原始数据
│   ├── processed/              # 处理后数据
│   └── exports/               # 导出文件
├── docs/                        # 文档目录
│   ├── strategies/             # 策略文档
│   │   ├── RSI_expert_system.md
│   │   └── shenqijiuzhuan.md
│   ├── development/            # 开发文档
│   │   └── AGENTS.md
│   └── api/                    # API文档
├── examples/                    # 示例文件
│   ├── guizhoumaotai.csv
│   ├── guizhoumaotai.plk
│   └── kline.html
├── scripts/                     # 脚本文件
│   ├── build_run.sh
│   └── demo.sh
├── tests/                       # 测试文件
├── tools/                       # 工具文件
└── 根配置文件 (README.md, requirements.txt等)
```

## 🔄 **文件迁移记录**

### 原目录 → 新目录

| 原路径                                  | 新路径                                            | 说明                     |
| --------------------------------------- | ------------------------------------------------- | ------------------------ |
| `get_stocks_data/main_tushare.py`       | `src/data_collection/collectors/tushare.py`       | Tushare 数据采集器       |
| `get_stocks_data/main_easyquotation.py` | `src/data_collection/collectors/easyquotation.py` | EasyQuotation 数据采集器 |
| `get_stocks_data/main_baostock.py`      | `src/data_collection/collectors/baostock.py`      | Baostock 数据采集器      |
| `web_frontend/plot_kline.py`            | `src/visualization/plot_kline.py`                 | K 线图可视化             |
| `stk_data/*`                            | `data/raw/*`                                      | 原始数据文件             |
| `guizhoumaotai.*`                       | `examples/`                                       | 示例数据文件             |
| `kline.html`                            | `examples/`                                       | 示例图表文件             |
| `AGENTS.md`                             | `docs/development/`                               | 开发文档                 |
| `RSI_expert_system.md`                  | `docs/strategies/`                                | 策略文档                 |
| `shenqijiuzhuan.md`                     | `docs/strategies/`                                | 策略文档                 |
| `db/mongo/*`                            | `config/database/`                                | 数据库配置               |
| `docker/db/*`                           | `config/docker/`                                  | Docker 配置              |
| `build_run.sh`                          | `scripts/`                                        | 构建脚本                 |
| `demo.sh`                               | `scripts/`                                        | 演示脚本                 |
| `.env_sample`                           | `config/environment/.env.template`                | 环境配置模板             |

## 📋 **清理内容**

- 删除了空目录：`get_stocks_data/`, `web_frontend/`, `stk_data/`
- 删除了重复配置目录：`db/`, `docker/`
- 将示例文件移动到统一目录
- 将文档按功能分类整理

## 🎯 **重组目的**

1. **模块化**：按功能模块组织代码，便于维护
2. **统一配置**：所有配置文件集中管理
3. **数据分类**：数据文件按状态分类存储
4. **文档分类**：文档按用途分类整理
5. **便于扩展**：新增功能时目录结构清晰

## 🚀 **后续步骤**

1. 更新 README.md 中的目录说明
2. 调整导入路径
3. 更新运行脚本
4. 添加各模块的 **init**.py 文件
5. 创建模块间的接口文件

## 📝 **注意事项**

- 原有的运行方式可能需要调整路径
- 导入语句可能需要更新
- 环境变量配置路径可能需要调整
- CI/CD 脚本可能需要更新路径引用

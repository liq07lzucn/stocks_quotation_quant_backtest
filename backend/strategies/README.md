# 神奇九转策略 (TD Sequential)

基于汤姆·迪马克(Tom DeMark)的 TD 序列理论实现的趋势反转判断策略。

## 策略原理

### TD 买入结构

当收盘价连续 9 天低于 4 天前的收盘价时，形成买入信号（趋势可能反转向上）。

### TD 卖出结构

当收盘价连续 9 天高于 4 天前的收盘价时，形成卖出信号（趋势可能反转向下）。

### 核心逻辑

- **比较周期**: 默认 4 天
- **结构周期**: 默认 9 天
- **信号出现**: 第 9 根 K 线完成时

## 文件结构

```
backend/strategies/
├── __init__.py                  # 模块导出
├── td_sequential_strategy.py    # 核心策略实现
├── td_backtester.py             # 回测框架
├── td_strategy_examples.py      # 使用示例
└── td_visualization.py          # 可视化工具
```

## 快速开始

### 1. 基础分析

```python
import pandas as pd
from strategies import TDSequentialStrategy

# 准备数据
df = pd.DataFrame({
    'date': pd.date_range('2024-01-01', periods=30),
    'close': [100, 99, 98, ..., 110]
})

# 运行分析
strategy = TDSequentialStrategy()
result = strategy.analyze(df)

print(f"当前买入计数: {result['current_status']['buy_count']}")
print(f"当前卖出计数: {result['current_status']['sell_count']}")
```

### 2. 生成交易信号

```python
# 生成信号
signals = strategy.get_trade_signals(df)

for signal in signals:
    print(f"{signal.date}: {signal.description} @ {signal.price}")
```

### 3. 策略回测

```python
from strategies import TDSequentialBacktester

# 创建回测器
backtester = TDSequentialBacktester(
    initial_capital=100000,
    position_size=100,
    commission_rate=0.001
)

# 运行回测
result = backtester.run_backtest(df)

# 打印报告
print(backtester.generate_report(result))
```

### 4. 可视化

```python
from strategies.td_visualization import save_td_chart

# 生成带信号的K线图
save_td_chart(df, filename="td_chart.html", title="股票TD九转分析")
```

## 主要类和方法

### TDSequentialStrategy

核心策略类。

- `calculate_td_buy_setup(closes)`: 计算买入结构
- `calculate_td_sell_setup(closes)`: 计算卖出结构
- `generate_signals(df)`: 生成信号 DataFrame
- `get_trade_signals(df)`: 获取交易信号列表
- `analyze(df)`: 全面分析

### TDSequentialBacktester

回测器类。

- `run_backtest(df)`: 运行回测
- `generate_report(result)`: 生成回测报告

## 参数配置

### 策略参数

- `setup_period`: TD 结构周期（默认 9）
- `comparison_period`: 比较周期（默认 4）

### 回测参数

- `initial_capital`: 初始资金（默认 100000）
- `position_size`: 每次交易手数（默认 100）
- `commission_rate`: 手续费率（默认 0.001）
- `stop_loss_pct`: 止损百分比（可选）
- `take_profit_pct`: 止盈百分比（可选）

## 运行示例

```bash
# 运行策略示例
python backend/strategies/td_strategy_examples.py

# 运行可视化示例
python backend/strategies/td_visualization.py

# 运行策略主文件
python backend/strategies/td_sequential_strategy.py
```

## 注意事项

1. 策略信号仅供参考，不构成投资建议
2. 建议结合其他技术指标一起使用
3. 不同市场和品种可能需要调整参数
4. 回测结果基于历史数据，不代表未来表现

## 参考资料

- Tom DeMark, "The New Science of Technical Analysis"
- TD Sequential Indicator Documentation

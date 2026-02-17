"""神奇五线谱策略使用示例

演示如何使用五线谱策略进行分析和回测。
"""
import numpy as np
import pandas as pd

from .magic_five_lines_backtester import MagicFiveLinesBacktester
from .magic_five_lines_backtester import run_five_lines_backtest
from .magic_five_lines_strategy import calculate_five_lines_signals
from .magic_five_lines_strategy import MagicFiveLinesStrategy


def example_basic_analysis():
    """基础分析示例"""
    print("\n示例1: 五线谱基础分析")
    print("=" * 60)

    # 创建示例数据
    dates = pd.date_range("2024-01-01", periods=80)
    prices = []
    base = 100

    for i in range(80):
        if i < 30:
            base += 1.0 + np.random.randn() * 0.3
        elif i < 45:
            base += np.random.randn() * 0.5
        else:
            base -= 0.8 + np.random.randn() * 0.3
        prices.append(base)

    df = pd.DataFrame({"date": dates, "close": prices})

    strategy = MagicFiveLinesStrategy()
    result = strategy.analyze(df)

    print(f"当前价格: {result['current_status']['price']:.2f}")
    print(f"MA5: {result['current_status']['ma_values']['ma5']:.2f}")
    print(f"MA10: {result['current_status']['ma_values']['ma10']:.2f}")
    print(f"MA20: {result['current_status']['ma_values']['ma20']:.2f}")
    print(f"MA30: {result['current_status']['ma_values']['ma30']:.2f}")
    print(f"MA60: {result['current_status']['ma_values']['ma60']:.2f}")
    print(f"多头排列: {result['current_status']['is_bullish_arrangement']}")
    print(f"空头排列: {result['current_status']['is_bearish_arrangement']}")
    print(f"均线发散度: {result['current_status']['ma_spread']:.4f}")
    print(f"\n总信号数: {result['summary']['total_signals']}")
    print(f"金叉信号: {result['summary']['golden_cross_signals']}")
    print(f"死叉信号: {result['summary']['death_cross_signals']}")

    if result["trade_signals"]:
        print("\n最近交易信号:")
        for signal in result["trade_signals"][-3:]:
            print(
                f"  {signal['date']}: {signal['description']} @ {signal['price']:.2f}"
            )


def example_arrangement_detection():
    """排列检测示例"""
    print("\n\n示例2: 多头排列与空头排列检测")
    print("=" * 60)

    # 创建明显的多头排列数据
    dates = pd.date_range("2024-01-01", periods=60)
    prices_bullish = []
    base = 100
    for i in range(60):
        base += 0.8 + np.random.randn() * 0.2
        prices_bullish.append(base)

    df_bullish = pd.DataFrame({"date": dates, "close": prices_bullish})
    strategy = MagicFiveLinesStrategy()
    df_calc = strategy.calculate_moving_averages(df_bullish)
    df_calc = strategy.detect_arrangement(df_calc)

    bullish_count = df_calc["bullish_arrangement"].sum()
    print(f"上涨行情中多头排列出现次数: {bullish_count}")

    # 创建明显的空头排列数据
    prices_bearish = []
    base = 150
    for i in range(60):
        base -= 0.7 + np.random.randn() * 0.2
        prices_bearish.append(base)

    df_bearish = pd.DataFrame({"date": dates, "close": prices_bearish})
    df_calc = strategy.calculate_moving_averages(df_bearish)
    df_calc = strategy.detect_arrangement(df_calc)

    bearish_count = df_calc["bearish_arrangement"].sum()
    print(f"下跌行情中空头排列出现次数: {bearish_count}")


def example_backtest():
    """回测示例"""
    print("\n\n示例3: 五线谱策略回测")
    print("=" * 60)

    np.random.seed(123)
    dates = pd.date_range("2024-01-01", periods=200)
    trend = np.sin(np.linspace(0, 6 * np.pi, 200)) * 15
    prices = 100 + np.cumsum(trend * 0.05 + np.random.randn(200) * 0.4)

    df = pd.DataFrame(
        {
            "date": dates,
            "close": prices,
            "open": prices * (1 + np.random.randn(200) * 0.002),
            "high": prices * (1 + abs(np.random.randn(200)) * 0.015),
            "low": prices * (1 - abs(np.random.randn(200)) * 0.015),
        }
    )

    result = run_five_lines_backtest(
        df,
        initial_capital=100000.0,
        position_size=100,
        commission_rate=0.001,
        stop_loss_pct=0.05,
        take_profit_pct=0.10,
    )

    print(f"初始资金: {result.initial_capital:,.2f}")
    print(f"最终资金: {result.final_capital:,.2f}")
    print(f"总收益率: {result.total_return_pct:.2f}%")
    print(f"总交易次数: {result.total_trades}")
    print(f"胜率: {result.win_rate:.2f}%")
    print(f"最大回撤率: {result.max_drawdown_pct:.2f}%")


def example_ma_spread_analysis():
    """均线发散分析示例"""
    print("\n\n示例4: 均线发散程度分析")
    print("=" * 60)

    dates = pd.date_range("2024-01-01", periods=100)
    prices = []
    base = 100

    for i in range(100):
        if i < 25:
            base += 0.5 + np.random.randn() * 0.3
        elif i < 50:
            base += np.random.randn() * 0.2
        elif i < 75:
            base -= 0.6 + np.random.randn() * 0.3
        else:
            base += np.random.randn() * 0.2
        prices.append(base)

    df = pd.DataFrame({"date": dates, "close": prices})
    strategy = MagicFiveLinesStrategy()
    df_calc = strategy.calculate_moving_averages(df)
    df_calc = strategy.calculate_ma_spread(df_calc)

    avg_spread = df_calc["ma_spread"].mean()
    max_spread = df_calc["ma_spread"].max()
    min_spread = df_calc["ma_spread"].min()

    print(f"均线平均发散度: {avg_spread:.4f}")
    print(f"最大发散度: {max_spread:.4f}")
    print(f"最小发散度: {min_spread:.4f}")
    print("\n说明: 发散度越大，趋势越明确；发散度越小，均线越粘合")


def example_dataframe_processing():
    """DataFrame处理示例"""
    print("\n\n示例5: 便捷函数使用")
    print("=" * 60)

    df = pd.DataFrame(
        {
            "date": pd.date_range("2024-01-01", periods=70),
            "close": [
                100 + np.sin(i / 8) * 15 + np.random.randn() * 2 for i in range(70)
            ],
        }
    )

    df_result = calculate_five_lines_signals(df)

    print("DataFrame结果（前10行）:")
    display_cols = [
        "date",
        "close",
        "ma5",
        "ma10",
        "five_lines_signal",
        "five_lines_signal_type",
    ]
    print(df_result[display_cols].head(10).to_string(index=False))

    buy_signals = df_result[df_result["five_lines_signal"] == "buy"].shape[0]
    sell_signals = df_result[df_result["five_lines_signal"] == "sell"].shape[0]

    print("\n信号统计:")
    print(f"  买入信号: {buy_signals}")
    print(f"  卖出信号: {sell_signals}")


if __name__ == "__main__":
    example_basic_analysis()
    example_arrangement_detection()
    example_backtest()
    example_ma_spread_analysis()
    example_dataframe_processing()

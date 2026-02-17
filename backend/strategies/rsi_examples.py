"""RSI 专家系统使用示例

演示如何使用RSI专家系统进行分析和回测。
"""
import numpy as np
import pandas as pd

from .rsi_backtester import RSIExpertBacktester
from .rsi_backtester import run_rsi_backtest
from .rsi_expert_strategy import calculate_rsi_signals
from .rsi_expert_strategy import RSIExpertStrategy


def example_basic_analysis():
    """基础分析示例"""
    print("\n示例1: RSI基础分析")
    print("=" * 60)

    # 创建示例数据 - 模拟震荡走势
    dates = pd.date_range("2024-01-01", periods=60)
    prices = []
    base = 100

    for i in range(60):
        if i < 20:
            # 下跌阶段
            base -= 1.5 + np.random.randn() * 0.5
        elif i < 40:
            # 上涨阶段
            base += 1.5 + np.random.randn() * 0.5
        else:
            # 震荡阶段
            base += np.random.randn() * 0.8
        prices.append(base)

    df = pd.DataFrame({"date": dates, "close": prices})

    # 运行策略分析
    strategy = RSIExpertStrategy()
    result = strategy.analyze(df)

    print(f"当前价格: {result['current_status']['price']:.2f}")
    print(f"短期RSI(6): {result['current_status']['rsi_short']:.2f}")
    print(f"中期RSI(12): {result['current_status']['rsi_medium']:.2f}")
    print(f"长期RSI(24): {result['current_status']['rsi_long']:.2f}")
    print(f"市场状态: {result['current_status']['market_status']}")
    print(f"超买区域: {result['current_status']['in_overbought']}")
    print(f"超卖区域: {result['current_status']['in_oversold']}")
    print(f"\n总信号数: {result['summary']['total_signals']}")
    print(f"超卖反弹信号: {result['summary']['oversold_signals']}")
    print(f"超买反转信号: {result['summary']['overbought_signals']}")
    print(f"金叉信号: {result['summary']['golden_cross_signals']}")
    print(f"死叉信号: {result['summary']['death_cross_signals']}")

    if result["trade_signals"]:
        print("\n最近交易信号:")
        for signal in result["trade_signals"][-3:]:
            print(
                f"  {signal['date']}: {signal['description']} @ {signal['price']:.2f} (RSI: {signal['rsi_value']:.1f})"
            )


def example_divergence_detection():
    """背离检测示例"""
    print("\n\n示例2: RSI背离检测")
    print("=" * 60)

    # 创建包含背离的价格数据
    dates = pd.date_range("2024-01-01", periods=50)

    # 顶背离: 价格创新高但RSI未创新高
    prices_top = []
    base = 100

    for i in range(50):
        if i < 15:
            base += 1.2
        elif i < 25:
            base += 0.8  # 价格上涨放缓
        elif i < 35:
            base -= 1.0
        else:
            base += np.random.randn() * 0.5
        prices_top.append(base)

    df_top = pd.DataFrame({"date": dates, "close": prices_top})

    strategy = RSIExpertStrategy()
    _, bearish_div = strategy.detect_divergence(strategy.calculate_all_rsi(df_top))

    print(f"检测到顶背离数量: {len(bearish_div)}")
    for div in bearish_div[:2]:
        print(
            f"  顶背离: 价格从 {div.price_start:.2f} 到 {div.price_end:.2f}, "
            f"RSI从 {div.rsi_start:.1f} 到 {div.rsi_end:.1f}"
        )

    # 底背离: 价格创新低但RSI未创新低
    prices_bottom = []
    base = 100

    for i in range(50):
        if i < 15:
            base -= 1.2
        elif i < 25:
            base -= 0.8  # 价格下跌放缓
        elif i < 35:
            base += 1.0
        else:
            base += np.random.randn() * 0.5
        prices_bottom.append(base)

    df_bottom = pd.DataFrame({"date": dates, "close": prices_bottom})

    bullish_div, _ = strategy.detect_divergence(strategy.calculate_all_rsi(df_bottom))

    print(f"\n检测到底背离数量: {len(bullish_div)}")
    for div in bullish_div[:2]:
        print(
            f"  底背离: 价格从 {div.price_start:.2f} 到 {div.price_end:.2f}, "
            f"RSI从 {div.rsi_start:.1f} 到 {div.rsi_end:.1f}"
        )


def example_backtest():
    """回测示例"""
    print("\n\n示例3: RSI策略回测")
    print("=" * 60)

    # 创建示例价格数据
    np.random.seed(123)
    dates = pd.date_range("2024-01-01", periods=200)

    # 生成震荡走势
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

    # 运行回测
    result = run_rsi_backtest(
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
    print(f"盈亏比: {result.profit_factor:.2f}")
    print(f"最大回撤率: {result.max_drawdown_pct:.2f}%")

    if result.trades:
        print("\n最近3笔交易:")
        for trade in result.trades[-3:]:
            status = "盈利" if trade.pnl > 0 else "亏损"
            print(
                f"  {trade.entry_date} -> {trade.exit_date}: "
                f"{status} {trade.pnl:,.2f} ({trade.exit_reason})"
            )


def example_multi_timeframe():
    """多周期RSI分析示例"""
    print("\n\n示例4: 多周期RSI分析")
    print("=" * 60)

    # 创建数据
    dates = pd.date_range("2024-01-01", periods=80)
    np.random.seed(42)

    # 模拟趋势行情
    prices = []
    base = 100
    for i in range(80):
        if i < 30:
            base += 0.8 + np.random.randn() * 0.3
        elif i < 50:
            base -= 0.8 + np.random.randn() * 0.3
        else:
            base += np.random.randn() * 0.5
        prices.append(base)

    df = pd.DataFrame({"date": dates, "close": prices})

    # 使用不同参数的策略
    strategy_short = RSIExpertStrategy(short_period=6, medium_period=12, long_period=24)
    strategy_standard = RSIExpertStrategy(
        short_period=14, medium_period=21, long_period=28
    )

    result_short = strategy_short.analyze(df)
    result_standard = strategy_standard.analyze(df)

    print("短周期策略 (6/12/24):")
    print(f"  信号数: {result_short['summary']['total_signals']}")
    print(f"  当前RSI: {result_short['current_status']['rsi_short']:.2f}")

    print("\n标准周期策略 (14/21/28):")
    print(f"  信号数: {result_standard['summary']['total_signals']}")
    print(f"  当前RSI: {result_standard['current_status']['rsi_short']:.2f}")

    print("\n说明: 短周期更敏感，信号更多；长周期更稳定，信号更少")


def example_dataframe_processing():
    """DataFrame处理示例"""
    print("\n\n示例5: 便捷函数使用")
    print("=" * 60)

    # 创建示例数据
    df = pd.DataFrame(
        {
            "date": pd.date_range("2024-01-01", periods=50),
            "close": [
                100 + np.sin(i / 5) * 10 + np.random.randn() * 2 for i in range(50)
            ],
        }
    )

    # 使用便捷函数直接计算RSI信号
    df_result = calculate_rsi_signals(df)

    print("DataFrame结果（前10行）:")
    print(
        df_result[["date", "close", "rsi_short", "rsi_signal", "rsi_signal_type"]]
        .head(10)
        .to_string(index=False)
    )

    # 统计信号
    buy_signals = df_result[df_result["rsi_signal"] == "buy"].shape[0]
    sell_signals = df_result[df_result["rsi_signal"] == "sell"].shape[0]

    print("\n信号统计:")
    print(f"  买入信号: {buy_signals}")
    print(f"  卖出信号: {sell_signals}")

    if df_result["rsi_signal"].notna().any():
        print("\n检测到的交易信号:")
        signals_df = df_result[df_result["rsi_signal"].notna()]
        for _, row in signals_df.iterrows():
            print(
                f"  {row['date']}: {row['rsi_signal']} ({row['rsi_signal_type']}) "
                f"RSI={row['rsi_short']:.1f}"
            )


if __name__ == "__main__":
    # 运行所有示例
    example_basic_analysis()
    example_divergence_detection()
    example_backtest()
    example_multi_timeframe()
    example_dataframe_processing()

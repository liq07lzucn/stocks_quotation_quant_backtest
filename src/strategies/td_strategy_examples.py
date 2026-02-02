"""神奇九转策略使用示例

演示如何使用TD Sequential策略进行分析和回测。
"""
import pandas as pd

from .td_backtester import run_td_backtest
from .td_backtester import TDSequentialBacktester
from .td_sequential_strategy import calculate_td_scores
from .td_sequential_strategy import TDSequentialStrategy


def example_basic_analysis():
    """基础分析示例"""
    print("示例1: 基础分析")
    print("=" * 60)

    # 创建示例数据
    data = {
        "date": pd.date_range("2024-01-01", periods=30),
        "close": [
            100,
            99,
            98,
            97,
            96,  # 下跌5天
            95,
            94,
            93,
            92,
            91,  # 继续下跌，形成买入结构
            90,
            91,
            92,
            93,
            94,  # 上涨5天
            95,
            96,
            97,
            98,
            99,  # 继续上涨，形成卖出结构
            100,
            101,
            102,
            103,
            104,
            103,
            102,
            101,
            100,
            99,
        ],
    }
    df = pd.DataFrame(data)

    # 运行策略分析
    strategy = TDSequentialStrategy()
    result = strategy.analyze(df)

    print(f"当前买入计数: {result['current_status']['buy_count']}")
    print(f"当前卖出计数: {result['current_status']['sell_count']}")
    print(f"历史买入信号数: {result['summary']['completed_buy_signals']}")
    print(f"历史卖出信号数: {result['summary']['completed_sell_signals']}")

    if result["trade_signals"]:
        print("\n交易信号:")
        for signal in result["trade_signals"]:
            print(
                f"  {signal['date']}: {signal['description']} @ {signal['price']:.2f}"
            )


def example_backtest():
    """回测示例"""
    print("\n\n示例2: 策略回测")
    print("=" * 60)

    # 创建示例价格数据（模拟真实股票走势）
    import numpy as np

    np.random.seed(123)
    dates = pd.date_range("2024-01-01", periods=200, freq="D")

    # 生成带有趋势的价格数据
    trend = np.sin(np.linspace(0, 6 * np.pi, 200)) * 15
    noise = np.random.randn(200) * 3
    prices = 100 + np.cumsum(trend * 0.05 + noise * 0.3)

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
    result = run_td_backtest(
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


def example_with_real_data_pattern():
    """使用模拟真实模式的示例"""
    print("\n\n示例3: 模拟真实K线模式")
    print("=" * 60)

    # 模拟一个典型的神奇九转场景
    # 价格下跌后出现买入信号，然后反转上涨
    data = {
        "date": pd.date_range("2024-01-01", periods=50),
        "close": [
            # 初始价格
            100,
            101,
            102,
            101,
            100,
            # 开始下跌，触发买入结构计数
            99,
            98,
            97,
            96,
            95,  # 计数1-5
            94,
            93,
            92,
            91,
            90,  # 计数6-9（第9天出现买入信号）
            # 买入信号后出现反弹
            91,
            92,
            93,
            94,
            95,
            96,
            97,
            98,
            99,
            100,
            # 继续上涨，触发卖出结构计数
            101,
            102,
            103,
            104,
            105,  # 计数1-5
            106,
            107,
            108,
            109,
            110,  # 计数6-9（第9天出现卖出信号）
            # 卖出信号后回调
            109,
            108,
            107,
            106,
            105,
            104,
            103,
            102,
            101,
            100,
        ],
    }
    df = pd.DataFrame(data)

    # 分析
    strategy = TDSequentialStrategy()
    analysis = strategy.analyze(df)

    print("交易信号列表:")
    for signal in analysis["trade_signals"]:
        print(f"  [{signal['date']}] {signal['description']}")
        print(f"    价格: {signal['price']:.2f}, 强度: {signal['strength']}")

    # 回测
    backtester = TDSequentialBacktester(initial_capital=50000)
    result = backtester.run_backtest(df)

    print("\n回测结果:")
    print(f"  交易次数: {result.total_trades}")
    print(f"  盈利次数: {result.winning_trades}")
    print(f"  亏损次数: {result.losing_trades}")
    print(f"  最终盈亏: {result.total_return:,.2f}")


def example_dataframe_processing():
    """DataFrame处理示例"""
    print("\n\n示例4: 便捷函数使用")
    print("=" * 60)

    # 创建示例数据
    df = pd.DataFrame(
        {
            "date": pd.date_range("2024-01-01", periods=20),
            "close": [
                100,
                99,
                98,
                97,
                96,
                95,
                94,
                93,
                92,
                91,
                92,
                93,
                94,
                95,
                96,
                97,
                98,
                99,
                100,
                101,
            ],
        }
    )

    # 使用便捷函数直接计算TD分数
    df_result = calculate_td_scores(df)

    print("DataFrame结果（前10行）:")
    print(
        df_result[["date", "close", "td_buy_count", "td_sell_count", "td_signal"]].head(
            10
        )
    )

    if df_result["td_signal"].notna().any():
        print("\n检测到的交易信号:")
        signals_df = df_result[df_result["td_signal"].notna()]
        for _, row in signals_df.iterrows():
            print(
                f"  {row['date']}: {row['td_signal']}信号 (强度: {row['td_strength']})"
            )


if __name__ == "__main__":
    # 运行所有示例
    example_basic_analysis()
    example_backtest()
    example_with_real_data_pattern()
    example_dataframe_processing()

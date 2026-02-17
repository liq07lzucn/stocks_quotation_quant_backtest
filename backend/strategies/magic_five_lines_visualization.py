"""神奇五线谱策略可视化工具

提供在图表上标记五线谱信号的功能。
"""
import pandas as pd
from pyecharts import options as opts
from pyecharts.charts import Kline
from pyecharts.charts import Line
from pyecharts.charts import Overlap

from .magic_five_lines_strategy import MagicFiveLinesStrategy


def create_five_lines_chart(
    df: pd.DataFrame,
    title: str = "神奇五线谱策略",
    width: str = "1200px",
    height: str = "800px",
) -> Overlap:
    """创建带五线谱信号的K线图

    Args:
        df: 包含date, open, close, high, low的DataFrame
        title: 图表标题
        width: 图表宽度
        height: 图表高度

    Returns:
        组合图表对象
    """
    strategy = MagicFiveLinesStrategy()
    df = strategy.generate_signals(df)

    # 准备K线数据
    kline_data = []
    dates = []
    for i in range(len(df)):
        row = df.iloc[i]
        kline_data.append(
            [
                float(row["open"]),
                float(row["close"]),
                float(row["low"]),
                float(row["high"]),
            ]
        )
        dates.append(str(row["date"]))

    # 创建K线图
    kline = (
        Kline(init_opts=opts.InitOpts(width=width, height=height))
        .add_xaxis(dates)
        .add_yaxis(
            "K线",
            kline_data,
            itemstyle_opts=opts.ItemStyleOpts(
                color="#ef232a",
                color0="#14b143",
                border_color="#ef232a",
                border_color0="#14b143",
            ),
        )
        .set_global_opts(
            title_opts=opts.TitleOpts(title=title, pos_left="center"),
            xaxis_opts=opts.AxisOpts(is_scale=True),
            yaxis_opts=opts.AxisOpts(
                is_scale=True, splitarea_opts=opts.SplitAreaOpts(is_show=True)
            ),
            datazoom_opts=[opts.DataZoomOpts(type_="inside"), opts.DataZoomOpts()],
            tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="cross"),
            legend_opts=opts.LegendOpts(pos_top="30px"),
        )
    )

    # 创建买入/卖出信号标记
    buy_signals = []
    sell_signals = []
    for i in range(len(df)):
        signal = df.iloc[i]["five_lines_signal"]
        if signal == "buy":
            buy_signals.append([dates[i], float(df.iloc[i]["low"]) * 0.98])
        elif signal == "sell":
            sell_signals.append([dates[i], float(df.iloc[i]["high"]) * 1.02])

    # 合并图表
    overlap = Overlap()
    overlap.add(kline)

    # 添加买入信号
    if buy_signals:
        buy_scatter = (
            Line()
            .add_xaxis(dates)
            .add_yaxis(
                "买入信号",
                [next((s[1] for s in buy_signals if s[0] == d), None) for d in dates],
                label_opts=opts.LabelOpts(
                    is_show=True,
                    position="bottom",
                    color="red",
                    font_size=14,
                    formatter="买入",
                ),
                linestyle_opts=opts.LineStyleOpts(width=0),
                symbol="triangle",
                symbol_size=15,
                itemstyle_opts=opts.ItemStyleOpts(color="red"),
            )
        )
        overlap.add(buy_scatter)

    # 添加卖出信号
    if sell_signals:
        sell_scatter = (
            Line()
            .add_xaxis(dates)
            .add_yaxis(
                "卖出信号",
                [next((s[1] for s in sell_signals if s[0] == d), None) for d in dates],
                label_opts=opts.LabelOpts(
                    is_show=True,
                    position="top",
                    color="green",
                    font_size=14,
                    formatter="卖出",
                ),
                linestyle_opts=opts.LineStyleOpts(width=0),
                symbol="triangle",
                symbol_size=15,
                itemstyle_opts=opts.ItemStyleOpts(color="green"),
            )
        )
        overlap.add(sell_scatter)

    # 添加五条均线
    colors = ["#0000FF", "#00FF00", "#FF0000", "#FF00FF", "#FFFF00"]
    ma_names = ["ma5", "ma10", "ma20", "ma30", "ma60"]
    ma_periods = [5, 10, 20, 30, 60]

    for i, (ma_name, period, color) in enumerate(zip(ma_names, ma_periods, colors)):
        ma_values = df[ma_name].tolist()
        if not all(pd.isna(v) for v in ma_values):
            ma_line = (
                Line()
                .add_xaxis(dates)
                .add_yaxis(
                    f"MA{period}",
                    [float(v) if not pd.isna(v) else None for v in ma_values],
                    is_smooth=True,
                    linestyle_opts=opts.LineStyleOpts(width=2, color=color),
                    label_opts=opts.LabelOpts(is_show=False),
                    symbol="none",
                )
            )
            overlap.add(ma_line)

    return overlap


def save_five_lines_chart(
    df: pd.DataFrame,
    filename: str = "magic_five_lines_chart.html",
    title: str = "神奇五线谱分析",
) -> None:
    """保存五线谱图表到HTML文件

    Args:
        df: 价格数据DataFrame
        filename: 保存文件名
        title: 图表标题
    """
    chart = create_five_lines_chart(df, title)
    chart.render(filename)
    print(f"五线谱图表已保存到: {filename}")


if __name__ == "__main__":
    import numpy as np

    np.random.seed(42)
    dates = pd.date_range("2024-01-01", periods=100)

    trend = np.sin(np.linspace(0, 4 * np.pi, 100)) * 15
    prices = 100 + np.cumsum(trend * 0.1 + np.random.randn(100) * 0.5)

    sample_df = pd.DataFrame(
        {
            "date": dates,
            "open": [p + np.random.randn() * 0.3 for p in prices],
            "close": prices,
            "high": [p + abs(np.random.randn()) * 0.8 for p in prices],
            "low": [p - abs(np.random.randn()) * 0.8 for p in prices],
        }
    )

    save_five_lines_chart(sample_df, "five_lines_example.html", "神奇五线谱示例")

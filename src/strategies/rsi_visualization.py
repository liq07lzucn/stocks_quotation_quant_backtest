"""RSI 专家系统可视化工具

提供在图表上标记RSI信号的功能。
"""
import pandas as pd
from pyecharts import options as opts
from pyecharts.charts import Kline
from pyecharts.charts import Line
from pyecharts.charts import Overlap

from .rsi_expert_strategy import RSIExpertStrategy


def create_rsi_chart(
    df: pd.DataFrame,
    title: str = "RSI专家系统",
    width: str = "1200px",
    height: str = "800px",
    show_rsi_panel: bool = True,
) -> Overlap:
    """创建带RSI信号的K线图

    Args:
        df: 包含date, open, close, high, low的DataFrame
        title: 图表标题
        width: 图表宽度
        height: 图表高度
        show_rsi_panel: 是否显示RSI子图

    Returns:
        组合图表对象
    """
    strategy = RSIExpertStrategy()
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
                color="#ef232a",  # 涨-红色
                color0="#14b143",  # 跌-绿色
                border_color="#ef232a",
                border_color0="#14b143",
            ),
        )
        .set_global_opts(
            title_opts=opts.TitleOpts(title=title, pos_left="center"),
            xaxis_opts=opts.AxisOpts(
                is_scale=True,
                axislabel_opts=opts.LabelOpts(is_show=False),  # 隐藏X轴标签，避免重叠
            ),
            yaxis_opts=opts.AxisOpts(
                is_scale=True,
                splitarea_opts=opts.SplitAreaOpts(is_show=True),
                position="left",
            ),
            datazoom_opts=[
                opts.DataZoomOpts(type_="inside", xaxis_index=[0, 1]),
                opts.DataZoomOpts(xaxis_index=[0, 1]),
            ],
            tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="cross"),
            legend_opts=opts.LegendOpts(pos_top="30px"),
        )
    )

    # 创建买入信号标记
    buy_signals = []
    sell_signals = []
    for i in range(len(df)):
        signal = df.iloc[i]["rsi_signal"]
        if signal == "buy":
            buy_signals.append([dates[i], float(df.iloc[i]["low"]) * 0.98])
        elif signal == "sell":
            sell_signals.append([dates[i], float(df.iloc[i]["high"]) * 1.02])

    # 合并图表
    overlap = Overlap()
    overlap.add(kline)

    # 添加买入信号标记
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

    # 添加卖出信号标记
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

    # 添加RSI指标线（在主图下方）
    if show_rsi_panel:
        rsi_line = (
            Line()
            .add_xaxis(dates)
            .add_yaxis(
                f"RSI({strategy.short_period})",
                [
                    float(v) if not pd.isna(v) else None
                    for v in df["rsi_short"].tolist()
                ],
                yaxis_index=1,
                is_smooth=True,
                linestyle_opts=opts.LineStyleOpts(width=2, color="#ff6b6b"),
                label_opts=opts.LabelOpts(is_show=False),
            )
            .add_yaxis(
                f"RSI({strategy.medium_period})",
                [
                    float(v) if not pd.isna(v) else None
                    for v in df["rsi_medium"].tolist()
                ],
                yaxis_index=1,
                is_smooth=True,
                linestyle_opts=opts.LineStyleOpts(width=2, color="#4ecdc4"),
                label_opts=opts.LabelOpts(is_show=False),
            )
            .add_yaxis(
                f"RSI({strategy.long_period})",
                [float(v) if not pd.isna(v) else None for v in df["rsi_long"].tolist()],
                yaxis_index=1,
                is_smooth=True,
                linestyle_opts=opts.LineStyleOpts(width=2, color="#45b7d1"),
                label_opts=opts.LabelOpts(is_show=False),
            )
            .set_global_opts(
                yaxis_opts=opts.AxisOpts(
                    name="RSI",
                    min_=0,
                    max_=100,
                    position="right",
                    axisline_opts=opts.AxisLineOpts(is_show=True),
                    axistick_opts=opts.AxisTickOpts(is_show=True),
                    splitline_opts=opts.SplitLineOpts(is_show=True),
                ),
                legend_opts=opts.LegendOpts(pos_top="60%"),
            )
        )

        # 添加超买超卖参考线
        for threshold, color, label in [
            (70, "#ff0000", "超买线"),
            (30, "#00ff00", "超卖线"),
        ]:
            rsi_line.add_yaxis(
                label,
                [threshold] * len(dates),
                yaxis_index=1,
                linestyle_opts=opts.LineStyleOpts(width=1, color=color, type_="dashed"),
                label_opts=opts.LabelOpts(is_show=False),
                symbol="none",
            )

        overlap.add(rsi_line, yaxis_index=1)

    return overlap


def save_rsi_chart(
    df: pd.DataFrame,
    filename: str = "rsi_expert_chart.html",
    title: str = "RSI专家系统分析",
) -> None:
    """保存RSI策略图表到HTML文件

    Args:
        df: 价格数据DataFrame
        filename: 保存文件名
        title: 图表标题
    """
    chart = create_rsi_chart(df, title)
    chart.render(filename)
    print(f"RSI图表已保存到: {filename}")


def plot_rsi_analysis(df: pd.DataFrame, show_rsi_panel: bool = True) -> None:
    """绘制RSI分析图表（便捷函数）

    Args:
        df: 价格数据DataFrame
        show_rsi_panel: 是否显示RSI子图
    """
    chart = create_rsi_chart(df, show_rsi_panel=show_rsi_panel)
    chart.render("rsi_analysis_chart.html")
    print("RSI分析图表已生成: rsi_analysis_chart.html")


if __name__ == "__main__":
    # 示例用法
    import numpy as np

    # 创建示例数据
    np.random.seed(42)
    dates = pd.date_range("2024-01-01", periods=100)

    # 生成带有趋势的价格序列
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

    # 生成图表
    save_rsi_chart(sample_df, "rsi_example.html", "RSI专家系统示例")

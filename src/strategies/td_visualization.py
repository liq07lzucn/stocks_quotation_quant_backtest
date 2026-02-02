"""神奇九转策略可视化工具

提供在K线图上标记TD Sequential信号的功能。
"""
import pandas as pd
from pyecharts import options as opts
from pyecharts.charts import Kline
from pyecharts.charts import Line

from .td_sequential_strategy import TDSequentialStrategy


def create_td_kline_chart(
    df: pd.DataFrame,
    title: str = "神奇九转策略",
    width: str = "1200px",
    height: str = "600px",
):
    """创建带TD九转信号的K线图

    Args:
        df: 包含date, open, close, high, low的DataFrame
        title: 图表标题
        width: 图表宽度
        height: 图表高度

    Returns:
        Kline图表对象
    """
    strategy = TDSequentialStrategy()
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
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(is_scale=True),
            yaxis_opts=opts.AxisOpts(
                is_scale=True, splitarea_opts=opts.SplitAreaOpts(is_show=True)
            ),
            datazoom_opts=[
                opts.DataZoomOpts(type_="inside"),
                opts.DataZoomOpts(),
            ],
            tooltip_opts=opts.TooltipOpts(trigger="axis", axis_pointer_type="cross"),
        )
    )

    return kline


def save_td_chart(
    df: pd.DataFrame,
    filename: str = "td_sequential_chart.html",
    title: str = "神奇九转策略",
) -> None:
    """保存TD九转策略图表到HTML文件

    Args:
        df: 价格数据DataFrame
        filename: 保存文件名
        title: 图表标题
    """
    chart = create_td_kline_chart(df, title)
    chart.render(filename)
    print(f"图表已保存到: {filename}")


def plot_td_analysis(df: pd.DataFrame) -> None:
    """绘制TD九转分析图表（便捷函数）

    Args:
        df: 价格数据DataFrame
    """
    chart = create_td_kline_chart(df)
    chart.render("td_analysis_chart.html")
    print("分析图表已生成: td_analysis_chart.html")


if __name__ == "__main__":
    # 示例用法
    import numpy as np

    # 创建示例数据
    np.random.seed(42)
    dates = pd.date_range("2024-01-01", periods=50)

    # 模拟一个包含完整TD结构的价格序列
    base_price = 100
    prices = []
    for i in range(50):
        if i < 20:
            prices.append(base_price - i * 0.5 + np.random.randn() * 0.3)
        elif i < 30:
            prices.append(prices[-1] + 0.8 + np.random.randn() * 0.3)
        else:
            prices.append(prices[-1] + np.random.randn() * 0.5)

    sample_df = pd.DataFrame(
        {
            "date": dates,
            "open": [p + np.random.randn() * 0.2 for p in prices],
            "close": prices,
            "high": [p + abs(np.random.randn()) * 0.5 for p in prices],
            "low": [p - abs(np.random.randn()) * 0.5 for p in prices],
        }
    )

    # 生成图表
    save_td_chart(sample_df, "td_example.html", "神奇九转策略示例")

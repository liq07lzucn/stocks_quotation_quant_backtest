import json
import os
from copy import deepcopy

import tushare as ts
from pyecharts import options as opts
from pyecharts.charts import Kline

# from pyecharts.charts import Bar
# from pyecharts.charts import EffectScatter
# from pyecharts.charts import Grid
# from pyecharts.charts import Line
# from pyecharts.charts import Page
# from pyecharts.commons.utils import JsCode
# from pyecharts.globals import SymbolType
# from pyecharts.globals import ThemeType


def df_to_json_file(df_data_raw, file_name):
    df_data = deepcopy(df_data_raw)
    data_dict = df_data.to_dict("records")
    json_data = json.dumps(data_dict, ensure_ascii=False, indent=4)
    print(json_data)

    # 如果需要将 JSON 数据保存到文件
    with open(file_name, "w", encoding="utf-8") as f:
        f.write(json_data)


def get_data_all_stocks(trade_date):
    # 设置 tushare token
    tushare_token = os.getenv("TUSHARE_TOKEN")
    ts.set_token(tushare_token)  # 替换为你的 token
    pro = ts.pro_api()

    # 获取某一天所有股票的行情数据
    df = pro.daily(trade_date=trade_date)
    df_to_json_file(df, "./stk_data/all_data_one_day.json")
    # df.set_index('ts_code', inplace=True)
    # stock_dict = df.to_dict('index')
    # print(stock_dict)
    # print(df)

    # 将数据存入数据库


def get_hist_data():
    data = ts.get_hist_data("600848")
    # pro = ts.pro_api()
    # data=pro.query('daily', ts_code='000001.SZ', start_date='20180701', end_date='20180718')
    print(data.head())
    return data


# 内置主题类型可查看pyecharts.globals.ThemeType


def plot_kline(data):
    kline = (
        Kline(init_opts=opts.InitOpts(width="1800px", height="1000px"))  # 设置画布大小
        .add_xaxis(xaxis_data=list(data.index))  # 将原始数据的index转化为list作为横坐标
        .add_yaxis(
            series_name="klines",
            y_axis=data[
                ["open", "close", "low", "high"]
            ].values.tolist(),  # 纵坐标采用OPEN、CLOSE、LOW、HIGH，注意顺序
            itemstyle_opts=opts.ItemStyleOpts(color="#ec0000", color0="#00da3c"),
        )
        .set_global_opts(
            legend_opts=opts.LegendOpts(is_show=True, pos_bottom=10, pos_left="center"),
            datazoom_opts=[
                opts.DataZoomOpts(
                    is_show=False,
                    type_="inside",
                    xaxis_index=[0],
                    range_start=98,
                    range_end=100,
                ),
                opts.DataZoomOpts(
                    is_show=True,
                    xaxis_index=[0],
                    type_="slider",
                    pos_top="85%",
                    range_start=98,
                    range_end=100,
                ),
            ],
            yaxis_opts=opts.AxisOpts(
                is_scale=True,
                splitarea_opts=opts.SplitAreaOpts(
                    is_show=True,
                    areastyle_opts=opts.AreaStyleOpts(opacity=1),
                ),
            ),
            tooltip_opts=opts.TooltipOpts(
                trigger="axis",
                axis_pointer_type="cross",
                background_color="rgba(245, 245, 245, 0.8)",
                border_width=1,
                border_color="#ccc",
                textstyle_opts=opts.TextStyleOpts(color="#000"),
            ),
            visualmap_opts=opts.VisualMapOpts(
                is_show=False,
                dimension=2,
                series_index=5,
                is_piecewise=True,
                pieces=[
                    {"value": 1, "color": "#00da3c"},
                    {"value": -1, "color": "#ec0000"},
                ],
            ),
            axispointer_opts=opts.AxisPointerOpts(
                is_show=True,
                link=[{"xAxisIndex": "all"}],
                label=opts.LabelOpts(background_color="#777"),
            ),
            brush_opts=opts.BrushOpts(
                x_axis_index="all",
                brush_link="all",
                out_of_brush={"colorAlpha": 0.1},
                brush_type="lineX",
            ),
        )
    )
    kline.render("kline.html")  # 导出成html文件


if __name__ == "__main__":
    # data = get_hist_data()
    # plot_kline(data)

    # 定义要获取的日期
    trade_date = "20250320"  # 要获取的某一天，格式为 YYYYMMDD
    get_data_all_stocks(trade_date)

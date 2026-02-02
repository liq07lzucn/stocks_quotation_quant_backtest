# from pyecharts.charts import Kline
# import datetime
import pandas as pd
from pyecharts.charts import Kline

# import pandas_datareader.data as web
# from pyecharts import options as opts
# from pyecharts.charts import Bar
# from pyecharts.charts import EffectScatter
# from pyecharts.charts import Grid
# from pyecharts.charts import Line
# from pyecharts.charts import Page
# from pyecharts.commons.utils import JsCode
# from pyecharts.globals import SymbolType
# from pyecharts.globals import ThemeType

# 内置主题类型可查看pyecharts.globals.ThemeType
# 作者：燃醉红尘
# 链接：https://www.jianshu.com/p/ac7e02477142
# 来源：简书
# 著作权归作者所有。商业转载请联系作者获得授权，非商业转载请注明出处。
# df = web.DataReader('GE', 'yahoo', start='2019-09-10', end='2019-10-09')
# df_stockload = web.DataReader("TSLA", "yahoo", datetime.datetime(2018, 1, 1), datetime.datetime(2019, 1, 1))

csv_file = "guizhoumaotai.csv"
df_stockload = pd.read_csv(csv_file)
# kline = Kline("行情显示图")
kline = Kline()
# 数据转换
# open,high,low,close,volume
ohlc = list(
    zip(df_stockload.open, df_stockload.close, df_stockload.low, df_stockload.high),
)

# dates = df_stockload.index.strftime('%Y-%m-%d')
dates = list(df_stockload.strftime)

kline.add(
    "日K",
    dates,
    ohlc,
    is_datazoom_show=True,
    mark_line=["max"],
    mark_point=["max"],
    xaxis_rotate=30,
    yaxis_min=0.9 * min(df_stockload["Low"]),
)

kline.show_config()
kline.render(r"k.html")

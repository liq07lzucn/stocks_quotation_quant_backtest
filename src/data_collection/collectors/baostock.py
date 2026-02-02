import datetime
import json
from copy import deepcopy

import baostock as bs
import pandas as pd

"""
日线指标参数包括：'date,code,open,high,low,close,preclose,volume,amount,adjustflag,turn,tradestatus,pctChg,peTTM,pbMRQ,psTTM,pcfNcfTTM,isST'
周、月线指标参数包括：'date,code,open,high,low,close,volume,amount,adjustflag,turn,pctChg'
分钟指标参数包括：'date,time,code,open,high,low,close,volume,amount,adjustflag'

adjustflag：复权类型，默认不复权：3；1：后复权；2：前复权。已支持分钟线、日线、周线、月线前后复权。
"""

# 是否删除停盘数据
DROP_SUSPENSION = True


def df_to_json_file(df_data_raw, file_name):
    df_data = deepcopy(df_data_raw)
    data_dict = df_data.to_dict("records")
    json_data = json.dumps(data_dict, ensure_ascii=False, indent=4)
    print(json_data)

    # 如果需要将 JSON 数据保存到文件
    with open(file_name, "w", encoding="utf-8") as f:
        f.write(json_data)


def update_stk_list(date=None):
    # 获取指定日期的指数、股票数据
    stock_rs = bs.query_all_stock(date)
    stock_df = stock_rs.get_data()
    stock_df.to_csv("./stk_data/all_list.csv", encoding="utf-8", index=False)
    df_to_json_file(stock_df, "./stk_data/all_list.json")
    stock_df.drop(stock_df[stock_df.code < "sh.600000"].index, inplace=True)
    stock_df.drop(stock_df[stock_df.code > "sz.399000"].index, inplace=True)
    df_to_json_file(stock_df, "./stk_data/stk_list.json")
    stock_df = stock_df["code"]
    stock_df.to_csv("./stk_data/stk_list.csv", encoding="utf-8", index=False)
    return stock_df.to_list()


def load_stk_list():
    df = pd.read_csv("./stk_data/stk_list.csv")
    return df["code"].tolist()


def convert_time(t):
    H = t[8:10]
    M = t[10:12]
    S = t[12:14]
    return H + ":" + M + ":" + S


def download_data(
    stk_list=[],
    fromdate="1990-12-19",
    todate=datetime.date.today(),
    datas="date,open,high,low,close,volume,amount,turn,pctChg",
    frequency="d",
    adjustflag="2",
):
    for code in stk_list:
        print("Downloading :" + code)
        k_rs = bs.query_history_k_data_plus(
            code,
            datas,
            start_date=fromdate,
            end_date=todate.strftime("%Y-%m-%d"),
            frequency=frequency,
            adjustflag=adjustflag,
        )
        datapath = "./stk_data/" + frequency + "/" + code + ".csv"
        out_df = k_rs.get_data()
        if DROP_SUSPENSION and "volume" in list(out_df):
            out_df.drop(out_df[out_df.volume == "0"].index, inplace=True)
        # 做time转换
        if frequency in ["5", "15", "30", "60"] and "time" in list(out_df):
            out_df["time"] = out_df["time"].apply(convert_time)
        out_df.to_csv(datapath, encoding="gbk", index=False)


if __name__ == "__main__":

    bs.login()

    # 首次运行
    time_today = datetime.date.today()
    time_delta_1_month = datetime.timedelta(days=0)
    date_start = time_today - time_delta_1_month
    print("today:", time_today)
    print("one month:", time_delta_1_month)
    print("date_start: ", date_start)
    date_string_start = "2025-03-21"
    stk_list = update_stk_list(date_string_start)
    print(stk_list)
    # 非首次运行
    # stk_list = load_stk_list()

    # 下载日线
    # download_data(stk_list, fromdate=str(date_start))
    # # 下载周线
    # download_data(stk_list, frequency = 'w')
    # # 下载月线
    # download_data(stk_list, frequency = 'm')
    # # 下载5分钟线
    # download_data(stk_list, fromdate = '2020-6-1', frequency = '5', datas = 'date,time,open,high,low,close,volume,amount,adjustflag')
    # # 下载15分钟线
    # download_data(stk_list, fromdate = '2020-6-1', frequency = '15', datas = 'date,time,open,high,low,close,volume,amount,adjustflag')
    # # 下载30分钟线
    # download_data(stk_list, fromdate = '2020-6-1', frequency = '30', datas = 'date,time,open,high,low,close,volume,amount,adjustflag')
    # # 下载60分钟线
    # download_data(stk_list, fromdate = '2020-6-1', frequency = '60', datas = 'date,time,open,high,low,close,volume,amount,adjustflag')
    bs.logout()

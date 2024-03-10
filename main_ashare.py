import time
from functools import wraps

import pandas as pd

from ashare_lib.Ashare import get_price


def fn_timer(function):
    @wraps(function)
    def function_timer(*args, **kwargs):
        t0 = time.time()
        result = function(*args, **kwargs)
        t1 = time.time()
        print(f"Total time running {function.__name__}: {str(t1 - t0)} seconds")
        return result

    return function_timer


# https://python3-cookbook.readthedocs.io/zh_CN/latest/c14/p13_profiling_and_timing_your_program.html


def timethis(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        r = func(*args, **kwargs)
        end = time.perf_counter()
        print(f"{func.__module__}.{func.__name__} : {end - start}")
        return r

    return wrapper


@fn_timer
@timethis
def pandas_csv(df):
    # print(df)
    csv_file = "guizhoumaotai.csv"
    df.to_csv(csv_file)
    df = pd.read_csv(csv_file)
    # print(df)


@fn_timer
@timethis
def pandas_pkl(df):
    # print(df)
    file_name = "guizhoumaotai.plk"
    df.to_pickle(file_name)
    df = pd.read_pickle(file_name)
    # print(df)


@fn_timer
@timethis
def get_data():
    df = get_price("sh600519", frequency="1d", count=300)
    return df


if __name__ == "__main__":
    df = get_data()
    pandas_csv(df)
    pandas_pkl(df)

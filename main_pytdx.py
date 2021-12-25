# pip3 install pytdx
from pytdx.hq import TdxHq_API

api = TdxHq_API()

with api.connect("119.147.212.81", 7709):
    data = api.get_security_bars(9, 0, "000001", 0, 10)  # 返回普通list
    print(data)
    data = api.to_df(api.get_security_bars(9, 0, "000001", 0, 10))  # 返回DataFrame
    print(data)

    # some codes

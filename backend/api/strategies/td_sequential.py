"""
神奇九转策略（TD Sequential）
由 Tom DeMark 发明的趋势反转指标
"""
from typing import Dict
from typing import List
from typing import Optional


def detect_td_sequential_signals(kline_data: List[Dict]) -> List[Dict]:
    """
    检测 TD 序列信号（神奇九转）

    上涨序列（买入信号）：连续 9 个收盘价都低于 4 个周期前的收盘价
    下跌序列（卖出信号）：连续 9 个收盘价都高于 4 个周期前的收盘价

    Args:
        kline_data: K 线数据列表，每项包含 close_price, high_price, low_price

    Returns:
        信号列表，每项包含 date, type, count, price 等
    """
    signals = []

    if len(kline_data) < 13:  # 至少需要 9+4=13 天数据
        return signals

    # 提取收盘价
    closes = [float(k.get("close_price", k.get("close", 0))) for k in kline_data]
    highs = [float(k.get("high_price", k.get("high", 0))) for k in kline_data]
    lows = [float(k.get("low_price", k.get("low", 0))) for k in kline_data]

    # 检测上涨序列（买入）
    bull_count = 0
    for i in range(4, len(closes)):
        if closes[i] < closes[i - 4]:
            bull_count += 1
            if bull_count == 9:
                signals.append(
                    {
                        "date": kline_data[i].get("date", ""),
                        "type": "buy",
                        "count": 9,
                        "strength": "strong",
                        "description": "TD 序列买入信号",
                        "price": closes[i],
                        "low": lows[i],
                    }
                )
                bull_count = 0  # 重置计数
        else:
            bull_count = 0

    # 检测下跌序列（卖出）
    bear_count = 0
    for i in range(4, len(closes)):
        if closes[i] > closes[i - 4]:
            bear_count += 1
            if bear_count == 9:
                signals.append(
                    {
                        "date": kline_data[i].get("date", ""),
                        "type": "sell",
                        "count": 9,
                        "strength": "strong",
                        "description": "TD 序列卖出信号",
                        "price": closes[i],
                        "high": highs[i],
                    }
                )
                bear_count = 0  # 重置计数
        else:
            bear_count = 0

    return signals

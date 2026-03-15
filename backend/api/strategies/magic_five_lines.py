"""
神奇五线策略
基于 5 条均线的多头/空头排列判断买卖信号
"""
from typing import Dict
from typing import List
from typing import Optional


def calculate_ma(prices: List[float], period: int) -> List[Optional[float]]:
    """计算简单移动平均线"""
    result: List[Optional[float]] = []
    for i in range(len(prices)):
        if i < period - 1:
            result.append(None)
        else:
            avg = sum(prices[i - period + 1 : i + 1]) / period
            result.append(avg)
    return result


def detect_magic_five_signals(
    kline_data: List[Dict], ma_periods: List[int] = [5, 10, 20, 30, 60]
) -> List[Dict]:
    """
    检测神奇五线信号

    多头排列：MA5 > MA10 > MA20 > MA30 > MA60（所有均线向上发散）
    空头排列：MA5 < MA10 < MA20 < MA30 < MA60（所有均线向下发散）

    Args:
        kline_data: K 线数据列表，每项包含 close_price
        ma_periods: 均线周期列表

    Returns:
        信号列表，每项包含 date, type, strength 等
    """
    signals = []

    if len(kline_data) < max(ma_periods):
        return signals

    # 提取收盘价
    close_prices = [float(k.get("close_price", k.get("close", 0))) for k in kline_data]

    # 计算各周期均线
    mas = {}
    for period in ma_periods:
        mas[period] = calculate_ma(close_prices, period)

    # 检测信号（从第 60 个交易日开始，确保所有均线都有值）
    for i in range(max(ma_periods) - 1, len(kline_data)):
        # 获取当前各均线值
        current_mas = [mas[p][i] for p in ma_periods if mas[p][i] is not None]

        if len(current_mas) < len(ma_periods):
            continue

        # 检查多头排列：短期均线 > 长期均线
        is_bullish = all(
            current_mas[j] > current_mas[j + 1] * 1.001  # 1% 容差
            for j in range(len(current_mas) - 1)
        )

        # 检查空头排列：短期均线 < 长期均线
        is_bearish = all(
            current_mas[j] < current_mas[j + 1] * 0.999  # 1% 容差
            for j in range(len(current_mas) - 1)
        )

        if is_bullish:
            # 检查是否是刚形成（前一日不是多头）
            prev_mas = [
                mas[p][i - 1] for p in ma_periods if i > 0 and mas[p][i - 1] is not None
            ]
            was_bullish = False
            if len(prev_mas) == len(ma_periods):
                was_bullish = all(
                    prev_mas[j] > prev_mas[j + 1] * 1.001
                    for j in range(len(prev_mas) - 1)
                )

            if not was_bullish:  # 新信号
                signals.append(
                    {
                        "date": kline_data[i].get("date", ""),
                        "type": "bullish",
                        "strength": "strong",
                        "description": "神奇五线多头排列",
                        "price": close_prices[i],
                    }
                )

        elif is_bearish:
            # 检查是否是刚形成
            prev_mas = [
                mas[p][i - 1] for p in ma_periods if i > 0 and mas[p][i - 1] is not None
            ]
            was_bearish = False
            if len(prev_mas) == len(ma_periods):
                was_bearish = all(
                    prev_mas[j] < prev_mas[j + 1] * 0.999
                    for j in range(len(prev_mas) - 1)
                )

            if not was_bearish:  # 新信号
                signals.append(
                    {
                        "date": kline_data[i].get("date", ""),
                        "type": "bearish",
                        "strength": "strong",
                        "description": "神奇五线空头排列",
                        "price": close_prices[i],
                    }
                )

    return signals

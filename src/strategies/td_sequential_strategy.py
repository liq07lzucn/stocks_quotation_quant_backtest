"""神奇九转策略（TD Sequential / Tom DeMark Sequential）

基于汤姆·迪马克的TD序列理论，通过特定价格序列模式判断趋势反转点。
"""
from dataclasses import dataclass
from typing import List
from typing import Tuple

import pandas as pd


@dataclass
class TDStructure:
    """TD结构数据类"""

    type: str  # 'buy' 或 'sell'
    start_idx: int  # 结构开始索引
    end_idx: int  # 结构结束索引
    count: int  # 当前计数
    is_complete: bool  # 是否完成9转
    prices: List[float]  # 涉及的价格序列


@dataclass
class TDTradeSignal:
    """交易信号数据类"""

    date: str
    signal_type: str  # 'buy' 或 'sell'
    price: float
    strength: str  # 'weak', 'normal', 'strong'
    description: str


class TDSequentialStrategy:
    """神奇九转策略实现

    核心逻辑：
    1. TD买入结构：收盘价连续9天低于4天前的收盘价
    2. TD卖出结构：收盘价连续9天高于4天前的收盘价
    3. 第9根K线出现时，趋势可能反转

    Attributes:
        setup_period: TD结构周期（默认9）
        comparison_period: 比较周期（默认4）
    """

    def __init__(self, setup_period: int = 9, comparison_period: int = 4):
        self.setup_period = setup_period
        self.comparison_period = comparison_period

    def calculate_td_buy_setup(self, closes: List[float]) -> List[int]:
        """计算TD买入结构序列

        买入结构：收盘价 < 4天前收盘价，连续9天

        Args:
            closes: 收盘价列表

        Returns:
            买入结构计数列表（0表示不在结构中，1-9表示计数）
        """
        n = len(closes)
        buy_setup = [0] * n

        for i in range(self.comparison_period, n):
            if closes[i] < closes[i - self.comparison_period]:
                if buy_setup[i - 1] > 0:
                    buy_setup[i] = buy_setup[i - 1] + 1
                else:
                    buy_setup[i] = 1

                if buy_setup[i] > self.setup_period:
                    buy_setup[i] = 1
            else:
                buy_setup[i] = 0

        return buy_setup

    def calculate_td_sell_setup(self, closes: List[float]) -> List[int]:
        """计算TD卖出结构序列

        卖出结构：收盘价 > 4天前收盘价，连续9天

        Args:
            closes: 收盘价列表

        Returns:
            卖出结构计数列表（0表示不在结构中，1-9表示计数）
        """
        n = len(closes)
        sell_setup = [0] * n

        for i in range(self.comparison_period, n):
            if closes[i] > closes[i - self.comparison_period]:
                if sell_setup[i - 1] > 0:
                    sell_setup[i] = sell_setup[i - 1] + 1
                else:
                    sell_setup[i] = 1

                if sell_setup[i] > self.setup_period:
                    sell_setup[i] = 1
            else:
                sell_setup[i] = 0

        return sell_setup

    def find_td_structures(
        self, df: pd.DataFrame
    ) -> Tuple[List[TDStructure], List[TDStructure]]:
        """查找所有TD买入和卖出结构

        Args:
            df: 包含close列的DataFrame

        Returns:
            (买入结构列表, 卖出结构列表)
        """
        closes = df["close"].tolist()
        buy_setup = self.calculate_td_buy_setup(closes)
        sell_setup = self.calculate_td_sell_setup(closes)

        buy_structures = []
        sell_structures = []

        buy_start_idx = None
        buy_prices = []
        for i, count in enumerate(buy_setup):
            if count == 1:
                if buy_start_idx is not None and len(buy_prices) > 0:
                    # 保存之前的结构
                    structure = TDStructure(
                        type="buy",
                        start_idx=buy_start_idx,
                        end_idx=i - 1,
                        count=buy_setup[i - 1],
                        is_complete=buy_setup[i - 1] >= self.setup_period,
                        prices=buy_prices.copy(),
                    )
                    buy_structures.append(structure)
                buy_start_idx = i
                buy_prices = [closes[i]]
            elif count > 0:
                buy_prices.append(closes[i])

        # 处理最后一个买入结构
        if buy_start_idx is not None and len(buy_prices) > 0:
            last_idx = len(buy_setup) - 1
            structure = TDStructure(
                type="buy",
                start_idx=buy_start_idx,
                end_idx=last_idx,
                count=buy_setup[last_idx],
                is_complete=buy_setup[last_idx] >= self.setup_period,
                prices=buy_prices.copy(),
            )
            buy_structures.append(structure)

        sell_start_idx = None
        sell_prices = []
        for i, count in enumerate(sell_setup):
            if count == 1:
                if sell_start_idx is not None and len(sell_prices) > 0:
                    structure = TDStructure(
                        type="sell",
                        start_idx=sell_start_idx,
                        end_idx=i - 1,
                        count=sell_setup[i - 1],
                        is_complete=sell_setup[i - 1] >= self.setup_period,
                        prices=sell_prices.copy(),
                    )
                    sell_structures.append(structure)
                sell_start_idx = i
                sell_prices = [closes[i]]
            elif count > 0:
                sell_prices.append(closes[i])

        # 处理最后一个卖出结构
        if sell_start_idx is not None and len(sell_prices) > 0:
            last_idx = len(sell_setup) - 1
            structure = TDStructure(
                type="sell",
                start_idx=sell_start_idx,
                end_idx=last_idx,
                count=sell_setup[last_idx],
                is_complete=sell_setup[last_idx] >= self.setup_period,
                prices=sell_prices.copy(),
            )
            sell_structures.append(structure)

        return buy_structures, sell_structures

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """生成TD九转信号

        Args:
            df: 包含date, close列的DataFrame

        Returns:
            添加了信号列的DataFrame
        """
        closes = df["close"].tolist()
        buy_setup = self.calculate_td_buy_setup(closes)
        sell_setup = self.calculate_td_sell_setup(closes)

        df["td_buy_count"] = buy_setup
        df["td_sell_count"] = sell_setup
        df["td_signal"] = None
        df["td_strength"] = None

        for i in range(len(df)):
            # 买入信号：第9根
            if buy_setup[i] == self.setup_period:
                df.at[i, "td_signal"] = "buy"
                # 判断信号强度
                if i >= 2:
                    recent_low = min(closes[max(0, i - 8) : i + 1])
                    prev_low = (
                        min(closes[max(0, i - 9) : i - 1]) if i >= 9 else recent_low
                    )
                    if recent_low < prev_low * 0.98:
                        df.at[i, "td_strength"] = "strong"
                    elif recent_low < prev_low * 0.99:
                        df.at[i, "td_strength"] = "normal"
                    else:
                        df.at[i, "td_strength"] = "weak"
                else:
                    df.at[i, "td_strength"] = "normal"

            # 卖出信号：第9根
            elif sell_setup[i] == self.setup_period:
                df.at[i, "td_signal"] = "sell"
                # 判断信号强度
                if i >= 2:
                    recent_high = max(closes[max(0, i - 8) : i + 1])
                    prev_high = (
                        max(closes[max(0, i - 9) : i - 1]) if i >= 9 else recent_high
                    )
                    if recent_high > prev_high * 1.02:
                        df.at[i, "td_strength"] = "strong"
                    elif recent_high > prev_high * 1.01:
                        df.at[i, "td_strength"] = "normal"
                    else:
                        df.at[i, "td_strength"] = "weak"
                else:
                    df.at[i, "td_strength"] = "normal"

        return df

    def get_trade_signals(self, df: pd.DataFrame) -> List[TDTradeSignal]:
        """获取所有交易信号列表

        Args:
            df: 包含date, close列的DataFrame

        Returns:
            交易信号列表
        """
        df_with_signals = self.generate_signals(df)
        signals = []

        for i in range(len(df_with_signals)):
            if df_with_signals.iloc[i]["td_signal"] is not None:
                signal = TDTradeSignal(
                    date=str(df_with_signals.iloc[i]["date"]),
                    signal_type=df_with_signals.iloc[i]["td_signal"],
                    price=float(df_with_signals.iloc[i]["close"]),
                    strength=df_with_signals.iloc[i]["td_strength"] or "normal",
                    description=self._generate_description(
                        df_with_signals.iloc[i]["td_signal"],
                        df_with_signals.iloc[i]["td_strength"] or "normal",
                    ),
                )
                signals.append(signal)

        return signals

    def _generate_description(self, signal_type: str, strength: str) -> str:
        """生成信号描述"""
        type_desc = "买入" if signal_type == "buy" else "卖出"
        strength_desc = {"weak": "弱势", "normal": "正常", "strong": "强势"}.get(
            strength, "正常"
        )

        return f"神奇九转{type_desc}信号（{strength_desc}）"

    def analyze(self, df: pd.DataFrame) -> dict:
        """全面分析数据并返回结果

        Args:
            df: 包含date, close列的DataFrame

        Returns:
            分析结果字典
        """
        df_with_signals = self.generate_signals(df)
        buy_structures, sell_structures = self.find_td_structures(df)
        trade_signals = self.get_trade_signals(df)

        latest_buy_count = df_with_signals["td_buy_count"].iloc[-1]
        latest_sell_count = df_with_signals["td_sell_count"].iloc[-1]
        latest_price = df_with_signals["close"].iloc[-1]
        latest_date = df_with_signals["date"].iloc[-1]

        analysis = {
            "current_status": {
                "date": str(latest_date),
                "price": float(latest_price),
                "buy_count": int(latest_buy_count),
                "sell_count": int(latest_sell_count),
                "in_buy_structure": latest_buy_count > 0,
                "in_sell_structure": latest_sell_count > 0,
            },
            "structures": {
                "buy": [
                    {
                        "start_idx": s.start_idx,
                        "end_idx": s.end_idx,
                        "count": s.count,
                        "is_complete": s.is_complete,
                    }
                    for s in buy_structures
                ],
                "sell": [
                    {
                        "start_idx": s.start_idx,
                        "end_idx": s.end_idx,
                        "count": s.count,
                        "is_complete": s.is_complete,
                    }
                    for s in sell_structures
                ],
            },
            "trade_signals": [
                {
                    "date": s.date,
                    "type": s.signal_type,
                    "price": s.price,
                    "strength": s.strength,
                    "description": s.description,
                }
                for s in trade_signals
            ],
            "summary": {
                "total_buy_structures": len(buy_structures),
                "total_sell_structures": len(sell_structures),
                "completed_buy_signals": sum(
                    1 for s in buy_structures if s.is_complete
                ),
                "completed_sell_signals": sum(
                    1 for s in sell_structures if s.is_complete
                ),
            },
        }

        return analysis


def calculate_td_scores(df: pd.DataFrame) -> pd.DataFrame:
    """计算TD九转分数（便捷函数）

    Args:
        df: 包含close列的DataFrame

    Returns:
        添加了TD分数列的DataFrame
    """
    strategy = TDSequentialStrategy()
    return strategy.generate_signals(df)


if __name__ == "__main__":
    # 示例用法
    import numpy as np

    # 创建示例数据
    dates = pd.date_range("2024-01-01", periods=30)
    np.random.seed(42)
    prices = 100 + np.cumsum(np.random.randn(30) * 2)

    sample_df = pd.DataFrame({"date": dates, "close": prices})

    # 运行策略
    strategy = TDSequentialStrategy()
    result = strategy.analyze(sample_df)

    print("神奇九转策略分析结果")
    print("=" * 50)
    print(f"当前日期: {result['current_status']['date']}")
    print(f"当前价格: {result['current_status']['price']:.2f}")
    print(f"买入计数: {result['current_status']['buy_count']}")
    print(f"卖出计数: {result['current_status']['sell_count']}")
    print(f"买入结构数: {result['summary']['total_buy_structures']}")
    print(f"卖出结构数: {result['summary']['total_sell_structures']}")
    print(f"完整买入信号: {result['summary']['completed_buy_signals']}")
    print(f"完整卖出信号: {result['summary']['completed_sell_signals']}")

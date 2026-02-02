"""RSI 专家系统策略

基于相对强弱指数(RSI)的专家交易系统，结合多周期RSI分析、超买超卖判断和背离检测。
"""
from dataclasses import dataclass
from typing import List
from typing import Tuple

import numpy as np
import pandas as pd


@dataclass
class RSISignal:
    """RSI信号数据类"""

    date: str
    signal_type: str  # 'buy', 'sell', 'overbought', 'oversold', 'golden_cross', 'death_cross', 'divergence'
    price: float
    rsi_value: float
    strength: str  # 'weak', 'normal', 'strong'
    description: str


@dataclass
class RSIDivergence:
    """RSI背离检测数据类"""

    type: str  # 'bullish' (底背离) 或 'bearish' (顶背离)
    start_idx: int
    end_idx: int
    price_start: float
    price_end: float
    rsi_start: float
    rsi_end: float
    confirmed: bool


class RSIExpertStrategy:
    """RSI专家系统策略实现

    核心逻辑：
    1. 多周期RSI计算（短期、中期、长期）
    2. 超买超卖信号（RSI > 70超买，RSI < 30超卖）
    3. 金叉死叉信号（短周期RSI上穿/下穿长周期RSI）
    4. 背离检测（价格与RSI走势背离）

    Attributes:
        short_period: 短期RSI周期（默认6）
        medium_period: 中期RSI周期（默认12）
        long_period: 长期RSI周期（默认24）
        oversold_threshold: 超卖阈值（默认30）
        overbought_threshold: 超买阈值（默认70）
    """

    def __init__(
        self,
        short_period: int = 6,
        medium_period: int = 12,
        long_period: int = 24,
        oversold_threshold: float = 30.0,
        overbought_threshold: float = 70.0,
    ):
        self.short_period = short_period
        self.medium_period = medium_period
        self.long_period = long_period
        self.oversold_threshold = oversold_threshold
        self.overbought_threshold = overbought_threshold

    def calculate_rsi(self, prices: pd.Series, period: int) -> pd.Series:
        """计算RSI指标

        Args:
            prices: 价格序列
            period: RSI周期

        Returns:
            RSI值序列
        """
        delta = prices.diff()
        gain = delta.where(delta > 0, 0.0)
        loss = -delta.where(delta < 0, 0.0)

        avg_gain = gain.ewm(alpha=1 / period, min_periods=period).mean()
        avg_loss = loss.ewm(alpha=1 / period, min_periods=period).mean()

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))

        return rsi

    def calculate_all_rsi(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算所有周期的RSI

        Args:
            df: 包含close列的DataFrame

        Returns:
            添加了RSI列的DataFrame
        """
        df = df.copy()
        df["rsi_short"] = self.calculate_rsi(df["close"], self.short_period)
        df["rsi_medium"] = self.calculate_rsi(df["close"], self.medium_period)
        df["rsi_long"] = self.calculate_rsi(df["close"], self.long_period)
        return df

    def detect_cross_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """检测金叉死叉信号

        Args:
            df: 包含RSI列的DataFrame

        Returns:
            添加了信号列的DataFrame
        """
        df = df.copy()

        # 短期RSI上穿中期RSI（金叉）
        df["golden_cross"] = (df["rsi_short"] > df["rsi_medium"]) & (
            df["rsi_short"].shift(1) <= df["rsi_medium"].shift(1)
        )

        # 短期RSI下穿中期RSI（死叉）
        df["death_cross"] = (df["rsi_short"] < df["rsi_medium"]) & (
            df["rsi_short"].shift(1) >= df["rsi_medium"].shift(1)
        )

        return df

    def detect_overbought_oversold(self, df: pd.DataFrame) -> pd.DataFrame:
        """检测超买超卖信号

        Args:
            df: 包含RSI列的DataFrame

        Returns:
            添加了超买超卖标记的DataFrame
        """
        df = df.copy()

        # 超买信号（RSI从下方穿过70）
        df["overbought"] = (df["rsi_short"] > self.overbought_threshold) & (
            df["rsi_short"].shift(1) <= self.overbought_threshold
        )

        # 超卖信号（RSI从上方穿过30）
        df["oversold"] = (df["rsi_short"] < self.oversold_threshold) & (
            df["rsi_short"].shift(1) >= self.oversold_threshold
        )

        # 持续超买状态
        df["overbought_zone"] = df["rsi_short"] > self.overbought_threshold

        # 持续超卖状态
        df["oversold_zone"] = df["rsi_short"] < self.oversold_threshold

        return df

    def detect_divergence(
        self, df: pd.DataFrame, lookback: int = 5
    ) -> Tuple[List[RSIDivergence], List[RSIDivergence]]:
        """检测RSI背离

        顶背离：价格创新高，但RSI未创新高
        底背离：价格创新低，但RSI未创新低

        Args:
            df: 包含close和RSI列的DataFrame
            lookback: 回望周期

        Returns:
            (顶背离列表, 底背离列表)
        """
        bullish_divergences = []
        bearish_divergences = []

        prices = df["close"].values
        rsi_values = df["rsi_short"].values

        for i in range(lookback, len(df) - lookback):
            # 寻找局部低点（底背离）
            recent_prices = prices[i - lookback : i + lookback + 1]

            if prices[i] == np.min(recent_prices):  # 当前是局部低点
                # 向前寻找更低的低点
                for j in range(i - lookback, i):
                    if (
                        prices[j] < prices[i]
                        and not np.isnan(rsi_values[j])
                        and not np.isnan(rsi_values[i])
                    ):
                        if rsi_values[j] > rsi_values[i]:  # 价格更低但RSI更高（底背离）
                            divergence = RSIDivergence(
                                type="bullish",
                                start_idx=j,
                                end_idx=i,
                                price_start=float(prices[j]),
                                price_end=float(prices[i]),
                                rsi_start=float(rsi_values[j]),
                                rsi_end=float(rsi_values[i]),
                                confirmed=False,
                            )
                            bullish_divergences.append(divergence)
                            break

            # 寻找局部高点（顶背离）
            if prices[i] == np.max(recent_prices):  # 当前是局部高点
                # 向前寻找更高的高点
                for j in range(i - lookback, i):
                    if (
                        prices[j] > prices[i]
                        and not np.isnan(rsi_values[j])
                        and not np.isnan(rsi_values[i])
                    ):
                        if rsi_values[j] < rsi_values[i]:  # 价格更高但RSI更低（顶背离）
                            divergence = RSIDivergence(
                                type="bearish",
                                start_idx=j,
                                end_idx=i,
                                price_start=float(prices[j]),
                                price_end=float(prices[i]),
                                rsi_start=float(rsi_values[j]),
                                rsi_end=float(rsi_values[i]),
                                confirmed=False,
                            )
                            bearish_divergences.append(divergence)
                            break

        return bullish_divergences, bearish_divergences

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """生成完整的RSI信号

        Args:
            df: 包含date, close列的DataFrame

        Returns:
            添加了所有信号列的DataFrame
        """
        df = self.calculate_all_rsi(df)
        df = self.detect_cross_signals(df)
        df = self.detect_overbought_oversold(df)

        df["rsi_signal"] = None
        df["rsi_signal_type"] = None
        df["rsi_strength"] = "normal"

        for i in range(len(df)):
            # 超卖买入信号
            if df.iloc[i]["oversold"]:
                df.at[i, "rsi_signal"] = "buy"
                df.at[i, "rsi_signal_type"] = "oversold_bounce"
                # 根据RSI值判断强度
                rsi_val = df.iloc[i]["rsi_short"]
                if rsi_val < 20:
                    df.at[i, "rsi_strength"] = "strong"
                elif rsi_val < 25:
                    df.at[i, "rsi_strength"] = "normal"
                else:
                    df.at[i, "rsi_strength"] = "weak"

            # 超买卖出信号
            elif df.iloc[i]["overbought"]:
                df.at[i, "rsi_signal"] = "sell"
                df.at[i, "rsi_signal_type"] = "overbought_reversal"
                rsi_val = df.iloc[i]["rsi_short"]
                if rsi_val > 80:
                    df.at[i, "rsi_strength"] = "strong"
                elif rsi_val > 75:
                    df.at[i, "rsi_strength"] = "normal"
                else:
                    df.at[i, "rsi_strength"] = "weak"

            # 金叉买入信号
            elif df.iloc[i]["golden_cross"] and df.iloc[i]["rsi_short"] < 60:
                df.at[i, "rsi_signal"] = "buy"
                df.at[i, "rsi_signal_type"] = "golden_cross"
                df.at[i, "rsi_strength"] = "normal"

            # 死叉卖出信号
            elif df.iloc[i]["death_cross"] and df.iloc[i]["rsi_short"] > 40:
                df.at[i, "rsi_signal"] = "sell"
                df.at[i, "rsi_signal_type"] = "death_cross"
                df.at[i, "rsi_strength"] = "normal"

        return df

    def get_trade_signals(self, df: pd.DataFrame) -> List[RSISignal]:
        """获取所有交易信号列表

        Args:
            df: 包含date, close列的DataFrame

        Returns:
            交易信号列表
        """
        df_with_signals = self.generate_signals(df)
        signals = []

        for i in range(len(df_with_signals)):
            if df_with_signals.iloc[i]["rsi_signal"] is not None:
                signal = RSISignal(
                    date=str(df_with_signals.iloc[i]["date"]),
                    signal_type=str(df_with_signals.iloc[i]["rsi_signal_type"]),
                    price=float(df_with_signals.iloc[i]["close"]),
                    rsi_value=float(df_with_signals.iloc[i]["rsi_short"]),
                    strength=str(df_with_signals.iloc[i]["rsi_strength"]),
                    description=self._generate_description(
                        str(df_with_signals.iloc[i]["rsi_signal_type"]),
                        str(df_with_signals.iloc[i]["rsi_strength"]),
                        float(df_with_signals.iloc[i]["rsi_short"]),
                    ),
                )
                signals.append(signal)

        return signals

    def _generate_description(
        self, signal_type: str, strength: str, rsi_value: float
    ) -> str:
        """生成信号描述"""
        strength_desc = {"weak": "弱势", "normal": "正常", "strong": "强势"}.get(
            strength, "正常"
        )

        type_desc_map = {
            "oversold_bounce": f"RSI超卖反弹({rsi_value:.1f})",
            "overbought_reversal": f"RSI超买反转({rsi_value:.1f})",
            "golden_cross": "RSI金叉",
            "death_cross": "RSI死叉",
        }

        type_desc = type_desc_map.get(signal_type, signal_type)

        return f"RSI专家系统{strength_desc}{type_desc}"

    def analyze(self, df: pd.DataFrame) -> dict:
        """全面分析数据并返回结果

        Args:
            df: 包含date, close列的DataFrame

        Returns:
            分析结果字典
        """
        df_with_signals = self.generate_signals(df)
        bullish_div, bearish_div = self.detect_divergence(df_with_signals)
        trade_signals = self.get_trade_signals(df)

        latest_rsi_short = df_with_signals["rsi_short"].iloc[-1]
        latest_rsi_medium = df_with_signals["rsi_medium"].iloc[-1]
        latest_rsi_long = df_with_signals["rsi_long"].iloc[-1]
        latest_price = df_with_signals["close"].iloc[-1]
        latest_date = df_with_signals["date"].iloc[-1]

        # 判断当前市场状态
        market_status = self._judge_market_status(latest_rsi_short)

        analysis = {
            "current_status": {
                "date": str(latest_date),
                "price": float(latest_price),
                "rsi_short": (
                    float(latest_rsi_short) if not pd.isna(latest_rsi_short) else None
                ),
                "rsi_medium": (
                    float(latest_rsi_medium) if not pd.isna(latest_rsi_medium) else None
                ),
                "rsi_long": (
                    float(latest_rsi_long) if not pd.isna(latest_rsi_long) else None
                ),
                "market_status": market_status,
                "in_overbought": (
                    latest_rsi_short > self.overbought_threshold
                    if not pd.isna(latest_rsi_short)
                    else False
                ),
                "in_oversold": (
                    latest_rsi_short < self.oversold_threshold
                    if not pd.isna(latest_rsi_short)
                    else False
                ),
            },
            "divergences": {
                "bullish": [
                    {
                        "start_idx": d.start_idx,
                        "end_idx": d.end_idx,
                        "price_start": d.price_start,
                        "price_end": d.price_end,
                        "rsi_start": d.rsi_start,
                        "rsi_end": d.rsi_end,
                    }
                    for d in bullish_div
                ],
                "bearish": [
                    {
                        "start_idx": d.start_idx,
                        "end_idx": d.end_idx,
                        "price_start": d.price_start,
                        "price_end": d.price_end,
                        "rsi_start": d.rsi_start,
                        "rsi_end": d.rsi_end,
                    }
                    for d in bearish_div
                ],
            },
            "trade_signals": [
                {
                    "date": s.date,
                    "type": s.signal_type,
                    "price": s.price,
                    "rsi_value": s.rsi_value,
                    "strength": s.strength,
                    "description": s.description,
                }
                for s in trade_signals
            ],
            "summary": {
                "total_signals": len(trade_signals),
                "oversold_signals": sum(
                    1 for s in trade_signals if s.signal_type == "oversold_bounce"
                ),
                "overbought_signals": sum(
                    1 for s in trade_signals if s.signal_type == "overbought_reversal"
                ),
                "golden_cross_signals": sum(
                    1 for s in trade_signals if s.signal_type == "golden_cross"
                ),
                "death_cross_signals": sum(
                    1 for s in trade_signals if s.signal_type == "death_cross"
                ),
                "bullish_divergences": len(bullish_div),
                "bearish_divergences": len(bearish_div),
            },
        }

        return analysis

    def _judge_market_status(self, rsi_value: float) -> str:
        """判断市场状态"""
        if pd.isna(rsi_value):
            return "unknown"
        if rsi_value > 80:
            return "strong_overbought"
        elif rsi_value > 70:
            return "overbought"
        elif rsi_value > 60:
            return "bullish"
        elif rsi_value > 50:
            return "slightly_bullish"
        elif rsi_value > 40:
            return "slightly_bearish"
        elif rsi_value > 30:
            return "bearish"
        elif rsi_value > 20:
            return "oversold"
        else:
            return "strong_oversold"


def calculate_rsi_signals(df: pd.DataFrame, **kwargs) -> pd.DataFrame:
    """计算RSI信号的便捷函数

    Args:
        df: 包含close列的DataFrame
        **kwargs: RSI策略参数

    Returns:
        添加了RSI信号列的DataFrame
    """
    strategy = RSIExpertStrategy(**kwargs)
    return strategy.generate_signals(df)


if __name__ == "__main__":
    # 示例用法
    # 创建示例数据
    np.random.seed(42)
    dates = pd.date_range("2024-01-01", periods=100)

    # 生成带有趋势的价格数据
    trend = np.sin(np.linspace(0, 4 * np.pi, 100)) * 20
    prices = 100 + np.cumsum(trend * 0.1 + np.random.randn(100) * 0.5)

    sample_df = pd.DataFrame({"date": dates, "close": prices})

    # 运行策略
    strategy = RSIExpertStrategy()
    result = strategy.analyze(sample_df)

    print("RSI 专家系统分析结果")
    print("=" * 50)
    print(f"当前日期: {result['current_status']['date']}")
    print(f"当前价格: {result['current_status']['price']:.2f}")
    print(f"短期RSI: {result['current_status']['rsi_short']:.2f}")
    print(f"中期RSI: {result['current_status']['rsi_medium']:.2f}")
    print(f"长期RSI: {result['current_status']['rsi_long']:.2f}")
    print(f"市场状态: {result['current_status']['market_status']}")
    print(f"总信号数: {result['summary']['total_signals']}")
    print(f"超卖信号: {result['summary']['oversold_signals']}")
    print(f"超买信号: {result['summary']['overbought_signals']}")
    print(f"金叉信号: {result['summary']['golden_cross_signals']}")
    print(f"死叉信号: {result['summary']['death_cross_signals']}")

    if result["trade_signals"]:
        print("\n最近5个交易信号:")
        for signal in result["trade_signals"][-5:]:
            print(
                f"  {signal['date']}: {signal['description']} @ {signal['price']:.2f}"
            )

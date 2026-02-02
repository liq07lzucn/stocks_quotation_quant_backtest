"""神奇五线谱策略

基于同花顺标准实现的五线谱策略，使用5条移动平均线(MA5, MA10, MA20, MA30, MA60)判断趋势和买卖信号。
"""
from dataclasses import dataclass
from typing import List
from typing import Optional

import numpy as np
import pandas as pd


@dataclass
class FiveLinesSignal:
    """五线谱信号数据类"""

    date: str
    signal_type: str  # 'buy', 'sell', 'bullish_arrangement', 'bearish_arrangement', 'golden_cross', 'death_cross'
    price: float
    strength: str  # 'weak', 'normal', 'strong'
    description: str
    ma_values: dict  # 各均线值


@dataclass
class FiveLinesState:
    """五线谱状态数据类"""

    date: str
    is_bullish_arrangement: bool  # 多头排列
    is_bearish_arrangement: bool  # 空头排列
    is_moving_up: bool  # 均线向上发散
    is_moving_down: bool  # 均线向下发散
    price_above_all: bool  # 价格在所有均线之上
    price_below_all: bool  # 价格在所有均线之下
    ma_spread: float  # 均线发散程度


class MagicFiveLinesStrategy:
    """神奇五线谱策略实现

    核心逻辑：
    1. 五条移动平均线：MA5, MA10, MA20, MA30, MA60
    2. 多头排列：MA5 > MA10 > MA20 > MA30 > MA60（买入信号）
    3. 空头排列：MA5 < MA10 < MA20 < MA30 < MA60（卖出信号）
    4. 金叉信号：短期均线上穿长期均线
    5. 死叉信号：短期均线下穿长期均线
    6. 均线粘合后发散：预示趋势启动

    Attributes:
        ma_periods: 五条均线的周期列表（默认[5, 10, 20, 30, 60]）
        spread_threshold: 均线发散程度阈值
    """

    def __init__(self, ma_periods: List[int] = None, spread_threshold: float = 0.02):
        self.ma_periods = ma_periods or [5, 10, 20, 30, 60]
        self.spread_threshold = spread_threshold
        self.ma_names = ["ma5", "ma10", "ma20", "ma30", "ma60"]

    def calculate_moving_averages(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算所有移动平均线

        Args:
            df: 包含close列的DataFrame

        Returns:
            添加了MA列的DataFrame
        """
        df = df.copy()

        for i, period in enumerate(self.ma_periods):
            ma_name = self.ma_names[i]
            df[ma_name] = df["close"].rolling(window=period, min_periods=period).mean()

        return df

    def detect_arrangement(self, df: pd.DataFrame) -> pd.DataFrame:
        """检测均线排列状态

        Args:
            df: 包含MA列的DataFrame

        Returns:
            添加了排列标记的DataFrame
        """
        df = df.copy()

        # 多头排列：MA5 > MA10 > MA20 > MA30 > MA60
        df["bullish_arrangement"] = (
            (df["ma5"] > df["ma10"])
            & (df["ma10"] > df["ma20"])
            & (df["ma20"] > df["ma30"])
            & (df["ma30"] > df["ma60"])
        )

        # 空头排列：MA5 < MA10 < MA20 < MA30 < MA60
        df["bearish_arrangement"] = (
            (df["ma5"] < df["ma10"])
            & (df["ma10"] < df["ma20"])
            & (df["ma20"] < df["ma30"])
            & (df["ma30"] < df["ma60"])
        )

        return df

    def detect_cross_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """检测金叉死叉信号

        Args:
            df: 包含MA列的DataFrame

        Returns:
            添加了交叉信号的DataFrame
        """
        df = df.copy()

        # MA5 上穿 MA10（金叉）
        df["golden_cross_5_10"] = (df["ma5"] > df["ma10"]) & (
            df["ma5"].shift(1) <= df["ma10"].shift(1)
        )

        # MA5 下穿 MA10（死叉）
        df["death_cross_5_10"] = (df["ma5"] < df["ma10"]) & (
            df["ma5"].shift(1) >= df["ma10"].shift(1)
        )

        # MA5 上穿 MA20（更强金叉）
        df["golden_cross_5_20"] = (df["ma5"] > df["ma20"]) & (
            df["ma5"].shift(1) <= df["ma20"].shift(1)
        )

        # MA5 下穿 MA20（更强死叉）
        df["death_cross_5_20"] = (df["ma5"] < df["ma20"]) & (
            df["ma5"].shift(1) >= df["ma20"].shift(1)
        )

        # 价格突破所有均线（买入信号）
        df["break_up_all"] = (
            (df["close"] > df["ma5"])
            & (df["close"] > df["ma10"])
            & (df["close"] > df["ma20"])
            & (df["close"] > df["ma30"])
            & (df["close"] > df["ma60"])
            & (
                (df["close"].shift(1) <= df["ma5"].shift(1))
                | (df["close"].shift(1) <= df["ma20"].shift(1))
            )
        )

        # 价格跌破所有均线（卖出信号）
        df["break_down_all"] = (
            (df["close"] < df["ma5"])
            & (df["close"] < df["ma10"])
            & (df["close"] < df["ma20"])
            & (df["close"] < df["ma30"])
            & (df["close"] < df["ma60"])
            & (
                (df["close"].shift(1) >= df["ma5"].shift(1))
                | (df["close"].shift(1) >= df["ma20"].shift(1))
            )
        )

        return df

    def calculate_ma_spread(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算均线发散程度

        Args:
            df: 包含MA列的DataFrame

        Returns:
            添加了发散程度的DataFrame
        """
        df = df.copy()

        # 计算均线离散系数（标准差/均值）
        ma_values = df[self.ma_names].values
        df["ma_mean"] = np.mean(ma_values, axis=1)
        df["ma_std"] = np.std(ma_values, axis=1)
        df["ma_spread"] = df["ma_std"] / df["ma_mean"]

        # 均线粘合（发散程度低）
        df["ma_contracting"] = df["ma_spread"] < self.spread_threshold * 0.5

        # 均线发散（发散程度高）
        df["ma_diverging"] = df["ma_spread"] > self.spread_threshold

        return df

    def analyze_five_lines_state(
        self, df: pd.DataFrame, idx: int
    ) -> Optional[FiveLinesState]:
        """分析指定位置的五线谱状态

        Args:
            df: 包含完整计算的DataFrame
            idx: 索引位置

        Returns:
            FiveLinesState对象或None
        """
        if idx < max(self.ma_periods):
            return None

        row = df.iloc[idx]

        # 检查均线是否都有效
        for ma_name in self.ma_names:
            if pd.isna(row[ma_name]):
                return None

        return FiveLinesState(
            date=str(row["date"]),
            is_bullish_arrangement=bool(row.get("bullish_arrangement", False)),
            is_bearish_arrangement=bool(row.get("bearish_arrangement", False)),
            is_moving_up=(
                bool(df["ma5"].iloc[idx] > df["ma5"].iloc[idx - 1])
                if idx > 0
                else False
            ),
            is_moving_down=(
                bool(df["ma5"].iloc[idx] < df["ma5"].iloc[idx - 1])
                if idx > 0
                else False
            ),
            price_above_all=bool(
                (row["close"] > row["ma5"])
                & (row["close"] > row["ma10"])
                & (row["close"] > row["ma20"])
                & (row["close"] > row["ma30"])
                & (row["close"] > row["ma60"])
            ),
            price_below_all=bool(
                (row["close"] < row["ma5"])
                & (row["close"] < row["ma10"])
                & (row["close"] < row["ma20"])
                & (row["close"] < row["ma30"])
                & (row["close"] < row["ma60"])
            ),
            ma_spread=float(row.get("ma_spread", 0)),
        )

    def generate_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """生成完整的五线谱信号

        Args:
            df: 包含date, close列的DataFrame

        Returns:
            添加了所有信号列的DataFrame
        """
        df = self.calculate_moving_averages(df)
        df = self.detect_arrangement(df)
        df = self.detect_cross_signals(df)
        df = self.calculate_ma_spread(df)

        df["five_lines_signal"] = None
        df["five_lines_signal_type"] = None
        df["five_lines_strength"] = "normal"

        for i in range(len(df)):
            signal = None
            signal_type = None
            strength = "normal"

            # 多头排列买入信号（最强）
            if df.iloc[i]["bullish_arrangement"] and (
                not df["bullish_arrangement"].iloc[i - 1] if i > 0 else False
            ):
                signal = "buy"
                signal_type = "bullish_arrangement"
                strength = "strong"

            # 金叉买入信号
            elif df.iloc[i]["golden_cross_5_20"]:
                signal = "buy"
                signal_type = "golden_cross_5_20"
                strength = "strong"
            elif df.iloc[i]["golden_cross_5_10"]:
                signal = "buy"
                signal_type = "golden_cross_5_10"
                strength = "normal"

            # 突破所有均线买入
            elif df.iloc[i]["break_up_all"]:
                signal = "buy"
                signal_type = "break_up_all"
                strength = "normal"

            # 空头排列卖出信号（最强）
            elif df.iloc[i]["bearish_arrangement"] and (
                not df["bearish_arrangement"].iloc[i - 1] if i > 0 else False
            ):
                signal = "sell"
                signal_type = "bearish_arrangement"
                strength = "strong"

            # 死叉卖出信号
            elif df.iloc[i]["death_cross_5_20"]:
                signal = "sell"
                signal_type = "death_cross_5_20"
                strength = "strong"
            elif df.iloc[i]["death_cross_5_10"]:
                signal = "sell"
                signal_type = "death_cross_5_10"
                strength = "normal"

            # 跌破所有均线卖出
            elif df.iloc[i]["break_down_all"]:
                signal = "sell"
                signal_type = "break_down_all"
                strength = "normal"

            if signal:
                df.at[i, "five_lines_signal"] = signal
                df.at[i, "five_lines_signal_type"] = signal_type
                df.at[i, "five_lines_strength"] = strength

        return df

    def get_trade_signals(self, df: pd.DataFrame) -> List[FiveLinesSignal]:
        """获取所有交易信号列表

        Args:
            df: 包含date, close列的DataFrame

        Returns:
            交易信号列表
        """
        df_with_signals = self.generate_signals(df)
        signals = []

        for i in range(len(df_with_signals)):
            if df_with_signals.iloc[i]["five_lines_signal"] is not None:
                row = df_with_signals.iloc[i]
                ma_values = {
                    name: float(row[name]) if not pd.isna(row[name]) else None
                    for name in self.ma_names
                }

                signal = FiveLinesSignal(
                    date=str(row["date"]),
                    signal_type=str(row["five_lines_signal_type"]),
                    price=float(row["close"]),
                    strength=str(row["five_lines_strength"]),
                    description=self._generate_description(
                        str(row["five_lines_signal_type"]),
                        str(row["five_lines_strength"]),
                    ),
                    ma_values=ma_values,
                )
                signals.append(signal)

        return signals

    def _generate_description(self, signal_type: str, strength: str) -> str:
        """生成信号描述"""
        strength_desc = {"weak": "弱势", "normal": "正常", "strong": "强势"}.get(
            strength, "正常"
        )

        type_desc_map = {
            "bullish_arrangement": "五线多头排列",
            "bearish_arrangement": "五线空头排列",
            "golden_cross_5_10": "MA5上穿MA10金叉",
            "golden_cross_5_20": "MA5上穿MA20金叉",
            "death_cross_5_10": "MA5下穿MA10死叉",
            "death_cross_5_20": "MA5下穿MA20死叉",
            "break_up_all": "价格突破所有均线",
            "break_down_all": "价格跌破所有均线",
        }

        type_desc = type_desc_map.get(signal_type, signal_type)

        return f"神奇五线谱{strength_desc}{type_desc}"

    def analyze(self, df: pd.DataFrame) -> dict:
        """全面分析数据并返回结果

        Args:
            df: 包含date, close列的DataFrame

        Returns:
            分析结果字典
        """
        df_with_signals = self.generate_signals(df)
        trade_signals = self.get_trade_signals(df)

        latest_price = df_with_signals["close"].iloc[-1]
        latest_date = df_with_signals["date"].iloc[-1]

        # 获取当前五线谱状态
        current_state = self.analyze_five_lines_state(
            df_with_signals, len(df_with_signals) - 1
        )

        # 计算当前均线值
        latest_ma_values = {}
        for ma_name in self.ma_names:
            val = df_with_signals[ma_name].iloc[-1]
            latest_ma_values[ma_name] = float(val) if not pd.isna(val) else None

        # 统计信号
        bullish_arrangement_count = df_with_signals["bullish_arrangement"].sum()
        bearish_arrangement_count = df_with_signals["bearish_arrangement"].sum()

        analysis = {
            "current_status": {
                "date": str(latest_date),
                "price": float(latest_price),
                "ma_values": latest_ma_values,
                "is_bullish_arrangement": (
                    current_state.is_bullish_arrangement if current_state else False
                ),
                "is_bearish_arrangement": (
                    current_state.is_bearish_arrangement if current_state else False
                ),
                "ma_spread": current_state.ma_spread if current_state else 0,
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
                "total_signals": len(trade_signals),
                "bullish_arrangement_count": int(bullish_arrangement_count),
                "bearish_arrangement_count": int(bearish_arrangement_count),
                "golden_cross_signals": sum(
                    1 for s in trade_signals if "golden_cross" in s.signal_type
                ),
                "death_cross_signals": sum(
                    1 for s in trade_signals if "death_cross" in s.signal_type
                ),
                "break_up_signals": sum(
                    1 for s in trade_signals if s.signal_type == "break_up_all"
                ),
                "break_down_signals": sum(
                    1 for s in trade_signals if s.signal_type == "break_down_all"
                ),
            },
        }

        return analysis


def calculate_five_lines_signals(df: pd.DataFrame, **kwargs) -> pd.DataFrame:
    """计算五线谱信号的便捷函数

    Args:
        df: 包含close列的DataFrame
        **kwargs: 五线谱策略参数

    Returns:
        添加了五线谱信号列的DataFrame
    """
    strategy = MagicFiveLinesStrategy(**kwargs)
    return strategy.generate_signals(df)


if __name__ == "__main__":
    # 示例用法
    # 创建示例数据 - 模拟包含多头排列和空头排列的价格走势
    np.random.seed(42)
    dates = pd.date_range("2024-01-01", periods=100)

    # 生成价格数据：先上涨（多头排列），后下跌（空头排列）
    prices = []
    base = 100

    for i in range(100):
        if i < 40:
            # 上涨阶段，形成多头排列
            base += 0.8 + np.random.randn() * 0.3
        elif i < 60:
            # 转折阶段
            base += np.random.randn() * 0.5
        else:
            # 下跌阶段，形成空头排列
            base -= 0.7 + np.random.randn() * 0.3
        prices.append(base)

    sample_df = pd.DataFrame({"date": dates, "close": prices})

    # 运行策略
    strategy = MagicFiveLinesStrategy()
    result = strategy.analyze(sample_df)

    print("神奇五线谱策略分析结果")
    print("=" * 50)
    print(f"当前日期: {result['current_status']['date']}")
    print(f"当前价格: {result['current_status']['price']:.2f}")
    print(f"MA5: {result['current_status']['ma_values']['ma5']:.2f}")
    print(f"MA10: {result['current_status']['ma_values']['ma10']:.2f}")
    print(f"MA20: {result['current_status']['ma_values']['ma20']:.2f}")
    print(f"MA30: {result['current_status']['ma_values']['ma30']:.2f}")
    print(f"MA60: {result['current_status']['ma_values']['ma60']:.2f}")
    print(f"多头排列: {result['current_status']['is_bullish_arrangement']}")
    print(f"空头排列: {result['current_status']['is_bearish_arrangement']}")
    print(f"均线发散度: {result['current_status']['ma_spread']:.4f}")
    print(f"\n总信号数: {result['summary']['total_signals']}")
    print(f"多头排列次数: {result['summary']['bullish_arrangement_count']}")
    print(f"空头排列次数: {result['summary']['bearish_arrangement_count']}")
    print(f"金叉信号: {result['summary']['golden_cross_signals']}")
    print(f"死叉信号: {result['summary']['death_cross_signals']}")

    if result["trade_signals"]:
        print("\n最近5个交易信号:")
        for signal in result["trade_signals"][-5:]:
            print(
                f"  {signal['date']}: {signal['description']} @ {signal['price']:.2f}"
            )

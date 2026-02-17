"""测试RSI专家系统

Test cases for RSI Expert strategy.
"""
import numpy as np
import pandas as pd
import pytest

from backend.strategies.rsi_expert_strategy import calculate_rsi_signals
from backend.strategies.rsi_expert_strategy import RSIExpertStrategy


class TestRSIExpertStrategy:
    """测试RSI专家系统策略"""

    @pytest.fixture
    def sample_data(self):
        """创建测试数据"""
        np.random.seed(42)
        dates = pd.date_range("2024-01-01", periods=50)
        # 模拟震荡走势
        prices = []
        base = 100
        for i in range(50):
            if i < 20:
                base -= 1.5 + np.random.randn() * 0.5
            elif i < 35:
                base += 1.5 + np.random.randn() * 0.5
            else:
                base += np.random.randn() * 0.8
            prices.append(base)

        return pd.DataFrame({"date": dates, "close": prices})

    @pytest.fixture
    def strategy(self):
        """创建策略实例"""
        return RSIExpertStrategy()

    def test_strategy_initialization(self, strategy):
        """测试策略初始化"""
        assert strategy.short_period == 6
        assert strategy.medium_period == 12
        assert strategy.long_period == 24
        assert strategy.oversold_threshold == 30.0
        assert strategy.overbought_threshold == 70.0

    def test_calculate_rsi(self, strategy, sample_data):
        """测试RSI计算"""
        rsi = strategy.calculate_rsi(sample_data["close"], period=14)

        # 检查返回类型
        assert isinstance(rsi, pd.Series)
        assert len(rsi) == len(sample_data)

        # 检查RSI范围
        valid_rsi = rsi.dropna()
        assert all(0 <= v <= 100 for v in valid_rsi)

    def test_calculate_all_rsi(self, strategy, sample_data):
        """测试多周期RSI计算"""
        result = strategy.calculate_all_rsi(sample_data)

        # 检查返回DataFrame包含所需列
        required_columns = ["rsi_short", "rsi_medium", "rsi_long"]
        for col in required_columns:
            assert col in result.columns

    def test_detect_cross_signals(self, strategy, sample_data):
        """测试金叉死叉检测"""
        df = strategy.calculate_all_rsi(sample_data)
        result = strategy.detect_cross_signals(df)

        # 检查返回DataFrame包含所需列
        required_columns = ["golden_cross", "death_cross"]
        for col in required_columns:
            assert col in result.columns

        # 检查布尔类型
        assert result["golden_cross"].dtype == bool
        assert result["death_cross"].dtype == bool

    def test_detect_overbought_oversold(self, strategy, sample_data):
        """测试超买超卖检测"""
        df = strategy.calculate_all_rsi(sample_data)
        result = strategy.detect_overbought_oversold(df)

        # 检查返回DataFrame包含所需列
        required_columns = [
            "overbought",
            "oversold",
            "overbought_zone",
            "oversold_zone",
        ]
        for col in required_columns:
            assert col in result.columns

    def test_generate_signals(self, strategy, sample_data):
        """测试信号生成"""
        result = strategy.generate_signals(sample_data)

        # 检查返回DataFrame包含所需列
        required_columns = [
            "rsi_short",
            "rsi_signal",
            "rsi_signal_type",
            "rsi_strength",
        ]
        for col in required_columns:
            assert col in result.columns

    def test_get_trade_signals(self, strategy, sample_data):
        """测试获取交易信号"""
        signals = strategy.get_trade_signals(sample_data)

        # 检查返回类型
        assert isinstance(signals, list)

        # 检查信号对象属性
        if signals:
            signal = signals[0]
            assert hasattr(signal, "date")
            assert hasattr(signal, "signal_type")
            assert hasattr(signal, "price")
            assert hasattr(signal, "rsi_value")
            assert hasattr(signal, "strength")

    def test_analyze(self, strategy, sample_data):
        """测试全面分析功能"""
        result = strategy.analyze(sample_data)

        # 检查返回字典结构
        assert "current_status" in result
        assert "divergences" in result
        assert "trade_signals" in result
        assert "summary" in result

    def test_custom_parameters(self):
        """测试自定义参数"""
        strategy = RSIExpertStrategy(
            short_period=14,
            medium_period=21,
            long_period=28,
            oversold_threshold=20.0,
            overbought_threshold=80.0,
        )
        assert strategy.short_period == 14
        assert strategy.oversold_threshold == 20.0
        assert strategy.overbought_threshold == 80.0

    def test_convenience_function(self, sample_data):
        """测试便捷函数"""
        result = calculate_rsi_signals(sample_data)

        # 检查返回DataFrame
        assert isinstance(result, pd.DataFrame)
        assert "rsi_short" in result.columns
        assert "rsi_signal" in result.columns


class TestRSIExpertEdgeCases:
    """测试边界情况"""

    def test_empty_data(self):
        """测试空数据"""
        strategy = RSIExpertStrategy()
        df = pd.DataFrame({"date": [], "close": []})

        try:
            result = strategy.generate_signals(df)
            assert len(result) == 0
        except Exception:
            pytest.fail("Empty data should not raise exception")

    def test_insufficient_data(self):
        """测试数据不足的情况"""
        strategy = RSIExpertStrategy()
        df = pd.DataFrame(
            {"date": pd.date_range("2024-01-01", periods=3), "close": [100, 101, 102]}
        )

        try:
            result = strategy.generate_signals(df)
            assert len(result) == 3
        except Exception:
            pytest.fail("Insufficient data should not raise exception")

    def test_constant_prices(self):
        """测试价格不变的情况"""
        strategy = RSIExpertStrategy()
        df = pd.DataFrame(
            {"date": pd.date_range("2024-01-01", periods=30), "close": [100] * 30}
        )

        result = strategy.generate_signals(df)
        # 价格不变时RSI应为50或NaN
        rsi_values = result["rsi_short"].dropna()
        if len(rsi_values) > 0:
            assert all(v == 50.0 or pd.isna(v) for v in rsi_values)

    def test_market_status_judgment(self):
        """测试市场状态判断"""
        strategy = RSIExpertStrategy()
        assert strategy._judge_market_status(85) == "strong_overbought"
        assert strategy._judge_market_status(75) == "overbought"
        assert strategy._judge_market_status(65) == "bullish"
        assert strategy._judge_market_status(55) == "slightly_bullish"
        assert strategy._judge_market_status(45) == "slightly_bearish"
        assert strategy._judge_market_status(35) == "bearish"
        assert strategy._judge_market_status(25) == "oversold"
        assert strategy._judge_market_status(15) == "strong_oversold"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

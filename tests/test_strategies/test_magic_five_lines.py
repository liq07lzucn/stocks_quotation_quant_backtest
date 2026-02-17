"""测试神奇五线谱策略

Test cases for Magic Five Lines strategy.
"""
import numpy as np
import pandas as pd
import pytest

from backend.strategies.magic_five_lines_strategy import calculate_five_lines_signals
from backend.strategies.magic_five_lines_strategy import MagicFiveLinesStrategy


class TestMagicFiveLinesStrategy:
    """测试神奇五线谱策略"""

    @pytest.fixture
    def sample_data(self):
        """创建测试数据"""
        dates = pd.date_range("2024-01-01", periods=80)
        prices = []
        base = 100

        # 先上涨形成多头排列，后下跌形成空头排列
        for i in range(80):
            if i < 40:
                base += 0.8 + np.random.randn() * 0.3
            elif i < 50:
                base += np.random.randn() * 0.5
            else:
                base -= 0.7 + np.random.randn() * 0.3
            prices.append(base)

        return pd.DataFrame({"date": dates, "close": prices})

    @pytest.fixture
    def strategy(self):
        """创建策略实例"""
        return MagicFiveLinesStrategy()

    def test_strategy_initialization(self, strategy):
        """测试策略初始化"""
        assert strategy.ma_periods == [5, 10, 20, 30, 60]
        assert strategy.ma_names == ["ma5", "ma10", "ma20", "ma30", "ma60"]
        assert strategy.spread_threshold == 0.02

    def test_calculate_moving_averages(self, strategy, sample_data):
        """测试移动平均线计算"""
        result = strategy.calculate_moving_averages(sample_data)

        # 检查返回DataFrame包含所需列
        for ma_name in strategy.ma_names:
            assert ma_name in result.columns

        # 检查前period-1行应该是NaN（因为使用了min_periods=period）
        for i in range(59):  # ma60的period=60，所以前59行应该是NaN
            assert pd.isna(result["ma60"].iloc[i])

    def test_detect_arrangement(self, strategy, sample_data):
        """测试排列状态检测"""
        df = strategy.calculate_moving_averages(sample_data)
        result = strategy.detect_arrangement(df)

        # 检查返回DataFrame包含所需列
        assert "bullish_arrangement" in result.columns
        assert "bearish_arrangement" in result.columns

        # 检查布尔类型
        assert result["bullish_arrangement"].dtype == bool
        assert result["bearish_arrangement"].dtype == bool

    def test_detect_cross_signals(self, strategy, sample_data):
        """测试交叉信号检测"""
        df = strategy.calculate_moving_averages(sample_data)
        result = strategy.detect_cross_signals(df)

        # 检查返回DataFrame包含所需列
        required_columns = [
            "golden_cross_5_10",
            "death_cross_5_10",
            "golden_cross_5_20",
            "death_cross_5_20",
            "break_up_all",
            "break_down_all",
        ]
        for col in required_columns:
            assert col in result.columns

    def test_calculate_ma_spread(self, strategy, sample_data):
        """测试均线发散度计算"""
        df = strategy.calculate_moving_averages(sample_data)
        result = strategy.calculate_ma_spread(df)

        # 检查返回DataFrame包含所需列
        assert "ma_spread" in result.columns
        assert "ma_contracting" in result.columns
        assert "ma_diverging" in result.columns

    def test_analyze_five_lines_state(self, strategy, sample_data):
        """测试五线谱状态分析"""
        df = strategy.generate_signals(sample_data)

        # 测试中间位置的状态
        state = strategy.analyze_five_lines_state(df, 70)

        if state is not None:
            assert hasattr(state, "date")
            assert hasattr(state, "is_bullish_arrangement")
            assert hasattr(state, "is_bearish_arrangement")
            assert hasattr(state, "ma_spread")

    def test_generate_signals(self, strategy, sample_data):
        """测试信号生成"""
        result = strategy.generate_signals(sample_data)

        # 检查返回DataFrame包含所需列
        required_columns = [
            "ma5",
            "ma10",
            "ma20",
            "ma30",
            "ma60",
            "bullish_arrangement",
            "bearish_arrangement",
            "five_lines_signal",
            "five_lines_signal_type",
            "five_lines_strength",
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
            assert hasattr(signal, "strength")
            assert hasattr(signal, "ma_values")

    def test_analyze(self, strategy, sample_data):
        """测试全面分析功能"""
        result = strategy.analyze(sample_data)

        # 检查返回字典结构
        assert "current_status" in result
        assert "trade_signals" in result
        assert "summary" in result

        # 检查current_status
        current = result["current_status"]
        assert "date" in current
        assert "price" in current
        assert "ma_values" in current
        assert "is_bullish_arrangement" in current
        assert "is_bearish_arrangement" in current

    def test_custom_parameters(self):
        """测试自定义参数"""
        strategy = MagicFiveLinesStrategy(
            ma_periods=[3, 7, 14, 28, 56], spread_threshold=0.03
        )
        assert strategy.ma_periods == [3, 7, 14, 28, 56]
        assert strategy.spread_threshold == 0.03

    def test_convenience_function(self, sample_data):
        """测试便捷函数"""
        result = calculate_five_lines_signals(sample_data)

        # 检查返回DataFrame
        assert isinstance(result, pd.DataFrame)
        assert "ma5" in result.columns
        assert "five_lines_signal" in result.columns


class TestMagicFiveLinesEdgeCases:
    """测试边界情况"""

    def test_empty_data(self):
        """测试空数据"""
        strategy = MagicFiveLinesStrategy()
        df = pd.DataFrame({"date": [], "close": []})

        try:
            result = strategy.generate_signals(df)
            assert len(result) == 0
        except Exception:
            pytest.fail("Empty data should not raise exception")

    def test_insufficient_data(self):
        """测试数据不足的情况"""
        strategy = MagicFiveLinesStrategy()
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
        strategy = MagicFiveLinesStrategy()
        df = pd.DataFrame(
            {"date": pd.date_range("2024-01-01", periods=80), "close": [100] * 80}
        )

        result = strategy.generate_signals(df)

        # 价格不变时所有均线应该相等
        valid_rows = result.dropna()
        if len(valid_rows) > 0:
            for _, row in valid_rows.iterrows():
                ma_values = [row[name] for name in strategy.ma_names]
                assert all(v == ma_values[0] for v in ma_values)

    def test_clear_bullish_arrangement(self):
        """测试明确的多头排列"""
        strategy = MagicFiveLinesStrategy()

        # 创建明确的多头排列数据
        df = pd.DataFrame(
            {
                "date": pd.date_range("2024-01-01", periods=70),
                "close": list(range(100, 170)),
            }
        )

        result = strategy.generate_signals(df)

        # 应该有多头排列
        assert result["bullish_arrangement"].any()

    def test_clear_bearish_arrangement(self):
        """测试明确的空头排列"""
        strategy = MagicFiveLinesStrategy()

        # 创建明确的空头排列数据
        df = pd.DataFrame(
            {
                "date": pd.date_range("2024-01-01", periods=70),
                "close": list(range(170, 100, -1)),
            }
        )

        result = strategy.generate_signals(df)

        # 应该有空头排列
        assert result["bearish_arrangement"].any()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

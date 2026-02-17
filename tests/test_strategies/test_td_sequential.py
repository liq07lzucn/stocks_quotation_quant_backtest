"""测试神奇九转策略

Test cases for TD Sequential strategy.
"""
import numpy as np
import pandas as pd
import pytest

from backend.strategies.td_sequential_strategy import calculate_td_scores
from backend.strategies.td_sequential_strategy import TDSequentialStrategy


class TestTDSequentialStrategy:
    """测试TD Sequential策略"""

    @pytest.fixture
    def sample_data(self):
        """创建测试数据"""
        dates = pd.date_range("2024-01-01", periods=20)
        # 模拟连续下跌形成买入结构
        prices = [
            100,
            99,
            98,
            97,
            96,
            95,
            94,
            93,
            92,
            91,
            92,
            93,
            94,
            95,
            96,
            97,
            98,
            99,
            100,
            101,
        ]
        return pd.DataFrame({"date": dates, "close": prices})

    @pytest.fixture
    def strategy(self):
        """创建策略实例"""
        return TDSequentialStrategy()

    def test_strategy_initialization(self, strategy):
        """测试策略初始化"""
        assert strategy.setup_period == 9
        assert strategy.comparison_period == 4

    def test_calculate_td_buy_setup(self, strategy, sample_data):
        """测试买入结构计算"""
        closes = sample_data["close"].tolist()
        buy_setup = strategy.calculate_td_buy_setup(closes)

        # 检查返回类型
        assert isinstance(buy_setup, list)
        assert len(buy_setup) == len(closes)

        # 检查计数逻辑
        # 前4天应该是0（comparison_period=4）
        assert all(x == 0 for x in buy_setup[:4])

    def test_calculate_td_sell_setup(self, strategy, sample_data):
        """测试卖出结构计算"""
        closes = sample_data["close"].tolist()
        sell_setup = strategy.calculate_td_sell_setup(closes)

        assert isinstance(sell_setup, list)
        assert len(sell_setup) == len(closes)

    def test_generate_signals(self, strategy, sample_data):
        """测试信号生成"""
        result = strategy.generate_signals(sample_data)

        # 检查返回DataFrame包含所需列
        required_columns = ["td_buy_count", "td_sell_count", "td_signal", "td_strength"]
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

    def test_analyze(self, strategy, sample_data):
        """测试全面分析功能"""
        result = strategy.analyze(sample_data)

        # 检查返回字典结构
        assert "current_status" in result
        assert "structures" in result
        assert "trade_signals" in result
        assert "summary" in result

        # 检查current_status
        current = result["current_status"]
        assert "date" in current
        assert "price" in current
        assert "buy_count" in current
        assert "sell_count" in current

    def test_custom_parameters(self):
        """测试自定义参数"""
        strategy = TDSequentialStrategy(setup_period=13, comparison_period=6)
        assert strategy.setup_period == 13
        assert strategy.comparison_period == 6

    def test_convenience_function(self, sample_data):
        """测试便捷函数"""
        result = calculate_td_scores(sample_data)

        # 检查返回DataFrame
        assert isinstance(result, pd.DataFrame)
        assert "td_buy_count" in result.columns
        assert "td_sell_count" in result.columns


class TestTDSequentialEdgeCases:
    """测试边界情况"""

    def test_empty_data(self):
        """测试空数据"""
        strategy = TDSequentialStrategy()
        df = pd.DataFrame({"date": [], "close": []})

        # 应该能处理空数据而不抛出异常
        try:
            result = strategy.generate_signals(df)
            assert len(result) == 0
        except Exception:
            pytest.fail("Empty data should not raise exception")

    def test_insufficient_data(self):
        """测试数据不足的情况"""
        strategy = TDSequentialStrategy()
        df = pd.DataFrame(
            {"date": pd.date_range("2024-01-01", periods=3), "close": [100, 101, 102]}
        )

        # 应该能处理而不抛出异常
        try:
            result = strategy.generate_signals(df)
            assert len(result) == 3
        except Exception:
            pytest.fail("Insufficient data should not raise exception")

    def test_constant_prices(self):
        """测试价格不变的情况"""
        strategy = TDSequentialStrategy()
        df = pd.DataFrame(
            {"date": pd.date_range("2024-01-01", periods=20), "close": [100] * 20}
        )

        result = strategy.generate_signals(df)
        # 价格不变时不应有信号
        buy_count = result["td_buy_count"].sum()
        sell_count = result["td_sell_count"].sum()
        assert buy_count == 0
        assert sell_count == 0

    def test_single_direction_trend(self):
        """测试单边趋势"""
        strategy = TDSequentialStrategy()

        # 连续上涨
        df_up = pd.DataFrame(
            {
                "date": pd.date_range("2024-01-01", periods=15),
                "close": list(range(100, 115)),
            }
        )
        result_up = strategy.generate_signals(df_up)

        # 应该有卖出结构计数
        assert result_up["td_sell_count"].sum() > 0

        # 连续下跌
        df_down = pd.DataFrame(
            {
                "date": pd.date_range("2024-01-01", periods=15),
                "close": list(range(115, 100, -1)),
            }
        )
        result_down = strategy.generate_signals(df_down)

        # 应该有买入结构计数
        assert result_down["td_buy_count"].sum() > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

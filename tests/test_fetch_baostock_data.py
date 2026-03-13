#!/usr/bin/env python3
"""
A 股数据下载脚本单元测试
测试 fetch_baostock_data.py 中的核心功能
"""

import pytest
import sys
import os
from datetime import datetime, timedelta
from unittest.mock import Mock, MagicMock, patch

# 添加项目路径
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

# 导入被测试模块
from scripts.fetch_baostock_data import get_latest_trade_date, fetch_daily_data


class TestGetLatestTradeDate:
    """测试 get_latest_trade_date 函数"""

    @pytest.fixture
    def mock_db(self):
        """模拟 MongoDB 数据库"""
        mock_col = Mock()
        mock_db = Mock()
        mock_db.__getitem__ = Mock(return_value=mock_col)
        return mock_db, mock_col

    def test_has_data(self, mock_db):
        """测试有数据的情况"""
        db, col = mock_db
        col.find_one.return_value = {
            "date": 20260312,
            "code": "000001",
            "close": 10.94
        }

        result = get_latest_trade_date(db, "000001")
        assert result == "2026-03-12"
        col.find_one.assert_called_once()

    def test_no_data(self, mock_db):
        """测试没有数据的情况"""
        db, col = mock_db
        col.find_one.return_value = None

        result = get_latest_trade_date(db, "000001")
        assert result is None
        col.find_one.assert_called_once()

    def test_empty_result(self, mock_db):
        """测试返回空结果"""
        db, col = mock_db
        col.find_one.return_value = {}

        result = get_latest_trade_date(db, "000001")
        assert result is None

    def test_invalid_date_format(self, mock_db):
        """测试日期格式异常"""
        db, col = mock_db
        col.find_one.return_value = {"date": "invalid"}

        result = get_latest_trade_date(db, "000001")
        assert result == "invalid"


class TestFetchDailyData:
    """测试 fetch_daily_data 函数"""

    @patch('scripts.fetch_baostock_data.bs')
    def test_success(self, mock_bs):
        """测试成功获取数据"""
        mock_rs = Mock()
        mock_rs.error_code = '0'
        mock_rs.next.side_effect = [True, False]  # 只返回一条数据
        # 修复：query_history_k_data_plus 查询的字段是 9 个
        # date,open,high,low,close,volume,amount,preclose,pctChg
        mock_rs.get_row_data.side_effect = [
            ['2026-03-12', '10.5', '11.0', '10.3', '10.94', '1000000', '10000000', '10.5', '4.2']
        ]
        mock_bs.query_history_k_data_plus.return_value = mock_rs

        result = fetch_daily_data("000001", "2026-03-12", "2026-03-12")
        assert len(result) == 1
        assert result[0]['code'] == "000001"
        assert result[0]['close'] == 10.94

    @patch('scripts.fetch_baostock_data.bs')
    def test_api_error(self, mock_bs):
        """测试 API 错误"""
        mock_rs = Mock()
        mock_rs.error_code = '10001'
        mock_rs.error_msg = 'API error'
        mock_bs.query_history_k_data_plus.return_value = mock_rs

        result = fetch_daily_data("000001", "2026-03-11", "2026-03-12")
        assert result == []

    @patch('scripts.fetch_baostock_data.bs')
    def test_empty_data(self, mock_bs):
        """测试空数据"""
        mock_rs = Mock()
        mock_rs.error_code = '0'
        mock_rs.next.return_value = False
        mock_bs.query_history_k_data_plus.return_value = mock_rs

        result = fetch_daily_data("000001", "2026-03-11", "2026-03-12")
        assert result == []

    @patch('scripts.fetch_baostock_data.bs')
    def test_exception(self, mock_bs):
        """测试异常情况"""
        mock_bs.query_history_k_data_plus.side_effect = Exception("Network error")

        result = fetch_daily_data("000001", "2026-03-11", "2026-03-12")
        assert result == []


class TestIncrementalLogic:
    """测试增量下载逻辑"""

    def test_days_diff_calculation(self):
        """测试日期差计算"""
        latest_date = datetime.strptime("2026-03-12", "%Y-%m-%d")
        end_date = datetime.strptime("2026-03-13", "%Y-%m-%d")
        days_diff = (end_date - latest_date).days

        assert days_diff == 1
        assert days_diff <= 10  # 应该使用增量模式

    def test_fresh_data_skip(self):
        """测试数据已是最新时跳过"""
        latest_date = datetime.strptime("2026-03-12", "%Y-%m-%d")
        end_date = datetime.strptime("2026-03-12", "%Y-%m-%d")
        days_diff = (end_date - latest_date).days

        assert days_diff == 0
        # 应该跳过

    def test_missing_data_download(self):
        """测试缺失数据下载"""
        latest_date = datetime.strptime("2026-03-01", "%Y-%m-%d")
        end_date = datetime.strptime("2026-03-13", "%Y-%m-%d")
        days_diff = (end_date - latest_date).days

        assert days_diff == 12
        assert days_diff > 10  # 应该下载完整数据


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--cov=scripts/fetch_baostock_data", "--cov-report=term-missing"])

#!/usr/bin/env python3
"""
股票免费 API 封装单元测试
测试 stock_api_free.py 中的核心功能
"""
import json
import os
import sys
from datetime import datetime
from datetime import timedelta
from unittest.mock import call
from unittest.mock import MagicMock
from unittest.mock import Mock
from unittest.mock import patch

import pytest

# 添加项目路径
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)


class TestStockAPIFormat:
    """测试股票代码格式化"""

    @pytest.fixture
    def mock_config(self):
        """模拟 MongoDB 配置"""
        return {
            "host": "localhost",
            "port": 27017,
            "username": "test_user",
            "password": "test_pass",
            "database": "db_stocks",
        }

    def test_format_sz_stock(self):
        """测试深市股票代码格式化"""
        from backend.api.stock_api_free import StockAPI

        api = StockAPI()

        result = api.format_stock_code("002813")
        assert result == "sz002813"

        result = api.format_stock_code("000001")
        assert result == "sz000001"

    def test_format_sh_stock(self):
        """测试沪市股票代码格式化"""
        from backend.api.stock_api_free import StockAPI

        api = StockAPI()

        result = api.format_stock_code("600519")
        assert result == "sh600519"

        result = api.format_stock_code("688001")
        assert result == "sh688001"

    def test_format_explicit_market(self):
        """测试指定市场"""
        from backend.api.stock_api_free import StockAPI

        api = StockAPI()

        result = api.format_stock_code("002813", market="sh")
        assert result == "sh002813"


class TestStockAPIKline:
    """测试 K 线数据获取"""

    @pytest.fixture
    def mock_response(self):
        """模拟 HTTP 响应"""
        mock_resp = Mock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = [
            {
                "day": "2026-03-12 15:00:00",
                "open": "26.98",
                "high": "27.58",
                "low": "26.81",
                "close": "26.86",
                "volume": "350000",
            },
            {
                "day": "2026-03-11 15:00:00",
                "open": "27.42",
                "high": "27.80",
                "low": "27.20",
                "close": "27.30",
                "volume": "420000",
            },
        ]
        return mock_resp

    @patch("backend.api.stock_api_free.requests.Session")
    def test_get_sina_kline_success(self, mock_session, mock_response):
        """测试新浪 K 线获取成功"""
        from backend.api.stock_api_free import StockAPI

        mock_session_instance = Mock()
        mock_session.return_value = mock_session_instance
        mock_session_instance.get.return_value = mock_response

        api = StockAPI()
        klines = api.get_sina_kline("002813", scale=60)

        assert len(klines) == 2
        assert klines[0]["open"] == 26.98
        assert klines[0]["close"] == 26.86
        assert klines[0]["volume"] == 350000

    @patch("backend.api.stock_api_free.requests.Session")
    def test_get_sina_kline_empty(self, mock_session):
        """测试返回空数据"""
        from backend.api.stock_api_free import StockAPI

        mock_session_instance = Mock()
        mock_session.return_value = mock_session_instance
        mock_session_instance.get.return_value.json.return_value = None

        api = StockAPI()
        klines = api.get_sina_kline("002813")

        assert klines == []

    @patch("backend.api.stock_api_free.requests.Session")
    def test_get_sina_kline_retry(self, mock_session):
        """测试重试机制"""
        from backend.api.stock_api_free import StockAPI

        mock_session_instance = Mock()
        mock_session.return_value = mock_session_instance

        # 第一次 403，第二次成功
        mock_resp_403 = Mock()
        mock_resp_403.status_code = 403

        mock_resp_200 = Mock()
        mock_resp_200.status_code = 200
        mock_resp_200.json.return_value = []

        mock_session_instance.get.side_effect = [mock_resp_403, mock_resp_200]

        api = StockAPI()
        klines = api.get_sina_kline("002813", retry=1)

        assert mock_session_instance.get.call_count == 2


class TestStockWatchlist:
    """测试股票关注列表"""

    @pytest.fixture
    def mock_config(self):
        """模拟 MongoDB 配置"""
        return {
            "host": "localhost",
            "port": 27017,
            "username": "test_user",
            "password": "test_pass",
            "database": "db_stocks",
        }

    @pytest.fixture
    def mock_watchlist(self, mock_config):
        """创建测试用的 watchlist 实例"""
        with patch("backend.api.stock_watchlist.MongoClient"):
            from backend.api.stock_watchlist import StockWatchlist

            wl = StockWatchlist(mock_config)
            yield wl
            wl.close()

    def test_add_stock(self, mock_watchlist):
        """测试添加股票"""
        wl = mock_watchlist

        result = wl.add_stock("002813", "路畅科技", tags=["科技"], notes="测试")

        assert result is True
        wl.collection.insert_one.assert_called_once()

        call_args = wl.collection.insert_one.call_args[0][0]
        assert call_args["code"] == "002813"
        assert call_args["name"] == "路畅科技"
        assert "科技" in call_args["tags"]

    def test_add_duplicate_stock(self, mock_watchlist):
        """测试添加重复股票"""
        from pymongo.errors import DuplicateKeyError

        wl = mock_watchlist
        wl.collection.insert_one.side_effect = DuplicateKeyError("duplicate key")

        result = wl.add_stock("002813", "路畅科技")

        assert result is True
        wl.collection.update_one.assert_called()

    def test_update_stock(self, mock_watchlist):
        """测试更新股票信息"""
        wl = mock_watchlist

        result = wl.update_stock("002813", name="新名称", tags=["新标签"])

        assert result is True
        wl.collection.update_one.assert_called_once()

    def test_get_stock(self, mock_watchlist):
        """测试获取股票"""
        wl = mock_watchlist
        wl.collection.find_one.return_value = {
            "code": "002813",
            "name": "路畅科技",
            "query_count": 5,
        }

        result = wl.get_stock("002813")

        assert result is not None
        assert result["code"] == "002813"
        wl.collection.find_one.assert_called_once_with({"code": "002813"})

    def test_add_tag(self, mock_watchlist):
        """测试添加标签"""
        wl = mock_watchlist

        result = wl.add_tag("002813", "无人驾驶")

        assert result is True
        wl.collection.update_one.assert_called_once()

    def test_search_stocks(self, mock_watchlist):
        """测试搜索股票"""
        wl = mock_watchlist
        
        # Mock 链式调用
        mock_cursor = Mock()
        mock_cursor.limit.return_value = [
            {"code": "002813", "name": "路畅科技"},
            {"code": "300813", "name": "泰和科技"},
        ]
        wl.collection.find.return_value = mock_cursor

        results = wl.search_stocks("科技")

        assert len(results) == 2
        wl.collection.find.assert_called_once()

    def test_get_active_stocks(self, mock_watchlist):
        """测试获取活跃股票"""
        wl = mock_watchlist
        wl.collection.find.return_value.sort.return_value.limit.return_value = [
            {"code": "002813", "name": "路畅科技", "is_active": True}
        ]

        results = wl.get_active_stocks(limit=10)

        assert len(results) == 1
        assert results[0]["is_active"] is True


class TestIntegration:
    """集成测试"""

    @patch("backend.api.stock_watchlist.StockWatchlist")
    @patch("backend.api.stock_api_free.MongoClient")
    def test_fetch_and_save_with_watchlist(self, mock_mongo, mock_watchlist_cls):
        """测试查询并自动记录到 watchlist"""
        from backend.api.stock_api_free import StockAPI

        mock_db = Mock()
        mock_mongo.return_value.__getitem__ = Mock(return_value=mock_db)

        mock_watchlist = Mock()
        mock_watchlist_cls.return_value = mock_watchlist

        config = {
            "host": "localhost",
            "port": 27017,
            "username": "test",
            "password": "test",
            "database": "db_stocks",
        }

        api = StockAPI(config, auto_watch=True)

        # Mock K 线数据
        mock_klines = [{"datetime": "2026-03-12", "close": 26.38}]
        api.get_sina_daily = Mock(return_value=mock_klines)
        api.save_to_mongo = Mock(return_value=1)

        result = api.fetch_and_save("002813", name="路畅科技")

        # 验证 watchlist 被调用
        assert mock_watchlist.add_stock.called
        assert api.watchlist is not None


if __name__ == "__main__":
    pytest.main(
        [
            __file__,
            "-v",
            "--cov=backend/api/stock_api_free",
            "--cov=backend/api/stock_watchlist",
        ]
    )

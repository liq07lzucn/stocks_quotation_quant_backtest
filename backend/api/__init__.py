"""
Backend API module.
"""
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from backend.api.app import create_app
# 使用 MongoDB 适配层
from backend.api.database_mongodb import (
    stocks_table,
    signals_table,
    strategies_table,
    backtest_results_table,
    settings_table,
)

__all__ = [
    "create_app",
    "stocks_table",
    "signals_table",
    "strategies_table",
    "backtest_results_table",
    "settings_table",
]

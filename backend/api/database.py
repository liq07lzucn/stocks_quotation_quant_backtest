"""
TinyDB database configuration and initialization.
"""
import os
from typing import Optional

from tinydb import Query
from tinydb import TinyDB

# Database file path
DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "database.json"
)

# Ensure data directory exists
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

# Initialize TinyDB
db = TinyDB(DB_PATH)

# Table definitions
stocks_table = db.table("stocks")
signals_table = db.table("signals")
strategies_table = db.table("strategies")
backtest_results_table = db.table("backtest_results")
settings_table = db.table("settings")


# Initialize default settings if empty
def init_default_settings():
    """Initialize default settings if not exist."""
    if len(settings_table) == 0:
        settings_table.insert(
            {
                "id": "default",
                "database": {"type": "tinydb", "path": DB_PATH},
                "api_keys": {"tushare_token": ""},
                "notifications": {
                    "email_enabled": True,
                    "webhook_enabled": False,
                    "webhook_url": "",
                },
                "data_sources": {
                    "tushare": True,
                    "baostock": True,
                    "easyquotation": True,
                },
            }
        )


def init_default_strategies():
    """Initialize default strategies if empty."""
    if len(strategies_table) == 0:
        # TD Sequential
        strategies_table.insert(
            {
                "id": "td_sequential",
                "name": "TD Sequential",
                "type": "神奇九转",
                "status": "stopped",
                "params": {"setup_period": 9, "comparison_period": 4},
                "created_at": "2024-01-01T00:00:00",
            }
        )
        # RSI Expert
        strategies_table.insert(
            {
                "id": "rsi_expert",
                "name": "RSI Expert",
                "type": "RSI专家",
                "status": "stopped",
                "params": {"rsi_period": 14, "overbought": 70, "oversold": 30},
                "created_at": "2024-01-01T00:00:00",
            }
        )
        # Magic Five Lines
        strategies_table.insert(
            {
                "id": "magic_five_lines",
                "name": "Magic Five Lines",
                "type": "五线谱",
                "status": "stopped",
                "params": {"ma5": 5, "ma10": 10, "ma20": 20, "ma30": 30, "ma60": 60},
                "created_at": "2024-01-01T00:00:00",
            }
        )


# Initialize on import
init_default_settings()
init_default_strategies()

# Query helpers
Stock = Query()
Signal = Query()
Strategy = Query()
BacktestResult = Query()
Setting = Query()

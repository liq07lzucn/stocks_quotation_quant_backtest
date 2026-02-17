"""策略模块

提供量化交易策略的实现和回测功能。

Available modules:
    - td_sequential_strategy: 神奇九转策略 (TD Sequential)
    - rsi_expert_strategy: RSI专家系统
    - magic_five_lines_strategy: 神奇五线谱
"""
from .magic_five_lines_backtester import BacktestResult as FiveLinesBacktestResult
from .magic_five_lines_backtester import MagicFiveLinesBacktester
from .magic_five_lines_backtester import run_five_lines_backtest
from .magic_five_lines_backtester import Trade as FiveLinesTrade
from .magic_five_lines_strategy import calculate_five_lines_signals
from .magic_five_lines_strategy import FiveLinesSignal
from .magic_five_lines_strategy import FiveLinesState
from .magic_five_lines_strategy import MagicFiveLinesStrategy
from .rsi_backtester import BacktestResult as RSIBacktestResult
from .rsi_backtester import RSIExpertBacktester
from .rsi_backtester import run_rsi_backtest
from .rsi_backtester import Trade as RSITrade
from .rsi_expert_strategy import calculate_rsi_signals
from .rsi_expert_strategy import RSIDivergence
from .rsi_expert_strategy import RSIExpertStrategy
from .rsi_expert_strategy import RSISignal
from .td_backtester import BacktestResult
from .td_backtester import run_td_backtest
from .td_backtester import TDSequentialBacktester
from .td_backtester import Trade
from .td_sequential_strategy import calculate_td_scores
from .td_sequential_strategy import TDSequentialStrategy
from .td_sequential_strategy import TDStructure
from .td_sequential_strategy import TDTradeSignal

__all__ = [
    # 神奇九转策略
    "TDSequentialStrategy",
    "TDSequentialBacktester",
    "TDStructure",
    "TDTradeSignal",
    "calculate_td_scores",
    "run_td_backtest",
    # RSI专家系统
    "RSIExpertStrategy",
    "RSIExpertBacktester",
    "RSISignal",
    "RSIDivergence",
    "calculate_rsi_signals",
    "run_rsi_backtest",
    # 神奇五线谱
    "MagicFiveLinesStrategy",
    "MagicFiveLinesBacktester",
    "FiveLinesSignal",
    "FiveLinesState",
    "calculate_five_lines_signals",
    "run_five_lines_backtest",
    # 通用数据类
    "Trade",
    "BacktestResult",
]

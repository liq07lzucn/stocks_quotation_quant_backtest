"""RSI 专家系统策略回测模块

提供基于RSI专家系统的回测功能，包括信号生成、交易执行和绩效分析。
"""
from dataclasses import dataclass
from dataclasses import field
from typing import List
from typing import Optional

import pandas as pd

from .rsi_expert_strategy import RSIExpertStrategy
from .rsi_expert_strategy import RSISignal


@dataclass
class Trade:
    """交易记录"""

    entry_date: str
    entry_price: float
    exit_date: Optional[str] = None
    exit_price: Optional[float] = None
    trade_type: str = ""  # 'long' 或 'short'
    quantity: int = 100
    pnl: float = 0.0
    pnl_pct: float = 0.0
    status: str = "open"  # 'open' 或 'closed'
    exit_reason: str = ""  # 平仓原因


@dataclass
class BacktestResult:
    """回测结果"""

    initial_capital: float
    final_capital: float
    total_return: float
    total_return_pct: float
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    avg_profit: float
    avg_loss: float
    profit_factor: float
    max_drawdown: float
    max_drawdown_pct: float
    trades: List[Trade] = field(default_factory=list)
    daily_returns: pd.DataFrame = field(default_factory=pd.DataFrame)


class RSIExpertBacktester:
    """RSI专家系统回测器

    Attributes:
        initial_capital: 初始资金
        position_size: 每次交易仓位（手数）
        commission_rate: 手续费率
        stop_loss_pct: 止损百分比
        take_profit_pct: 止盈百分比
        use_rsi_exit: 是否使用RSI信号平仓
    """

    def __init__(
        self,
        initial_capital: float = 100000.0,
        position_size: int = 100,
        commission_rate: float = 0.001,
        stop_loss_pct: Optional[float] = None,
        take_profit_pct: Optional[float] = None,
        use_rsi_exit: bool = True,
    ):
        self.initial_capital = initial_capital
        self.position_size = position_size
        self.commission_rate = commission_rate
        self.stop_loss_pct = stop_loss_pct
        self.take_profit_pct = take_profit_pct
        self.use_rsi_exit = use_rsi_exit
        self.strategy = RSIExpertStrategy()

    def run_backtest(
        self, df: pd.DataFrame, holding_period: Optional[int] = None
    ) -> BacktestResult:
        """运行回测

        Args:
            df: 包含date, close, open, high, low的DataFrame
            holding_period: 最大持仓天数（可选）

        Returns:
            BacktestResult对象
        """
        df = df.copy()
        df = self.strategy.generate_signals(df)

        trades: List[Trade] = []
        current_trade: Optional[Trade] = None
        capital = self.initial_capital
        equity_curve = []

        for i in range(len(df)):
            date = df.iloc[i]["date"]
            close_price = df.iloc[i]["close"]
            signal = df.iloc[i]["rsi_signal"]
            signal_type = df.iloc[i]["rsi_signal_type"]
            rsi_value = df.iloc[i]["rsi_short"]

            # 检查是否有持仓
            if current_trade is not None:
                trade = current_trade
                entry_idx = df[df["date"] == trade.entry_date].index[0]
                days_held = i - entry_idx

                # 检查平仓条件
                should_close = False
                exit_price = close_price
                exit_reason = ""

                # 1. RSI信号平仓（买入后遇到卖出信号）
                if self.use_rsi_exit:
                    if trade.trade_type == "long" and signal == "sell":
                        should_close = True
                        exit_reason = f"RSI_{signal_type}"

                # 2. 止损
                if self.stop_loss_pct is not None:
                    stop_price = trade.entry_price * (1 - self.stop_loss_pct)
                    if close_price <= stop_price:
                        should_close = True
                        exit_price = stop_price
                        exit_reason = "stop_loss"

                # 3. 止盈
                if self.take_profit_pct is not None:
                    target_price = trade.entry_price * (1 + self.take_profit_pct)
                    if close_price >= target_price:
                        should_close = True
                        exit_price = target_price
                        exit_reason = "take_profit"

                # 4. RSI超买区反向信号（多头持仓且RSI严重超买）
                if trade.trade_type == "long" and rsi_value > 75:
                    should_close = True
                    exit_reason = "rsi_overbought_exit"

                # 5. 持仓时间限制
                if holding_period is not None and days_held >= holding_period:
                    should_close = True
                    exit_reason = "time_exit"

                if should_close:
                    # 平仓
                    trade.exit_date = str(date)
                    trade.exit_price = exit_price
                    trade.status = "closed"
                    trade.exit_reason = exit_reason

                    # 计算盈亏
                    commission = (
                        (trade.entry_price + exit_price)
                        * self.commission_rate
                        * trade.quantity
                    )
                    trade.pnl = (
                        exit_price - trade.entry_price
                    ) * trade.quantity - commission
                    trade.pnl_pct = (
                        (exit_price - trade.entry_price) / trade.entry_price * 100
                    )

                    capital += trade.pnl
                    trades.append(trade)
                    current_trade = None

            # 开新仓（买入信号且无持仓）
            elif signal == "buy" and current_trade is None:
                # 只在RSI处于合理区间时开仓
                if rsi_value < 60:  # 避免追高
                    entry_price = close_price
                    trade = Trade(
                        entry_date=str(date),
                        entry_price=entry_price,
                        trade_type="long",
                        quantity=self.position_size,
                        status="open",
                    )
                    current_trade = trade

            # 记录权益曲线
            if current_trade is not None:
                unrealized_pnl = (
                    close_price - current_trade.entry_price
                ) * current_trade.quantity
                current_equity = capital + unrealized_pnl
            else:
                current_equity = capital

            equity_curve.append(
                {
                    "date": date,
                    "equity": current_equity,
                    "price": close_price,
                    "rsi": rsi_value,
                }
            )

        # 处理最后一笔未平仓交易
        if current_trade is not None and current_trade.status == "open":
            last_price = df.iloc[-1]["close"]
            last_date = df.iloc[-1]["date"]
            current_trade.exit_date = str(last_date)
            current_trade.exit_price = last_price
            current_trade.status = "closed"
            current_trade.exit_reason = "end_of_data"

            commission = (
                (current_trade.entry_price + last_price)
                * self.commission_rate
                * current_trade.quantity
            )
            current_trade.pnl = (
                last_price - current_trade.entry_price
            ) * current_trade.quantity - commission
            current_trade.pnl_pct = (
                (last_price - current_trade.entry_price)
                / current_trade.entry_price
                * 100
            )
            trades.append(current_trade)
            capital = self.initial_capital + sum(t.pnl for t in trades)

        # 计算绩效指标
        equity_df = pd.DataFrame(equity_curve)
        result = self._calculate_metrics(trades, equity_df, capital)

        return result

    def _calculate_metrics(
        self, trades: List[Trade], equity_df: pd.DataFrame, final_capital: float
    ) -> BacktestResult:
        """计算回测绩效指标"""
        total_trades = len(trades)

        if total_trades == 0:
            return BacktestResult(
                initial_capital=self.initial_capital,
                final_capital=final_capital,
                total_return=0.0,
                total_return_pct=0.0,
                total_trades=0,
                winning_trades=0,
                losing_trades=0,
                win_rate=0.0,
                avg_profit=0.0,
                avg_loss=0.0,
                profit_factor=0.0,
                max_drawdown=0.0,
                max_drawdown_pct=0.0,
                trades=trades,
                daily_returns=equity_df,
            )

        winning_trades = [t for t in trades if t.pnl > 0]
        losing_trades = [t for t in trades if t.pnl <= 0]

        total_profit = sum(t.pnl for t in winning_trades)
        total_loss = abs(sum(t.pnl for t in losing_trades))

        # 计算最大回撤
        equity_df["peak"] = equity_df["equity"].expanding().max()
        equity_df["drawdown"] = equity_df["equity"] - equity_df["peak"]
        equity_df["drawdown_pct"] = equity_df["drawdown"] / equity_df["peak"] * 100

        max_drawdown = equity_df["drawdown"].min()
        max_drawdown_pct = equity_df["drawdown_pct"].min()

        total_return = final_capital - self.initial_capital
        total_return_pct = (final_capital / self.initial_capital - 1) * 100

        result = BacktestResult(
            initial_capital=self.initial_capital,
            final_capital=final_capital,
            total_return=total_return,
            total_return_pct=total_return_pct,
            total_trades=total_trades,
            winning_trades=len(winning_trades),
            losing_trades=len(losing_trades),
            win_rate=(
                len(winning_trades) / total_trades * 100 if total_trades > 0 else 0
            ),
            avg_profit=total_profit / len(winning_trades) if winning_trades else 0,
            avg_loss=total_loss / len(losing_trades) if losing_trades else 0,
            profit_factor=total_profit / total_loss if total_loss > 0 else float("inf"),
            max_drawdown=float(max_drawdown),
            max_drawdown_pct=float(max_drawdown_pct),
            trades=trades,
            daily_returns=equity_df,
        )

        return result

    def generate_report(self, result: BacktestResult) -> str:
        """生成回测报告

        Args:
            result: BacktestResult对象

        Returns:
            格式化报告字符串
        """
        report = []
        report.append("=" * 60)
        report.append("RSI 专家系统回测报告")
        report.append("=" * 60)
        report.append(f"初始资金: {result.initial_capital:,.2f}")
        report.append(f"最终资金: {result.final_capital:,.2f}")
        report.append(f"总收益率: {result.total_return_pct:.2f}%")
        report.append(f"总盈亏额: {result.total_return:,.2f}")
        report.append("-" * 60)
        report.append("交易统计")
        report.append("-" * 60)
        report.append(f"总交易次数: {result.total_trades}")
        report.append(f"盈利次数: {result.winning_trades}")
        report.append(f"亏损次数: {result.losing_trades}")
        report.append(f"胜率: {result.win_rate:.2f}%")
        report.append(f"平均盈利: {result.avg_profit:,.2f}")
        report.append(f"平均亏损: {result.avg_loss:,.2f}")
        report.append(f"盈亏比: {result.profit_factor:.2f}")
        report.append("-" * 60)
        report.append("风险指标")
        report.append("-" * 60)
        report.append(f"最大回撤: {result.max_drawdown:,.2f}")
        report.append(f"最大回撤率: {result.max_drawdown_pct:.2f}%")
        report.append("=" * 60)

        if result.trades:
            report.append("\n详细交易记录:")
            report.append("-" * 60)
            for i, trade in enumerate(result.trades, 1):
                report.append(f"\n交易 #{i}")
                report.append(f"  入场: {trade.entry_date} @ {trade.entry_price:.2f}")
                report.append(f"  出场: {trade.exit_date} @ {trade.exit_price:.2f}")
                report.append(f"  盈亏: {trade.pnl:,.2f} ({trade.pnl_pct:.2f}%)")
                report.append(f"  原因: {trade.exit_reason}")

        return "\n".join(report)


def run_rsi_backtest(
    df: pd.DataFrame, initial_capital: float = 100000.0, **kwargs
) -> BacktestResult:
    """便捷函数：运行RSI专家系统回测

    Args:
        df: 价格数据DataFrame
        initial_capital: 初始资金
        **kwargs: 其他回测参数

    Returns:
        BacktestResult对象
    """
    backtester = RSIExpertBacktester(initial_capital=initial_capital, **kwargs)
    return backtester.run_backtest(df)


if __name__ == "__main__":
    # 示例回测
    import numpy as np

    # 创建示例数据
    np.random.seed(42)
    dates = pd.date_range("2024-01-01", periods=200)
    trend = np.sin(np.linspace(0, 6 * np.pi, 200)) * 15
    prices = 100 + np.cumsum(trend * 0.05 + np.random.randn(200) * 0.5)

    sample_df = pd.DataFrame(
        {
            "date": dates,
            "close": prices,
            "open": prices * (1 + np.random.randn(200) * 0.001),
            "high": prices * (1 + abs(np.random.randn(200)) * 0.01),
            "low": prices * (1 - abs(np.random.randn(200)) * 0.01),
        }
    )

    # 运行回测
    backtester = RSIExpertBacktester(initial_capital=100000)
    result = backtester.run_backtest(sample_df)

    # 打印报告
    print(backtester.generate_report(result))

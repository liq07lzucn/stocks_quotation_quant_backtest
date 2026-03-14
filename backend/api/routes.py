"""
API routes for the stock trading backtest system.
"""
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from flask import Blueprint, jsonify, request
from datetime import datetime

# 使用 MongoDB 适配层（兼容原有接口）
from backend.api.database_mongodb import (
    stocks_table,
    signals_table,
    strategies_table,
    backtest_results_table,
    settings_table,
    Stock,
    Signal,
    Strategy,
    BacktestResult,
    Setting,
)

# 使用 MongoDB 股票服务
from backend.api.stock_service_mongodb import StockServiceMongoDB as stock_service
from backend.api.stock_service_mongodb import (
    calculate_magic_five_lines_signals,
    calculate_td_sequential_signals,
)
from backend.api.stock_service_persistent import get_cache_info, clear_cache

api = Blueprint("api", __name__)

# ==================== Dashboard Routes ====================


@api.route("/api/dashboard/stats", methods=["GET"])
def get_dashboard_stats():
    """获取看板统计数据
    ---
    tags:
      - Dashboard
    summary: 获取看板统计
    description: 返回大盘指数、策略信号、监控股票等统计数据
    responses:
      200:
        description: 看板统计数据
        schema:
          type: object
          properties:
            marketIndex:
              type: number
              description: 大盘指数
            indexChange:
              type: number
              description: 指数涨跌幅
            signalCount:
              type: integer
              description: 策略信号数量
            stockCount:
              type: integer
              description: 监控股票数量
    """
    stock_count = len(stocks_table)
    signal_count = len(signals_table)

    # Get today's signals
    today = datetime.now().strftime("%Y-%m-%d")
    today_signals = signals_table.search(Signal.date.startswith(today))
    signal_change = len(today_signals) - 5  # Mock comparison

    # Get trade count (from backtest results)
    trade_count = 0
    for result in backtest_results_table.all():
        if "trades" in result:
            trade_count += len(result.get("trades", []))

    return jsonify(
        {
            "marketIndex": 3275.40,
            "indexChange": 0.92,
            "signalCount": signal_count,
            "signalChange": signal_change,
            "stockCount": stock_count,
            "tradeCount": trade_count,
            "lastUpdate": datetime.now().strftime("%H:%M:%S"),
        }
    )


@api.route("/api/dashboard/market", methods=["GET"])
def get_market_data():
    """获取大盘数据
    ---
    tags:
      - Dashboard
    summary: 获取大盘走势
    description: 返回大盘指数和走势图表数据
    responses:
      200:
        description: 大盘数据
        schema:
          type: object
          properties:
            index:
              type: number
            change:
              type: number
            chartData:
              type: array
              items:
                type: object
    """
    # In production, this would fetch real market data
    return jsonify(
        {
            "index": 3275.40,
            "change": 0.92,
            "time": "15:00",
            "chartData": [
                {"time": "09:30", "price": 3245.8},
                {"time": "10:00", "price": 3251.2},
                {"time": "10:30", "price": 3248.6},
                {"time": "11:00", "price": 3255.4},
                {"time": "11:30", "price": 3260.1},
                {"time": "13:00", "price": 3258.3},
                {"time": "13:30", "price": 3265.7},
                {"time": "14:00", "price": 3271.2},
                {"time": "14:30", "price": 3268.9},
                {"time": "15:00", "price": 3275.4},
            ],
        }
    )


@api.route("/api/dashboard/signals", methods=["GET"])
def get_signals():
    """获取策略信号
    ---
    tags:
      - Dashboard
    summary: 获取最新策略信号
    description: 返回最近的买入/卖出信号列表
    parameters:
      - name: limit
        in: query
        type: integer
        default: 10
        description: 返回数量限制
    responses:
      200:
        description: 策略信号列表
        schema:
          type: array
          items:
            type: object
    """
    limit = int(request.args.get("limit", 10))
    signals = signals_table.all()
    # Sort by time descending and limit
    signals = sorted(signals, key=lambda x: x.get("time", ""), reverse=True)[:limit]
    return jsonify(signals)


@api.route("/api/dashboard/watchlist", methods=["GET"])
def get_watchlist():
    """Get watchlist stocks."""
    # Return all stocks or filter by watchlist flag
    stocks = stocks_table.all()[:20]  # Limit to 20
    return jsonify(stocks)


# ==================== Stocks Routes ====================


@api.route("/api/stocks", methods=["GET"])
def get_stocks():
    """Get all stocks."""
    return jsonify(stocks_table.all())


@api.route("/api/stocks/<code>", methods=["GET"])
def get_stock(code):
    """Get stock by code."""
    stock = stocks_table.get(Stock.code == code)
    if stock:
        return jsonify(stock)
    return jsonify({"error": "Stock not found"}), 404


@api.route("/api/stocks", methods=["POST"])
def add_stock():
    """Add a new stock to watchlist."""
    data = request.json
    data["added_at"] = datetime.now().isoformat()
    stock_id = stocks_table.insert(data)
    return jsonify({"id": stock_id, **data})


@api.route("/api/stocks/<code>", methods=["DELETE"])
def remove_stock(code):
    """Remove stock from watchlist."""
    stocks_table.remove(Stock.code == code)
    return jsonify({"success": True})


# ==================== Strategies Routes ====================


@api.route("/api/strategies", methods=["GET"])
def get_strategies():
    """Get all strategies."""
    strategies = strategies_table.all()
    # Add signal count for each strategy
    for strategy in strategies:
        signal_count = len(signals_table.search(Signal.strategy == strategy["id"]))
        strategy["signalCount"] = signal_count
    return jsonify(strategies)


@api.route("/api/strategies/<strategy_id>", methods=["GET"])
def get_strategy(strategy_id):
    """Get strategy by ID."""
    strategy = strategies_table.get(Strategy.id == strategy_id)
    if strategy:
        return jsonify(strategy)
    return jsonify({"error": "Strategy not found"}), 404


@api.route("/api/strategies/<strategy_id>/status", methods=["PUT"])
def update_strategy_status(strategy_id):
    """Update strategy status (running/stopped)."""
    data = request.json
    status = data.get("status")

    strategies_table.update(
        {"status": status, "updated_at": datetime.now().isoformat()},
        Strategy.id == strategy_id,
    )
    return jsonify({"success": True, "status": status})


@api.route("/api/strategies/<strategy_id>/params", methods=["PUT"])
def update_strategy_params(strategy_id):
    """Update strategy parameters."""
    data = request.json
    params = data.get("params", {})

    strategies_table.update(
        {"params": params, "updated_at": datetime.now().isoformat()},
        Strategy.id == strategy_id,
    )
    return jsonify({"success": True, "params": params})


@api.route("/api/strategies/<strategy_id>/run", methods=["POST"])
def run_strategy(strategy_id):
    """Run strategy to generate signals."""
    strategy = strategies_table.get(Strategy.id == strategy_id)
    if not strategy:
        return jsonify({"error": "Strategy not found"}), 404

    # Update last run time
    strategies_table.update(
        {"last_run": datetime.now().isoformat()}, Strategy.id == strategy_id
    )

    # In production, this would actually run the strategy
    # For now, return mock signal count
    return jsonify(
        {
            "success": True,
            "strategy_id": strategy_id,
            "signals_generated": 0,
            "message": "Strategy executed (demo mode)",
        }
    )


# ==================== Backtest Routes ====================


@api.route("/api/backtest", methods=["POST"])
def run_backtest():
    """Run backtest with given parameters."""
    data = request.json

    strategy_id = data.get("strategy_id")
    start_date = data.get("start_date")
    end_date = data.get("end_date")
    initial_capital = data.get("initial_capital", 100000)

    # In production, this would run actual backtest
    # For demo, return mock results
    result_id = backtest_results_table.insert(
        {
            "strategy_id": strategy_id,
            "start_date": start_date,
            "end_date": end_date,
            "initial_capital": initial_capital,
            "created_at": datetime.now().isoformat(),
            "metrics": {
                "total_return": 21.2,
                "annual_return": 31.8,
                "sharpe_ratio": 1.85,
                "max_drawdown": -8.3,
                "win_rate": 58.6,
                "trade_count": 42,
            },
            "equity_curve": [
                {"date": "2024-01", "value": 100000},
                {"date": "2024-02", "value": 105200},
                {"date": "2024-03", "value": 103800},
                {"date": "2024-04", "value": 108500},
                {"date": "2024-05", "value": 112300},
                {"date": "2024-06", "value": 118900},
                {"date": "2024-07", "value": 115600},
                {"date": "2024-08", "value": 121200},
            ],
            "trades": [
                {
                    "date": "2024-03-15",
                    "code": "000001",
                    "direction": "buy",
                    "price": 12.45,
                    "quantity": 1000,
                    "profit": 2.3,
                },
                {
                    "date": "2024-04-22",
                    "code": "600036",
                    "direction": "sell",
                    "price": 38.92,
                    "quantity": 500,
                    "profit": -1.2,
                },
                {
                    "date": "2024-05-10",
                    "code": "000858",
                    "direction": "buy",
                    "price": 142.30,
                    "quantity": 200,
                    "profit": 4.5,
                },
            ],
        }
    )

    return jsonify({"id": result_id, "success": True})


@api.route("/api/backtest/results", methods=["GET"])
def get_backtest_results():
    """Get all backtest results."""
    results = backtest_results_table.all()
    return jsonify(results)


@api.route("/api/backtest/results/<int:result_id>", methods=["GET"])
def get_backtest_result(result_id):
    """Get specific backtest result."""
    result = backtest_results_table.get(doc_id=result_id)
    if result:
        return jsonify(result)
    return jsonify({"error": "Result not found"}), 404


# ==================== Settings Routes ====================


@api.route("/api/settings", methods=["GET"])
def get_settings():
    """Get system settings."""
    settings = settings_table.get(Setting.id == "default")
    if settings:
        # Remove internal ID
        settings.pop("_id", None)
        return jsonify(settings)
    return jsonify({"error": "Settings not found"}), 404


@api.route("/api/settings", methods=["PUT"])
def update_settings():
    """Update system settings."""
    data = request.json

    settings_table.update(
        {**data, "updated_at": datetime.now().isoformat()}, Setting.id == "default"
    )
    return jsonify({"success": True})


# ==================== Signals Routes ====================


@api.route("/api/signals", methods=["GET"])
def get_all_signals():
    """Get all signals with optional filters."""
    strategy_id = request.args.get("strategy")
    limit = int(request.args.get("limit", 50))

    if strategy_id:
        signals = signals_table.search(Signal.strategy == strategy_id)
    else:
        signals = signals_table.all()

    # Sort by time descending
    signals = sorted(signals, key=lambda x: x.get("time", ""), reverse=True)[:limit]
    return jsonify(signals)


@api.route("/api/signals", methods=["POST"])
def add_signal():
    """Add a new signal."""
    data = request.json
    data["created_at"] = datetime.now().isoformat()
    signal_id = signals_table.insert(data)
    return jsonify({"id": signal_id, **data})


# ==================== Health Check ====================


@api.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint."""
    return jsonify(
        {"status": "ok", "timestamp": datetime.now().isoformat(), "database": "tinydb"}
    )


# ==================== Stock Data Service Routes ====================


@api.route("/api/stocks/search", methods=["GET"])
def search_stocks_api():
    """搜索股票
    ---
    parameters:
      - name: q
        in: query
        type: string
        required: true
        description: 股票代码或名称关键词
    responses:
      200:
        description: 搜索结果
        schema:
          type: object
          properties:
            count:
              type: integer
            results:
              type: array
              items:
                type: object
    """
    keyword = request.args.get("q", "")
    if not keyword:
        return jsonify({"error": "Missing search keyword"}), 400

    results = stock_service.search_stocks(keyword)
    return jsonify({"keyword": keyword, "count": len(results), "results": results})


@api.route("/api/stocks/all", methods=["GET"])
def get_all_stocks_api():
    """获取所有A股列表
    ---
    responses:
      200:
        description: 所有股票列表
    """
    stocks = stock_service.get_all_stocks()
    return jsonify({"count": len(stocks), "stocks": stocks})


@api.route("/api/stocks/<symbol>/info", methods=["GET"])
def get_stock_info_api(symbol):
    """获取股票基本信息
    ---
    parameters:
      - name: symbol
        in: path
        type: string
        required: true
        description: 股票代码
    responses:
      200:
        description: 股票信息
    """
    info = stock_service.get_stock_info(symbol)
    if info:
        return jsonify(info)
    return jsonify({"error": "Stock not found"}), 404


@api.route("/api/stocks/<symbol>/quote", methods=["GET"])
def get_stock_quote_api(symbol):
    """获取股票实时行情
    ---
    parameters:
      - name: symbol
        in: path
        type: string
        required: true
        description: 股票代码
    responses:
      200:
        description: 实时行情
    """
    quote = stock_service.get_realtime_quote(symbol)
    if quote:
        return jsonify(quote)
    return jsonify({"error": "Stock not found"}), 404


@api.route("/api/stocks/<symbol>/kline", methods=["GET"])
def get_stock_kline_api(symbol):
    """获取股票K线数据
    ---
    parameters:
      - name: symbol
        in: path
        type: string
        required: true
        description: 股票代码
      - name: period
        in: query
        type: string
        default: daily
        description: 周期 (daily/weekly/monthly)
      - name: start_date
        in: query
        type: string
        description: 开始日期 YYYYMMDD
      - name: end_date
        in: query
        type: string
        description: 结束日期 YYYYMMDD
      - name: adjust
        in: query
        type: string
        default: qfq
        description: 复权类型 (qfq/hfq/空)
    responses:
      200:
        description: K线数据
    """
    period = request.args.get("period", "daily")
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    adjust = request.args.get("adjust", "qfq")

    klines = stock_service.get_kline_data(
        symbol=symbol,
        period=period,
        start_date=start_date,
        end_date=end_date,
        adjust=adjust,
    )

    return jsonify(
        {
            "symbol": symbol,
            "period": period,
            "adjust": adjust,
            "count": len(klines),
            "data": klines,
        }
    )


@api.route("/api/cache/info", methods=["GET"])
def get_cache_info_api():
    """获取缓存信息
    ---
    responses:
      200:
        description: 缓存状态
    """
    info = get_cache_info()
    return jsonify(info)


@api.route("/api/cache/clear", methods=["POST"])
def clear_cache_api():
    """清除所有缓存
    ---
    responses:
      200:
        description: 清除成功
    """
    clear_cache()
    return jsonify({"success": True, "message": "Cache cleared"})


@api.route("/api/stocks/<symbol>/signals/magic-five", methods=["GET"])
def get_magic_five_signals(symbol):
    """获取神奇五线信号
    ---
    parameters:
      - name: symbol
        in: path
        type: string
        required: true
        description: 股票代码
      - name: limit
        in: query
        type: integer
        default: 1000
        description: K 线数据条数
    responses:
      200:
        description: 神奇五线信号列表
    """
    limit = int(request.args.get("limit", 1000))

    # 获取 K 线数据
    klines = stock_service.get_kline_data(symbol, limit=limit)

    if not klines:
        return jsonify({"signals": []})

    # 计算信号
    signals = calculate_magic_five_lines_signals(klines)

    return jsonify({"signals": signals})


@api.route("/api/stocks/<symbol>/signals/td-sequential", methods=["GET"])
def get_td_sequential_signals(symbol):
    """获取神奇九转信号
    ---
    parameters:
      - name: symbol
        in: path
        type: string
        required: true
        description: 股票代码
      - name: limit
        in: query
        type: integer
        default: 1000
        description: K 线数据条数
    responses:
      200:
        description: 神奇九转信号列表
    """
    limit = int(request.args.get("limit", 1000))

    # 获取 K 线数据
    klines = stock_service.get_kline_data(symbol, limit=limit)

    if not klines:
        return jsonify({"signals": []})

    # 计算信号
    signals = calculate_td_sequential_signals(klines)

    return jsonify({"signals": signals})

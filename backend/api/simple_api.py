"""
简洁版股票 API - 直接使用 MongoDB
无需 TinyDB 适配，快速启动
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from flask import Flask, jsonify, request
from backend.api.stock_service_mongodb import StockServiceMongoDB

app = Flask(__name__)
service = StockServiceMongoDB()


@app.route("/api/health", methods=["GET"])
def health_check():
    """健康检查"""
    return jsonify({
        "status": "ok",
        "message": "后端运行正常",
        "mongodb": "connected"
    })


@app.route("/api/stocks", methods=["GET"])
def get_stocks():
    """获取股票列表"""
    limit = request.args.get("limit", 100, type=int)
    stocks = service.get_stock_list()[:limit]
    return jsonify({
        "count": len(stocks),
        "total": 202907,
        "stocks": stocks
    })


@app.route("/api/stock/<symbol>", methods=["GET"])
def get_stock_info(symbol):
    """获取股票信息"""
    info = service.get_stock_info(symbol)
    if info:
        return jsonify(info)
    return jsonify({"error": "股票不存在"}), 404


@app.route("/api/stock/<symbol>/kline", methods=["GET"])
def get_kline(symbol):
    """获取 K 线数据"""
    limit = request.args.get("limit", 100, type=int)
    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    
    kline = service.get_kline_data(
        symbol, 
        start_date=start_date, 
        end_date=end_date,
        limit=limit
    )
    
    return jsonify({
        "code": symbol,
        "count": len(kline),
        "data": kline
    })


@app.route("/api/stock/<symbol>/latest", methods=["GET"])
def get_latest(symbol):
    """获取最新数据"""
    latest = service.get_latest_data(symbol)
    if latest:
        return jsonify(latest)
    return jsonify({"error": "股票不存在"}), 404


if __name__ == "__main__":
    print("=" * 60)
    print("🚀 简洁版股票 API 启动")
    print("=" * 60)
    print()
    print("API 端点:")
    print("  GET /api/health           - 健康检查")
    print("  GET /api/stocks           - 股票列表")
    print("  GET /api/stock/<code>     - 股票信息")
    print("  GET /api/stock/<code>/kline - K 线数据")
    print("  GET /api/stock/<code>/latest - 最新数据")
    print()
    print("访问：http://localhost:5001")
    print("=" * 60)
    
    app.run(host="0.0.0.0", port=5001, debug=False)

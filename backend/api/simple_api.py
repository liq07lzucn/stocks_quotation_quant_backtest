"""
简洁版股票 API - 直接使用 MongoDB
无需 TinyDB 适配，快速启动
"""
import os
import sys
import logging

# 禁用代理（避免本地请求被转发）
os.environ['http_proxy'] = ''
os.environ['https_proxy'] = ''
os.environ['HTTP_PROXY'] = ''
os.environ['HTTPS_PROXY'] = ''
os.environ['no_proxy'] = 'localhost,127.0.0.1,0.0.0.0'

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from datetime import datetime
from flask import Flask, jsonify, request
from backend.api.stock_service_mongodb import StockServiceMongoDB, test_mongodb_connection

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
service = StockServiceMongoDB()

# 请求日志中间件
@app.before_request
def log_request():
    """记录每个请求"""
    logger.info(f"{request.method} {request.path} from {request.remote_addr}")

@app.after_request
def log_response(response):
    """记录响应状态"""
    logger.info(f"{response.status} {response.content_length} bytes")
    return response


@app.route("/api/health", methods=["GET"])
def health_check():
    """健康检查"""
    logger.info("收到健康检查请求")
    try:
        success, status = test_mongodb_connection()
        logger.info(f"MongoDB 状态：{status}")
        return jsonify({
            "status": "ok" if success else "error",
            "message": "后端运行正常" if success else "MongoDB 连接失败",
            "mongodb": status,
            "timestamp": datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"健康检查失败：{e}")
        return jsonify({
            "status": "error",
            "message": str(e)
        }), 500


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
    
    # 禁用预加载，快速启动
    os.environ['SKIP_PRELOAD'] = '1'
    
    # 方案 1: 使用 Flask 多线程模式
    # app.run(host="0.0.0.0", port=5001, debug=False, threaded=True)
    
    # 方案 2: 使用 Gunicorn 生产服务器 (推荐)
    print("\n提示：生产环境请使用 Gunicorn:")
    print("  gunicorn -w 4 -b 0.0.0.0:5001 backend.api.simple_api:app")
    
    # 开发环境使用 Werkzeug 多线程
    from werkzeug.serving import run_simple
    run_simple("0.0.0.0", 5001, app, threaded=True, use_reloader=False)

"""
Flask application for the stock trading backtest API.
"""
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

import threading

from flask import Flask, redirect
from flask_cors import CORS
from flasgger import Swagger

from backend.api.routes import api
from backend.api.stock_service_persistent import preload_stock_list


def create_app():
    """Create and configure the Flask application."""
    app = Flask(__name__)

    # Enable CORS for frontend (allow all origins for LAN access)
    CORS(
        app,
        resources={
            r"/api/*": {"origins": "*"},
            r"/docs/*": {"origins": "*"},
            r"/static/*": {"origins": "*"},
            r"/apispec.json": {"origins": "*"},
        },
    )

    # Register blueprints
    app.register_blueprint(api)

    @app.route("/")
    def index():
        return redirect("/docs", code=302)

    # Configure Swagger
    swagger_config = {
        "headers": [],
        "specs": [
            {
                "endpoint": "apispec",
                "route": "/apispec.json",
                "rule_filter": lambda rule: True,
                "model_filter": lambda tag: True,
            }
        ],
        "static_url_path": "/static",
        "swagger_ui": True,
        "specs_route": "/docs/",
        "title": "Stock Quant API",
        "description": "股票量化交易系统 API 文档",
        "version": "1.0.0",
    }

    Swagger(app, config=swagger_config, template_file=None)

    # Pre-load stock list in background (takes ~60s but doesn't block server start)
    threading.Thread(target=preload_stock_list, daemon=True).start()

    return app


if __name__ == "__main__":
    app = create_app()

    # Get port from environment or default to 8000
    port = int(os.environ.get("PORT", 8000))
    debug = os.environ.get("FLASK_DEBUG", "true").lower() == "true"

    print(f"Starting API server on port {port}")
    print(f"Debug mode: {debug}")
    print(f"API available at http://0.0.0.0:{port}/api/")
    print(f"API Docs available at http://0.0.0.0:{port}/docs")

    app.run(host="0.0.0.0", port=port, debug=debug)

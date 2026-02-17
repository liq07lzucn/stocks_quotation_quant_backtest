#!/usr/bin/env python3
"""Wrapper script to start the Flask API server with proper PYTHONPATH."""
import os
import sys

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from backend.api.app import create_app

app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "true").lower() == "true"

    print(f"Starting API server on port {port}")
    print(f"Debug mode: {debug}")
    print(f"API available at http://0.0.0.0:{port}/api/")
    print(f"API Docs available at http://0.0.0.0:{port}/docs")

    app.run(host="0.0.0.0", port=port, debug=debug)

#!/bin/bash
cd "$(dirname "$0")" || exit

echo "========== 启动服务 =========="

# 启动后端 (带--kill参数杀端口)
echo "启动后端API (端口5000)..."
bash ./start_api.sh --kill &
API_PID=$!

echo "等待API启动..."
sleep 3

# 启动前端 (带--kill参数杀端口)
echo "启动前端 (端口5173)..."
bash ./start_frontend.sh --kill &
FRONTEND_PID=$!

echo ""
echo "========== 服务已启动 =========="
echo "后端API: http://localhost:5000"
echo "前端页面: http://localhost:5173"
echo ""
echo "按 Ctrl+C 停止所有服务"
echo "================================"

trap 'kill $API_PID $FRONTEND_PID 2>/dev/null; echo ""; echo "服务已停止"; exit 0' SIGINT

wait

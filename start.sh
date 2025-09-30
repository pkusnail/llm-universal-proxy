#!/bin/bash

# 启动脚本 - Claude-Qwen 代理服务器

echo "========================================="
echo "Claude-Qwen Proxy Server"
echo "========================================="

# 检查是否在虚拟环境中
if [ -z "$VIRTUAL_ENV" ]; then
    echo "激活虚拟环境..."
    source venv/bin/activate
fi

# 检查依赖是否已安装
echo "检查依赖..."
pip show fastapi > /dev/null 2>&1
if [ $? -ne 0 ]; then
    echo "安装依赖..."
    pip install -r requirements.txt
fi

# 显示配置
echo ""
echo "当前配置:"
echo "QWEN_ENDPOINT: ${QWEN_ENDPOINT:-http://192.168.14.244:8013/v1}"
echo "QWEN_MODEL: ${QWEN_MODEL:-Qwen3-Omni-30B-A3B-Thinking}"
echo "PROXY_PORT: ${PROXY_PORT:-8080}"
echo ""

# 启动服务器
echo "启动代理服务器..."
echo "访问地址: http://localhost:${PROXY_PORT:-8080}"
echo ""
echo "按 Ctrl+C 停止服务器"
echo "========================================="

# 启动服务器（带热重载，适合开发）
uvicorn proxy_server:app --host 0.0.0.0 --port ${PROXY_PORT:-8080} --reload
#!/bin/bash

# Start script - Claude-OpenAI Proxy Server

echo "========================================="
echo "LLM Universal Proxy"
echo "========================================="

# Check if in virtual environment
if [ -z "$VIRTUAL_ENV" ]; then
    echo "Activating virtual environment..."
    source venv/bin/activate
fi

# Check if dependencies are installed
echo "Checking dependencies..."
pip show fastapi > /dev/null 2>&1
if [ $? -ne 0 ]; then
    echo "Installing dependencies..."
    pip install -r requirements.txt
fi

# Display configuration
echo ""
echo "Current configuration:"
echo "TARGET_PROVIDER: ${TARGET_PROVIDER:-auto}"
echo "PROXY_PORT: ${PROXY_PORT:-8000}"
echo ""

# Start server
echo "Starting proxy server..."
echo "Access at: http://localhost:${PROXY_PORT:-8000}"
echo ""
echo "Press Ctrl+C to stop the server"
echo "========================================="

# Start server with hot reload (for development)
uvicorn src.main:app --host 0.0.0.0 --port ${PROXY_PORT:-8000} --reload
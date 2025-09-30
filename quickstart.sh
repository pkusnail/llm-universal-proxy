#!/bin/bash

# LLM Universal Proxy - Quick Start Script

echo "🚀 LLM Universal Proxy Quick Start"
echo "=================================="
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "📋 Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please edit .env file to add your API keys!"
    echo ""
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "🔧 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔌 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📦 Installing dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt

echo ""
echo "✅ Setup complete!"
echo ""
echo "Choose your scenario:"
echo "====================="
echo ""
echo "1️⃣  Claude Code → GPT-4:"
echo "    export OPENAI_API_KEY='your-key'"
echo "    export TARGET_PROVIDER=openai"
echo "    python universal_proxy.py"
echo "    # Then run Claude Code with:"
echo "    ANTHROPIC_API_BASE=http://localhost:8000 claude-code"
echo ""
echo "2️⃣  OpenAI SDK → Claude:"
echo "    export ANTHROPIC_API_KEY='your-key'"
echo "    export TARGET_PROVIDER=anthropic"
echo "    python universal_proxy.py"
echo "    # Then use OpenAI SDK with base_url='http://localhost:8000/v1'"
echo ""
echo "3️⃣  Test the proxy:"
echo "    python test_scenarios.py"
echo ""
echo "📚 For more info, check README.md"
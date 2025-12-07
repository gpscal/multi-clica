#!/bin/bash
# Multi-Agent Coder Setup Script

set -e

echo "🚀 Setting up Multi-Agent Coder..."

# Check if Ollama is installed
if ! command -v ollama &> /dev/null; then
    echo "❌ Ollama is not installed. Please install it first:"
    echo "   curl -fsSL https://ollama.com/install.sh | sh"
    exit 1
fi

# Check if Ollama is running
if ! curl -s http://localhost:11434/api/tags &> /dev/null; then
    echo "⚠️  Ollama is not running. Starting Ollama..."
    ollama serve &
    sleep 3
fi

echo "📦 Pulling required models from Ollama..."

# Pull models (they'll skip if already downloaded)
echo "  → Pulling llama3.1:8b (Architect)..."
ollama pull llama3.1:8b

echo "  → Pulling qwen2.5-coder:1.5b (Simple Worker)..."
ollama pull qwen2.5-coder:1.5b

echo "  → Pulling deepseek-coder:1.3b (Boilerplate Worker)..."
ollama pull deepseek-coder:1.3b

echo "  → Pulling codellama:7b (Complex Worker)..."
ollama pull codellama:7b

echo ""
echo "🐍 Setting up Python environment..."

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "  ✓ Created virtual environment"
fi

# Activate and install dependencies
source venv/bin/activate
pip install -q -r requirements.txt
echo "  ✓ Installed Python dependencies"

# Copy .env.example to .env if it doesn't exist
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "  ✓ Created .env file from .env.example"
fi

echo ""
echo "✅ Setup complete!"
echo ""
echo "To get started:"
echo "  1. Activate the virtual environment: source venv/bin/activate"
echo "  2. Run the multi-agent coder: python src/main.py --help"
echo ""

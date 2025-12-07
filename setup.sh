#!/bin/bash
# Multi-Agent Coder Setup Script

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Default mode
MODE="gpu"

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --cpu|--lightweight)
            MODE="cpu"
            shift
            ;;
        --gpu|--full)
            MODE="gpu"
            shift
            ;;
        -h|--help)
            echo "Usage: ./setup.sh [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --gpu, --full        Use full GPU models (default)"
            echo "                       Requires: 16GB+ VRAM"
            echo "                       Models: Llama 3.1 8B, CodeLlama 7B, Qwen 1.5B, DeepSeek 1.3B"
            echo ""
            echo "  --cpu, --lightweight Use lightweight CPU-friendly models"
            echo "                       Runs on: CPU or low VRAM systems"
            echo "                       Models: Phi-3.5 Mini 3.8B, Qwen2.5 1.5B"
            echo ""
            echo "  -h, --help           Show this help message"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

echo -e "${BLUE}"
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║          🚀 Multi-Agent Coder Setup                          ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

if [ "$MODE" = "cpu" ]; then
    echo -e "${YELLOW}Mode: CPU/Lightweight${NC}"
    echo "Using smaller models optimized for CPU execution"
else
    echo -e "${GREEN}Mode: GPU/Full${NC}"
    echo "Using full-size models (requires 16GB+ VRAM)"
fi
echo ""

# Check if Ollama is installed
if ! command -v ollama &> /dev/null; then
    echo -e "${RED}❌ Ollama is not installed. Please install it first:${NC}"
    echo "   curl -fsSL https://ollama.com/install.sh | sh"
    exit 1
fi

# Check if Ollama is running
if ! curl -s http://localhost:11434/api/tags &> /dev/null; then
    echo -e "${YELLOW}⚠️  Ollama is not running. Starting Ollama...${NC}"
    ollama serve &
    sleep 3
fi

echo -e "${BLUE}📦 Pulling required models from Ollama...${NC}"
echo ""

if [ "$MODE" = "cpu" ]; then
    # CPU-friendly lightweight models
    echo -e "  ${YELLOW}→${NC} Pulling phi3.5:3.8b (Architect & Complex Worker)..."
    ollama pull phi3.5:3.8b
    
    echo -e "  ${YELLOW}→${NC} Pulling qwen2.5:1.5b (Simple & Boilerplate Workers)..."
    ollama pull qwen2.5:1.5b
    
    # Set environment variables for lightweight mode
    ARCHITECT_MODEL="phi3.5:3.8b"
    WORKER_SIMPLE_MODEL="qwen2.5:1.5b"
    WORKER_BOILERPLATE_MODEL="qwen2.5:1.5b"
    WORKER_COMPLEX_MODEL="phi3.5:3.8b"
else
    # Full GPU models
    echo -e "  ${YELLOW}→${NC} Pulling llama3.1:8b (Architect)..."
    ollama pull llama3.1:8b
    
    echo -e "  ${YELLOW}→${NC} Pulling qwen2.5-coder:1.5b (Simple Worker)..."
    ollama pull qwen2.5-coder:1.5b
    
    echo -e "  ${YELLOW}→${NC} Pulling deepseek-coder:1.3b (Boilerplate Worker)..."
    ollama pull deepseek-coder:1.3b
    
    echo -e "  ${YELLOW}→${NC} Pulling codellama:7b (Complex Worker)..."
    ollama pull codellama:7b
    
    # Set environment variables for GPU mode
    ARCHITECT_MODEL="llama3.1:8b"
    WORKER_SIMPLE_MODEL="qwen2.5-coder:1.5b"
    WORKER_BOILERPLATE_MODEL="deepseek-coder:1.3b"
    WORKER_COMPLEX_MODEL="codellama:7b"
fi

echo ""
echo -e "${BLUE}🐍 Setting up Python environment...${NC}"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo -e "  ${GREEN}✓${NC} Created virtual environment"
fi

# Activate and install dependencies
source venv/bin/activate
pip install -q -r requirements.txt
echo -e "  ${GREEN}✓${NC} Installed Python dependencies"

# Create or update .env file
cat > .env << EOF
# Ollama Configuration
OLLAMA_HOST=http://localhost:11434

# Model Configuration (Mode: $MODE)
ARCHITECT_MODEL=$ARCHITECT_MODEL
WORKER_SIMPLE_MODEL=$WORKER_SIMPLE_MODEL
WORKER_BOILERPLATE_MODEL=$WORKER_BOILERPLATE_MODEL
WORKER_COMPLEX_MODEL=$WORKER_COMPLEX_MODEL

# System Configuration
LOG_LEVEL=INFO
MAX_WORKERS=7
TASK_TIMEOUT=300
EOF
echo -e "  ${GREEN}✓${NC} Created .env file with $MODE models"

echo ""
echo -e "${GREEN}╔══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║  ✅ Setup complete!                                          ║${NC}"
echo -e "${GREEN}╚══════════════════════════════════════════════════════════════╝${NC}"
echo ""
echo "To get started:"
echo "  1. Activate the virtual environment: source venv/bin/activate"
echo "  2. Run the multi-agent coder: python src/main.py"
echo ""

if [ "$MODE" = "cpu" ]; then
    echo -e "${YELLOW}Note: Running in CPU/lightweight mode.${NC}"
    echo "Models used:"
    echo "  • Architect:   Phi-3.5 Mini (3.8B)"
    echo "  • Workers:     Qwen2.5 (1.5B)"
else
    echo -e "${GREEN}Note: Running in GPU/full mode.${NC}"
    echo "Models used:"
    echo "  • Architect:   Llama 3.1 (8B)"
    echo "  • Simple:      Qwen2.5-Coder (1.5B)"
    echo "  • Boilerplate: DeepSeek-Coder (1.3B)"
    echo "  • Complex:     CodeLlama (7B)"
fi
echo ""

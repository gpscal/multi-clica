# Multi-Agent Coder

A lightweight, local multi-agent coding system using Ollama. Uses Llama 3.1 8B as the architect to orchestrate smaller specialized worker agents for complex coding tasks through task decomposition and parallel execution.

## Architecture

### GPU Mode (Default)
```
Architect: Llama 3.1 8B
Workers:
  ├── 4x Qwen2.5-Coder 1.5B (simple tasks)
  ├── 2x DeepSeek-Coder 1.3B (boilerplate)
  └── 1x CodeLlama 7B (complex tasks)
```

### CPU/Lightweight Mode
```
Architect: Phi-3.5 Mini 3.8B
Workers:
  ├── 4x Qwen2.5 1.5B (simple tasks)
  ├── 2x Qwen2.5 1.5B (boilerplate)
  └── 1x Phi-3.5 Mini 3.8B (complex tasks)
```

## Features

- **Local LLM Execution**: All models run locally via Ollama - no API keys needed
- **Task Decomposition**: Architect breaks complex projects into manageable tasks
- **Parallel Execution**: Multiple workers process tasks simultaneously
- **Codebase Context**: ChromaDB-powered RAG for existing code understanding
- **Interactive & Batch Modes**: CLI for both interactive sessions and automated pipelines

## Requirements

- **Python**: 3.10+
- **Ollama**: Latest version

### GPU Mode (Default)
- **VRAM**: 16GB minimum (24GB recommended)
- **RAM**: 32GB minimum
- **Disk**: 50GB free space

### CPU/Lightweight Mode
- **RAM**: 16GB minimum
- **Disk**: 20GB free space
- No GPU required!

## Quick Start

### 1. Install Ollama

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

### 2. Setup Multi-Agent Coder

```bash
cd multi-clica
chmod +x setup.sh

# For GPU systems (16GB+ VRAM)
./setup.sh

# For CPU or low-VRAM systems
./setup.sh --cpu
```

**GPU Mode** pulls:
- Llama 3.1 8B, CodeLlama 7B, Qwen2.5-Coder 1.5B, DeepSeek-Coder 1.3B

**CPU Mode** pulls:
- Phi-3.5 Mini 3.8B, Qwen2.5 1.5B (lighter, faster on CPU)

### 3. Run

```bash
# Activate virtual environment
source venv/bin/activate

# Interactive mode
python src/main.py

# Batch mode
python src/main.py --mode batch --project "Build a REST API with authentication"

# With existing codebase context
python src/main.py --mode batch --project "Add unit tests" --codebase ./myproject --output ./generated
```

## Usage

### Interactive Mode

```bash
python src/main.py
```

Commands:
- Type your project description to decompose and execute
- `/task <description>` - Execute a single task
- `/index <path>` - Index a codebase for context
- `quit` - Exit

### Batch Mode

```bash
# Simple project
python src/main.py -m batch -p "Create a CLI calculator in Python"

# With codebase context
python src/main.py -m batch -p "Refactor the auth module" -c ./src -o ./output

# Skip Ollama check
python src/main.py -m batch -p "Generate tests" --skip-check
```

## Project Structure

```
multi-clica/
├── src/
│   ├── agents/           # Agent implementations
│   │   ├── base_agent.py    # Base class with common functionality
│   │   ├── architect.py     # Task decomposition & coordination
│   │   └── worker.py        # Task execution workers
│   ├── orchestration/    # Task management
│   │   ├── coordinator.py   # Main orchestration logic
│   │   ├── task_manager.py  # Task lifecycle management
│   │   └── task_queue.py    # Priority queue
│   ├── utils/            # Utilities
│   │   ├── ollama_client.py # Ollama API wrapper
│   │   ├── code_parser.py   # Code analysis
│   │   └── context_manager.py # ChromaDB RAG
│   ├── config/           # Configuration files
│   └── main.py           # CLI entry point
├── tests/                # Test files
├── logs/                 # Application logs
├── data/
│   └── vector_store/     # ChromaDB storage
├── requirements.txt
├── setup.sh
└── README.md
```

## Configuration

### Environment Variables (.env)

```bash
OLLAMA_HOST=http://localhost:11434
ARCHITECT_MODEL=llama3.1:8b
WORKER_SIMPLE_MODEL=qwen2.5-coder:1.5b
WORKER_BOILERPLATE_MODEL=deepseek-coder:1.3b
WORKER_COMPLEX_MODEL=codellama:7b
LOG_LEVEL=INFO
MAX_WORKERS=7
TASK_TIMEOUT=300
```

### Agent Configuration (src/config/agents.yaml)

Customize worker counts, temperatures, and specializations.

## How It Works

1. **Project Input**: You describe what you want to build
2. **Decomposition**: Architect analyzes and breaks it into tasks
3. **Classification**: Tasks are classified as SIMPLE, BOILERPLATE, or COMPLEX
4. **Dispatch**: Tasks are assigned to appropriate workers
5. **Execution**: Workers process tasks in parallel
6. **Integration**: Architect combines results into cohesive output

## Task Types

| Type | Model | Use Case |
|------|-------|----------|
| SIMPLE | Qwen2.5-Coder 1.5B | Simple functions, comments, basic logic |
| BOILERPLATE | DeepSeek Coder 1.3B | Templates, repetitive patterns |
| COMPLEX | CodeLlama 7B | Algorithms, refactoring, architecture |

## Examples

### Generate a REST API

```bash
python src/main.py -m batch -p "Create a Flask REST API with:
- User registration and login endpoints
- JWT authentication
- SQLite database
- Input validation"
```

### Refactor Existing Code

```bash
python src/main.py -m batch \
  -p "Refactor the authentication module to use async/await" \
  -c ./myproject \
  -o ./refactored
```

### Add Tests

```bash
python src/main.py -m batch \
  -p "Generate pytest unit tests for all functions" \
  -c ./src \
  -o ./tests
```

## License

Apache-2.0

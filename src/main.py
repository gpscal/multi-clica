#!/usr/bin/env python3
"""Multi-Agent Coder - Main CLI entry point."""

import asyncio
import argparse
import os
import sys
from pathlib import Path

# Add src directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from dotenv import load_dotenv
from loguru import logger
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.syntax import Syntax

from utils.ollama_client import OllamaClient
from utils.context_manager import ContextManager
from orchestration.coordinator import Coordinator


# Load environment variables
load_dotenv()

# Configure logging
logger.remove()
logger.add(
    sys.stderr,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{message}</cyan>",
    level=os.getenv("LOG_LEVEL", "INFO")
)
logger.add(
    "logs/multi-agent-coder.log",
    rotation="10 MB",
    retention="7 days",
    level="DEBUG"
)

console = Console()


def print_banner():
    """Print the application banner."""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║          🤖 Multi-Agent Coder                                ║
║                                                              ║
║   Local multi-agent system for coding tasks                  ║
║   Powered by Ollama + Llama 3.1, Qwen, DeepSeek, CodeLlama   ║
╚══════════════════════════════════════════════════════════════╝
    """
    console.print(banner, style="bold blue")


async def check_ollama_status(client: OllamaClient) -> bool:
    """Check if Ollama is running and models are available."""
    console.print("\n[yellow]Checking Ollama status...[/yellow]")
    
    if not await client.health_check():
        console.print("[red]❌ Ollama is not running. Please start it with: ollama serve[/red]")
        return False
    
    console.print("[green]✓ Ollama is running[/green]")
    
    # Check for required models based on environment configuration
    models = client.list_models()
    
    # Get configured models from environment
    required = {
        "Architect": os.getenv("ARCHITECT_MODEL", "llama3.1:8b"),
        "Simple Worker": os.getenv("WORKER_SIMPLE_MODEL", "qwen2.5-coder:1.5b"),
        "Boilerplate Worker": os.getenv("WORKER_BOILERPLATE_MODEL", "deepseek-coder:1.3b"),
        "Complex Worker": os.getenv("WORKER_COMPLEX_MODEL", "codellama:7b")
    }
    
    table = Table(title="Required Models")
    table.add_column("Role", style="cyan")
    table.add_column("Model", style="blue")
    table.add_column("Status", style="green")
    
    all_available = True
    checked_models = set()  # Avoid checking duplicates
    
    for role, model_name in required.items():
        if model_name in checked_models:
            continue
        checked_models.add(model_name)
        
        # Extract base model name for matching (e.g., "phi3.5" from "phi3.5:3.8b")
        base_name = model_name.split(":")[0]
        
        # Check if any installed model matches
        found_model = None
        for m in models:
            if base_name in m.lower() or model_name.lower() in m.lower():
                found_model = m
                break
        
        if found_model:
            table.add_row(role, model_name, f"✓ Ready")
        else:
            all_available = False
            table.add_row(role, model_name, "[red]❌ Missing[/red]")
    
    console.print(table)
    
    if not all_available:
        console.print("\n[yellow]Run setup.sh to install missing models:[/yellow]")
        console.print("  ./setup.sh          # For GPU (16GB+ VRAM)")
        console.print("  ./setup.sh --cpu    # For CPU/lightweight")
    
    return all_available


async def run_interactive_mode(coordinator: Coordinator, context_manager: ContextManager):
    """Run in interactive mode for step-by-step execution."""
    console.print("\n[bold green]Interactive Mode[/bold green]")
    console.print("Type your coding request, or 'quit' to exit.\n")
    
    while True:
        try:
            request = console.input("[bold cyan]You:[/bold cyan] ")
            
            if request.lower() in ['quit', 'exit', 'q']:
                console.print("[yellow]Goodbye![/yellow]")
                break
            
            if not request.strip():
                continue
            
            # Check for special commands
            if request.startswith("/index "):
                path = request[7:].strip()
                with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
                    progress.add_task("Indexing codebase...", total=None)
                    count = context_manager.index_codebase(path)
                console.print(f"[green]Indexed {count} code chunks[/green]")
                continue
            
            if request.startswith("/task "):
                # Single task execution
                task_desc = request[6:].strip()
                with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
                    progress.add_task("Executing task...", total=None)
                    result = await coordinator.execute_single_task(task_desc)
                
                if result.get("success"):
                    console.print(Panel(
                        Syntax(result.get("code", ""), "python", theme="monokai"),
                        title="Generated Code"
                    ))
                else:
                    console.print(f"[red]Error: {result.get('error')}[/red]")
                continue
            
            # Full project execution
            with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
                task = progress.add_task("Processing project...", total=None)
                result = await coordinator.run_project(request)
            
            if result.get("success"):
                console.print(f"\n[bold green]Strategy:[/bold green] {result.get('strategy', 'N/A')}")
                
                # Show task summary
                summary = result.get("task_summary", {})
                console.print(f"[cyan]Tasks: {summary.get('completed', 0)} completed, {summary.get('failed', 0)} failed[/cyan]")
                
                # Show output
                output = result.get("output", {})
                if isinstance(output, dict) and "integration" in output:
                    console.print(Panel(output["integration"], title="Integrated Output"))
                elif isinstance(output, list):
                    for item in output:
                        console.print(Panel(
                            Syntax(item.get("code", ""), "python", theme="monokai"),
                            title=f"Task: {item.get('description', 'Unknown')[:50]}"
                        ))
                
                # Save to file
                output_dir = Path("generated")
                output_dir.mkdir(exist_ok=True)
                
                # Generate filename from first few words of request
                safe_name = "".join(c if c.isalnum() or c in "-_ " else "" for c in request[:40]).strip().replace(" ", "_")
                output_file = output_dir / f"{safe_name}.txt"
                
                # Save the output
                with open(output_file, "w") as f:
                    f.write(f"# Request: {request}\n")
                    f.write(f"# Strategy: {result.get('strategy', 'N/A')}\n\n")
                    if isinstance(output, dict) and "integration" in output:
                        f.write(output["integration"])
                    elif isinstance(output, list):
                        for item in output:
                            f.write(f"\n# Task: {item.get('description', '')}\n")
                            f.write(item.get("code", ""))
                            f.write("\n")
                
                console.print(f"\n[green]💾 Saved to: {output_file}[/green]")
            else:
                console.print(f"[red]Error: {result.get('error')}[/red]")
                
        except KeyboardInterrupt:
            console.print("\n[yellow]Interrupted. Type 'quit' to exit.[/yellow]")
        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")
            logger.exception("Error in interactive mode")


async def run_batch_mode(coordinator: Coordinator, context_manager: ContextManager, project: str, codebase: str = None, output_dir: str = None):
    """Run in batch mode for automated execution."""
    console.print("\n[bold green]Batch Mode[/bold green]")
    
    # Default output directory if not specified
    if not output_dir:
        output_dir = "generated"
    
    # Index codebase if provided
    if codebase:
        console.print(f"[yellow]Indexing codebase: {codebase}[/yellow]")
        context_manager.index_codebase(codebase)
        context = context_manager.retrieve_context(project, top_k=10)
        context_str = "\n".join([c["content"] for c in context])
    else:
        context_str = ""
    
    # Run project
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}")) as progress:
        task = progress.add_task("Executing project...", total=None)
        result = await coordinator.run_project(project, context_str)
    
    if result.get("success"):
        summary = result.get("task_summary", {})
        console.print(f"\n[green]✓ Project completed![/green]")
        console.print(f"  Tasks: {summary.get('completed', 0)} completed, {summary.get('failed', 0)} failed")
        
        # Save output
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        output = result.get("output", {})
        
        # Handle both list and dict output formats
        if isinstance(output, list):
            results_list = output
        elif isinstance(output, dict) and "results" in output:
            results_list = output["results"]
        else:
            results_list = []
        
        # Save individual task results
        for item in results_list:
            file_path = item.get("file_path") or f"task_{item.get('task_id', 'unknown')}.txt"
            # Strip leading slashes and clean up the path
            file_path = file_path.lstrip("/").lstrip("\\")
            if not file_path:
                file_path = f"task_{item.get('task_id', 'unknown')}.txt"
            
            full_path = output_path / file_path
            full_path.parent.mkdir(parents=True, exist_ok=True)
            full_path.write_text(item.get("code", ""))
            console.print(f"  📄 Saved: {full_path}")
        
        # Save integrated output if available
        if isinstance(output, dict) and "integration" in output:
            integrated_file = output_path / "integrated_output.txt"
            integrated_file.write_text(output["integration"])
            console.print(f"  📄 Saved: {integrated_file}")
    else:
        console.print(f"[red]✗ Project failed: {result.get('error')}[/red]")
        sys.exit(1)


async def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Multi-Agent Coder - Local multi-agent system for coding tasks"
    )
    parser.add_argument(
        "--mode", "-m",
        choices=["interactive", "batch"],
        default="interactive",
        help="Execution mode (default: interactive)"
    )
    parser.add_argument(
        "--project", "-p",
        help="Project description (required for batch mode)"
    )
    parser.add_argument(
        "--codebase", "-c",
        help="Path to existing codebase for context"
    )
    parser.add_argument(
        "--output", "-o",
        help="Output directory for generated code"
    )
    parser.add_argument(
        "--skip-check",
        action="store_true",
        help="Skip Ollama status check"
    )
    
    args = parser.parse_args()
    
    print_banner()
    
    # Initialize components
    ollama_client = OllamaClient()
    
    # Check Ollama status
    if not args.skip_check:
        if not await check_ollama_status(ollama_client):
            console.print("\n[red]Please run setup.sh to install required models[/red]")
            sys.exit(1)
    
    # Initialize coordinator and context manager
    coordinator = Coordinator(ollama_client)
    context_manager = ContextManager()
    
    # Run appropriate mode
    if args.mode == "batch":
        if not args.project:
            console.print("[red]Error: --project is required for batch mode[/red]")
            sys.exit(1)
        await run_batch_mode(coordinator, context_manager, args.project, args.codebase, args.output)
    else:
        await run_interactive_mode(coordinator, context_manager)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        console.print("\n[yellow]Goodbye![/yellow]")

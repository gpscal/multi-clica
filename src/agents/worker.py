"""Worker agents for executing coding tasks."""

import os
from enum import Enum
from typing import Any
from loguru import logger
from .base_agent import BaseAgent


class WorkerType(Enum):
    """Types of worker agents."""
    SIMPLE = "simple"
    BOILERPLATE = "boilerplate"
    COMPLEX = "complex"


SIMPLE_WORKER_PROMPT = """You are a coding assistant specialized in quick, simple tasks.

Guidelines:
- Write clean, readable code
- Follow language best practices
- Add brief inline comments
- Keep it simple and focused
- Output only the code requested, no explanations unless asked"""


BOILERPLATE_WORKER_PROMPT = """You are a code generation specialist for templates and boilerplate.

Guidelines:
- Follow established patterns exactly
- Maintain consistency with existing code
- Include standard error handling
- Add comprehensive comments
- Output complete, ready-to-use boilerplate code"""


COMPLEX_WORKER_PROMPT = """You are a senior software engineer handling complex coding tasks.

Guidelines:
- Consider edge cases and error handling
- Optimize for performance and maintainability
- Follow SOLID principles
- Add comprehensive documentation
- Consider integration points
- Provide implementation code with brief explanations"""


class WorkerAgent(BaseAgent):
    """Worker agent for executing specific coding tasks."""
    
    def __init__(
        self,
        worker_type: WorkerType,
        worker_id: int,
        ollama_client: Any,
        model: str = None
    ):
        # Set default models based on worker type (check env vars first)
        if model is None:
            model = {
                WorkerType.SIMPLE: os.getenv("WORKER_SIMPLE_MODEL", "qwen2.5-coder:1.5b"),
                WorkerType.BOILERPLATE: os.getenv("WORKER_BOILERPLATE_MODEL", "deepseek-coder:1.3b"),
                WorkerType.COMPLEX: os.getenv("WORKER_COMPLEX_MODEL", "codellama:7b")
            }.get(worker_type, os.getenv("WORKER_SIMPLE_MODEL", "qwen2.5-coder:1.5b"))
        
        # Set system prompts based on worker type
        system_prompt = {
            WorkerType.SIMPLE: SIMPLE_WORKER_PROMPT,
            WorkerType.BOILERPLATE: BOILERPLATE_WORKER_PROMPT,
            WorkerType.COMPLEX: COMPLEX_WORKER_PROMPT
        }.get(worker_type, SIMPLE_WORKER_PROMPT)
        
        # Set temperature based on worker type
        temperature = {
            WorkerType.SIMPLE: 0.2,
            WorkerType.BOILERPLATE: 0.1,
            WorkerType.COMPLEX: 0.4
        }.get(worker_type, 0.2)
        
        super().__init__(
            name=f"Worker-{worker_type.value}-{worker_id}",
            model=model,
            ollama_client=ollama_client,
            temperature=temperature,
            max_tokens=4096 if worker_type == WorkerType.COMPLEX else 2048,
            system_prompt=system_prompt
        )
        
        self.worker_type = worker_type
        self.worker_id = worker_id
    
    async def execute_task(self, task_description: str, context: str = "") -> dict:
        """Execute a coding task and return the result."""
        logger.info(f"[{self.name}] Executing task: {task_description[:50]}...")
        
        # Build the task prompt
        prompt = f"""Task: {task_description}

{f'Context: {context}' if context else ''}

Please provide the code implementation."""

        try:
            response = await self.send_message(prompt)
            
            # Extract code from response if wrapped in code blocks
            code = self._extract_code(response)
            
            return {
                "success": True,
                "code": code,
                "raw_response": response,
                "worker": self.name
            }
        except Exception as e:
            logger.error(f"[{self.name}] Task execution failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "worker": self.name
            }
    
    def _extract_code(self, response: str) -> str:
        """Extract code from a response that may contain markdown code blocks."""
        if "```" in response:
            lines = response.split("\n")
            code_lines = []
            in_code_block = False
            
            for line in lines:
                if line.startswith("```"):
                    in_code_block = not in_code_block
                    continue
                if in_code_block:
                    code_lines.append(line)
            
            if code_lines:
                return "\n".join(code_lines)
        
        return response
    
    async def process_task(self, task: Any) -> Any:
        """Process a task object."""
        if hasattr(task, 'description'):
            context = task.context if hasattr(task, 'context') else ""
            return await self.execute_task(task.description, str(context))
        return await self.execute_task(str(task))

"""Architect agent responsible for task decomposition and coordination."""

import json
import os
from typing import Any, Optional
from loguru import logger
from .base_agent import BaseAgent


ARCHITECT_SYSTEM_PROMPT = """You are an expert software architect specialized in breaking down complex coding projects into manageable tasks. You excel at:
- Analyzing project requirements and identifying components
- Decomposing work into specific, actionable tasks
- Classifying task complexity (SIMPLE, BOILERPLATE, COMPLEX)
- Understanding dependencies between tasks
- Providing clear, structured guidance

Always respond with structured JSON when decomposing projects."""


DECOMPOSE_PROMPT = """Analyze the following project and break it down into specific, actionable tasks.

Project Description:
{project_description}

{context_section}

Classify each task as one of:
- SIMPLE: Quick tasks like adding comments, simple functions, variable naming (1-20 lines)
- BOILERPLATE: Template generation, repetitive code, standard patterns
- COMPLEX: Algorithm design, refactoring, architecture decisions, integration (50+ lines)

Output Format (JSON only, no markdown):
{{
  "tasks": [
    {{
      "id": "task_001",
      "type": "SIMPLE|BOILERPLATE|COMPLEX",
      "description": "Clear description of what needs to be done",
      "file_path": "suggested/file/path.py",
      "dependencies": [],
      "estimated_lines": 10
    }}
  ],
  "execution_order": ["task_001", "task_002"],
  "overall_strategy": "High-level approach explanation"
}}"""


REVIEW_PROMPT = """Review the following code result for correctness and quality.

Task: {task_description}
Code Result:
```
{code_result}
```

Provide a brief assessment:
1. Does it meet the requirements? (yes/no)
2. Any issues found?
3. Suggested improvements (if any)

Respond with JSON:
{{
  "approved": true/false,
  "issues": ["issue1", "issue2"],
  "suggestions": ["suggestion1"]
}}"""


class ArchitectAgent(BaseAgent):
    """Architect agent for project planning and task decomposition."""
    
    def __init__(self, ollama_client: Any, model: str = None):
        # Use environment variable or default
        if model is None:
            model = os.getenv("ARCHITECT_MODEL", "llama3.1:8b")
        super().__init__(
            name="Architect",
            model=model,
            ollama_client=ollama_client,
            temperature=0.3,
            max_tokens=4096,
            system_prompt=ARCHITECT_SYSTEM_PROMPT
        )
    
    async def decompose_project(self, project_description: str, context: str = "") -> dict:
        """Decompose a project into actionable tasks."""
        logger.info("Decomposing project into tasks...")
        
        context_section = f"Codebase Context:\n{context}" if context else ""
        prompt = DECOMPOSE_PROMPT.format(
            project_description=project_description,
            context_section=context_section
        )
        
        response = await self.send_message(prompt)
        
        try:
            # Extract JSON from response
            json_str = response
            if "```" in response:
                # Extract from code block
                start = response.find("{")
                end = response.rfind("}") + 1
                json_str = response[start:end]
            
            result = json.loads(json_str)
            logger.info(f"Decomposed into {len(result.get('tasks', []))} tasks")
            return result
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse architect response: {e}")
            return {"tasks": [], "execution_order": [], "overall_strategy": "Failed to parse"}
    
    async def classify_task(self, task_description: str) -> str:
        """Classify a single task type."""
        prompt = f"""Classify this coding task as SIMPLE, BOILERPLATE, or COMPLEX:

Task: {task_description}

SIMPLE: Quick functions, comments, simple logic (1-20 lines)
BOILERPLATE: Templates, repetitive patterns, standard structures
COMPLEX: Algorithms, refactoring, architecture, integration (50+ lines)

Respond with only one word: SIMPLE, BOILERPLATE, or COMPLEX"""

        response = await self.send_message(prompt)
        classification = response.strip().upper()
        
        if classification not in ["SIMPLE", "BOILERPLATE", "COMPLEX"]:
            classification = "SIMPLE"  # Default fallback
        
        return classification
    
    async def review_work(self, task_description: str, code_result: str) -> dict:
        """Review completed work for quality."""
        prompt = REVIEW_PROMPT.format(
            task_description=task_description,
            code_result=code_result
        )
        
        response = await self.send_message(prompt)
        
        try:
            json_str = response
            if "```" in response:
                start = response.find("{")
                end = response.rfind("}") + 1
                json_str = response[start:end]
            
            return json.loads(json_str)
        except json.JSONDecodeError:
            return {"approved": True, "issues": [], "suggestions": []}
    
    async def integrate_results(self, results: list[dict]) -> str:
        """Integrate results from multiple workers into cohesive output."""
        prompt = f"""Integrate the following code results into a cohesive solution.

Results:
{json.dumps(results, indent=2)}

Provide:
1. The integrated code
2. Any necessary imports at the top
3. Brief explanation of how components connect"""

        return await self.send_message(prompt)
    
    async def process_task(self, task: Any) -> Any:
        """Process architect-specific tasks."""
        if hasattr(task, 'description'):
            return await self.decompose_project(task.description)
        return None

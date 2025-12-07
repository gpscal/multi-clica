"""Coordinator for managing agent pool and task execution."""

import asyncio
from typing import Optional
from loguru import logger

from agents.architect import ArchitectAgent
from agents.worker import WorkerAgent, WorkerType
from utils.ollama_client import OllamaClient
from orchestration.task_manager import TaskManager, Task, TaskType, TaskStatus


class WorkerPool:
    """Manages a pool of worker agents."""
    
    def __init__(self, ollama_client: OllamaClient, config: dict = None):
        config = config or {}
        
        # Create worker pools based on configuration
        simple_count = config.get("simple_count", 4)
        boilerplate_count = config.get("boilerplate_count", 2)
        complex_count = config.get("complex_count", 1)
        
        self.simple_workers = [
            WorkerAgent(WorkerType.SIMPLE, i, ollama_client)
            for i in range(simple_count)
        ]
        self.boilerplate_workers = [
            WorkerAgent(WorkerType.BOILERPLATE, i, ollama_client)
            for i in range(boilerplate_count)
        ]
        self.complex_workers = [
            WorkerAgent(WorkerType.COMPLEX, i, ollama_client)
            for i in range(complex_count)
        ]
        
        logger.info(f"Worker pool initialized: {simple_count} simple, {boilerplate_count} boilerplate, {complex_count} complex")
    
    def get_available_worker(self, task_type: TaskType) -> Optional[WorkerAgent]:
        """Get an available worker for the given task type."""
        pool = self._get_pool(task_type)
        
        for worker in pool:
            if not worker.is_busy:
                return worker
        
        return None
    
    def _get_pool(self, task_type: TaskType) -> list[WorkerAgent]:
        """Get the worker pool for a task type."""
        if task_type == TaskType.SIMPLE:
            return self.simple_workers
        elif task_type == TaskType.BOILERPLATE:
            return self.boilerplate_workers
        else:
            return self.complex_workers
    
    def get_all_workers(self) -> list[WorkerAgent]:
        """Get all workers."""
        return self.simple_workers + self.boilerplate_workers + self.complex_workers
    
    def get_busy_count(self) -> int:
        """Get count of busy workers."""
        return sum(1 for w in self.get_all_workers() if w.is_busy)
    
    def get_available_count(self) -> int:
        """Get count of available workers."""
        return sum(1 for w in self.get_all_workers() if not w.is_busy)


class Coordinator:
    """Coordinates task execution across architect and workers."""
    
    def __init__(self, ollama_client: OllamaClient = None, config: dict = None):
        self.ollama_client = ollama_client or OllamaClient()
        self.config = config or {}
        
        # Initialize components
        self.architect = ArchitectAgent(self.ollama_client)
        self.worker_pool = WorkerPool(self.ollama_client, config)
        self.task_manager = TaskManager()
        
        logger.info("Coordinator initialized")
    
    async def run_project(self, project_description: str, context: str = "") -> dict:
        """Run a complete project from description to code."""
        logger.info(f"Starting project: {project_description[:100]}...")
        
        # Step 1: Decompose project into tasks
        decomposition = await self.architect.decompose_project(project_description, context)
        
        if not decomposition.get("tasks"):
            logger.error("Failed to decompose project into tasks")
            return {"success": False, "error": "Task decomposition failed"}
        
        # Step 2: Create tasks from decomposition
        tasks = self.task_manager.create_tasks_from_decomposition(decomposition)
        logger.info(f"Created {len(tasks)} tasks")
        
        # Step 3: Execute tasks
        results = await self._execute_all_tasks()
        
        # Step 4: Integrate results if multiple tasks
        final_output = results
        if len(results) > 1:
            integration = await self.architect.integrate_results(results)
            final_output = {"results": results, "integration": integration}
        
        return {
            "success": True,
            "strategy": decomposition.get("overall_strategy", ""),
            "task_summary": self.task_manager.get_status_summary(),
            "output": final_output
        }
    
    async def _execute_all_tasks(self) -> list[dict]:
        """Execute all pending tasks with parallel worker dispatch."""
        results = []
        
        while self.task_manager.get_pending_count() > 0:
            # Get tasks that can be executed in parallel
            parallel_tasks = []
            
            for task_type in [TaskType.SIMPLE, TaskType.BOILERPLATE, TaskType.COMPLEX]:
                task = self.task_manager.get_next_task(task_type)
                while task:
                    worker = self.worker_pool.get_available_worker(task.type)
                    if worker:
                        parallel_tasks.append((task, worker))
                        self.task_manager.start_task(task.id, worker.name)
                        task = self.task_manager.get_next_task(task_type)
                    else:
                        break
            
            if not parallel_tasks:
                # No workers available, wait a bit
                await asyncio.sleep(0.5)
                continue
            
            # Execute tasks in parallel
            task_results = await asyncio.gather(
                *[self._execute_task(task, worker) for task, worker in parallel_tasks],
                return_exceptions=True
            )
            
            # Process results
            for (task, _), result in zip(parallel_tasks, task_results):
                if isinstance(result, Exception):
                    self.task_manager.fail_task(task.id, str(result))
                elif result.get("success"):
                    self.task_manager.complete_task(task.id, result.get("code", ""))
                    results.append({
                        "task_id": task.id,
                        "description": task.description,
                        "file_path": task.file_path,
                        "code": result.get("code", "")
                    })
                else:
                    self.task_manager.fail_task(task.id, result.get("error", "Unknown error"))
        
        return results
    
    async def _execute_task(self, task: Task, worker: WorkerAgent) -> dict:
        """Execute a single task with a worker."""
        try:
            context = str(task.context) if task.context else ""
            result = await worker.execute_task(task.description, context)
            return result
        except Exception as e:
            logger.error(f"Task execution failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def execute_single_task(self, description: str, task_type: str = "simple") -> dict:
        """Execute a single task without full project workflow."""
        task_type_enum = TaskType(task_type.lower())
        worker = self.worker_pool.get_available_worker(task_type_enum)
        
        if not worker:
            return {"success": False, "error": "No available workers"}
        
        result = await worker.execute_task(description)
        return result
    
    def get_status(self) -> dict:
        """Get current coordinator status."""
        return {
            "tasks": self.task_manager.get_status_summary(),
            "workers": {
                "total": len(self.worker_pool.get_all_workers()),
                "busy": self.worker_pool.get_busy_count(),
                "available": self.worker_pool.get_available_count()
            }
        }

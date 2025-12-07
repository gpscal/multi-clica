"""Task management with Pydantic models and task lifecycle handling."""

import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field
from loguru import logger


class TaskType(Enum):
    """Types of coding tasks."""
    SIMPLE = "simple"
    BOILERPLATE = "boilerplate"
    COMPLEX = "complex"


class TaskStatus(Enum):
    """Task lifecycle status."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class Task(BaseModel):
    """Task data model."""
    id: str = Field(default_factory=lambda: f"task_{uuid.uuid4().hex[:8]}")
    type: TaskType = TaskType.SIMPLE
    description: str
    file_path: Optional[str] = None
    context: dict = Field(default_factory=dict)
    dependencies: list[str] = Field(default_factory=list)
    status: TaskStatus = TaskStatus.PENDING
    assigned_to: Optional[str] = None
    result: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    estimated_lines: int = 10


class TaskManager:
    """Manages task creation, lifecycle, and dependency tracking."""
    
    def __init__(self):
        self.tasks: dict[str, Task] = {}
        self.execution_order: list[str] = []
        logger.info("TaskManager initialized")
    
    def create_task(
        self,
        description: str,
        task_type: TaskType = TaskType.SIMPLE,
        file_path: str = None,
        context: dict = None,
        dependencies: list[str] = None
    ) -> Task:
        """Create a new task."""
        task = Task(
            description=description,
            type=task_type,
            file_path=file_path,
            context=context or {},
            dependencies=dependencies or []
        )
        self.tasks[task.id] = task
        self.execution_order.append(task.id)
        logger.debug(f"Created task: {task.id} ({task.type.value})")
        return task
    
    def create_tasks_from_decomposition(self, decomposition: dict) -> list[Task]:
        """Create tasks from architect's decomposition output."""
        tasks = []
        
        for task_data in decomposition.get("tasks", []):
            task_type = TaskType(task_data.get("type", "simple").lower())
            
            task = Task(
                id=task_data.get("id", f"task_{uuid.uuid4().hex[:8]}"),
                type=task_type,
                description=task_data.get("description", ""),
                file_path=task_data.get("file_path"),
                context=task_data.get("context", {}),
                dependencies=task_data.get("dependencies", []),
                estimated_lines=task_data.get("estimated_lines", 10)
            )
            
            self.tasks[task.id] = task
            tasks.append(task)
        
        # Set execution order from decomposition
        self.execution_order = decomposition.get("execution_order", [t.id for t in tasks])
        
        logger.info(f"Created {len(tasks)} tasks from decomposition")
        return tasks
    
    def get_next_task(self, task_type: TaskType = None) -> Optional[Task]:
        """Get the next available task, optionally filtered by type."""
        for task_id in self.execution_order:
            task = self.tasks.get(task_id)
            if not task:
                continue
            
            # Skip if not pending
            if task.status != TaskStatus.PENDING:
                continue
            
            # Skip if type doesn't match (when specified)
            if task_type and task.type != task_type:
                continue
            
            # Check dependencies are completed
            if not self._dependencies_met(task):
                continue
            
            return task
        
        return None
    
    def _dependencies_met(self, task: Task) -> bool:
        """Check if all task dependencies are completed."""
        for dep_id in task.dependencies:
            dep_task = self.tasks.get(dep_id)
            if not dep_task or dep_task.status != TaskStatus.COMPLETED:
                return False
        return True
    
    def start_task(self, task_id: str, worker_name: str) -> bool:
        """Mark a task as in progress."""
        task = self.tasks.get(task_id)
        if not task:
            return False
        
        task.status = TaskStatus.IN_PROGRESS
        task.assigned_to = worker_name
        task.started_at = datetime.now()
        logger.debug(f"Task {task_id} started by {worker_name}")
        return True
    
    def complete_task(self, task_id: str, result: str) -> bool:
        """Mark a task as completed with result."""
        task = self.tasks.get(task_id)
        if not task:
            return False
        
        task.status = TaskStatus.COMPLETED
        task.result = result
        task.completed_at = datetime.now()
        logger.info(f"Task {task_id} completed")
        return True
    
    def fail_task(self, task_id: str, error: str) -> bool:
        """Mark a task as failed."""
        task = self.tasks.get(task_id)
        if not task:
            return False
        
        task.status = TaskStatus.FAILED
        task.error = error
        task.completed_at = datetime.now()
        logger.warning(f"Task {task_id} failed: {error}")
        return True
    
    def get_pending_count(self) -> int:
        """Get count of pending tasks."""
        return sum(1 for t in self.tasks.values() if t.status == TaskStatus.PENDING)
    
    def get_completed_count(self) -> int:
        """Get count of completed tasks."""
        return sum(1 for t in self.tasks.values() if t.status == TaskStatus.COMPLETED)
    
    def get_failed_count(self) -> int:
        """Get count of failed tasks."""
        return sum(1 for t in self.tasks.values() if t.status == TaskStatus.FAILED)
    
    def get_all_results(self) -> list[dict]:
        """Get results from all completed tasks."""
        return [
            {
                "id": task.id,
                "type": task.type.value,
                "description": task.description,
                "file_path": task.file_path,
                "result": task.result
            }
            for task in self.tasks.values()
            if task.status == TaskStatus.COMPLETED
        ]
    
    def get_status_summary(self) -> dict:
        """Get a summary of task statuses."""
        return {
            "total": len(self.tasks),
            "pending": self.get_pending_count(),
            "in_progress": sum(1 for t in self.tasks.values() if t.status == TaskStatus.IN_PROGRESS),
            "completed": self.get_completed_count(),
            "failed": self.get_failed_count()
        }

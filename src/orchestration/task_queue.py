"""Priority task queue for managing task execution order."""

import heapq
from dataclasses import dataclass, field
from typing import Any, Optional
from datetime import datetime
from loguru import logger


@dataclass(order=True)
class PriorityItem:
    """Wrapper for priority queue items."""
    priority: int
    timestamp: float = field(compare=False)
    item: Any = field(compare=False)


class TaskQueue:
    """Priority queue for tasks with support for different priorities."""
    
    # Priority levels (lower = higher priority)
    PRIORITY_HIGH = 0
    PRIORITY_NORMAL = 1
    PRIORITY_LOW = 2
    
    def __init__(self):
        self._queue: list[PriorityItem] = []
        self._task_ids: set[str] = set()
        logger.debug("TaskQueue initialized")
    
    def enqueue(self, task: Any, priority: int = PRIORITY_NORMAL) -> bool:
        """Add a task to the queue with specified priority."""
        task_id = getattr(task, 'id', str(task))
        
        if task_id in self._task_ids:
            logger.warning(f"Task {task_id} already in queue")
            return False
        
        item = PriorityItem(
            priority=priority,
            timestamp=datetime.now().timestamp(),
            item=task
        )
        heapq.heappush(self._queue, item)
        self._task_ids.add(task_id)
        logger.debug(f"Enqueued task {task_id} with priority {priority}")
        return True
    
    def dequeue(self) -> Optional[Any]:
        """Remove and return the highest priority task."""
        if not self._queue:
            return None
        
        item = heapq.heappop(self._queue)
        task_id = getattr(item.item, 'id', str(item.item))
        self._task_ids.discard(task_id)
        logger.debug(f"Dequeued task {task_id}")
        return item.item
    
    def peek(self) -> Optional[Any]:
        """Return the highest priority task without removing it."""
        if not self._queue:
            return None
        return self._queue[0].item
    
    def size(self) -> int:
        """Return the number of tasks in the queue."""
        return len(self._queue)
    
    def is_empty(self) -> bool:
        """Check if the queue is empty."""
        return len(self._queue) == 0
    
    def contains(self, task_id: str) -> bool:
        """Check if a task is in the queue."""
        return task_id in self._task_ids
    
    def clear(self):
        """Clear all tasks from the queue."""
        self._queue.clear()
        self._task_ids.clear()
        logger.debug("TaskQueue cleared")
    
    def get_all(self) -> list[Any]:
        """Get all tasks without removing them (ordered by priority)."""
        return [item.item for item in sorted(self._queue)]

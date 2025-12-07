"""Base agent class with common functionality for all agents."""

import asyncio
from abc import ABC, abstractmethod
from typing import Any, Optional
from loguru import logger
from pydantic import BaseModel


class AgentMessage(BaseModel):
    """Message structure for agent communication."""
    role: str
    content: str


class BaseAgent(ABC):
    """Base class for all agents with common functionality."""
    
    def __init__(
        self,
        name: str,
        model: str,
        ollama_client: Any,
        temperature: float = 0.3,
        max_tokens: int = 4096,
        system_prompt: str = ""
    ):
        self.name = name
        self.model = model
        self.ollama_client = ollama_client
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.system_prompt = system_prompt
        self.conversation_history: list[AgentMessage] = []
        self.is_busy = False
        
        logger.info(f"Initialized agent: {name} with model: {model}")
    
    async def send_message(self, message: str, retry_count: int = 3) -> str:
        """Send a message to the LLM and get a response with retry logic."""
        self.is_busy = True
        
        for attempt in range(retry_count):
            try:
                # Add user message to history
                self.conversation_history.append(AgentMessage(role="user", content=message))
                
                # Build messages for LLM
                messages = []
                if self.system_prompt:
                    messages.append({"role": "system", "content": self.system_prompt})
                messages.extend([{"role": m.role, "content": m.content} for m in self.conversation_history])
                
                # Call Ollama
                response = await self.ollama_client.chat(
                    model=self.model,
                    messages=messages,
                    options={
                        "temperature": self.temperature,
                        "num_predict": self.max_tokens
                    }
                )
                
                assistant_message = response.get("message", {}).get("content", "")
                
                # Add response to history
                self.conversation_history.append(AgentMessage(role="assistant", content=assistant_message))
                
                logger.debug(f"[{self.name}] Response received ({len(assistant_message)} chars)")
                self.is_busy = False
                return assistant_message
                
            except Exception as e:
                logger.warning(f"[{self.name}] Attempt {attempt + 1} failed: {e}")
                if attempt < retry_count - 1:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
                else:
                    logger.error(f"[{self.name}] All retry attempts failed")
                    self.is_busy = False
                    raise
        
        self.is_busy = False
        return ""
    
    def clear_history(self):
        """Clear conversation history."""
        self.conversation_history = []
        logger.debug(f"[{self.name}] Conversation history cleared")
    
    def get_history_length(self) -> int:
        """Get the number of messages in conversation history."""
        return len(self.conversation_history)
    
    @abstractmethod
    async def process_task(self, task: Any) -> Any:
        """Process a task - to be implemented by subclasses."""
        pass

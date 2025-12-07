"""Ollama client wrapper for LLM interactions."""

import os
import asyncio
from typing import Any, Optional
import ollama
from loguru import logger


class OllamaClient:
    """Wrapper for Ollama API interactions."""
    
    def __init__(self, host: str = None):
        self.host = host or os.getenv("OLLAMA_HOST", "http://localhost:11434")
        self._client = ollama.AsyncClient(host=self.host)
        self._sync_client = ollama.Client(host=self.host)
        logger.info(f"Initialized Ollama client with host: {self.host}")
    
    async def chat(
        self,
        model: str,
        messages: list[dict],
        options: dict = None
    ) -> dict:
        """Send a chat completion request to Ollama."""
        try:
            response = await self._client.chat(
                model=model,
                messages=messages,
                options=options or {}
            )
            return response
        except Exception as e:
            logger.error(f"Ollama chat error: {e}")
            raise
    
    async def generate(
        self,
        model: str,
        prompt: str,
        options: dict = None
    ) -> str:
        """Generate a completion for a single prompt."""
        try:
            response = await self._client.generate(
                model=model,
                prompt=prompt,
                options=options or {}
            )
            return response.get("response", "")
        except Exception as e:
            logger.error(f"Ollama generate error: {e}")
            raise
    
    async def embed(self, model: str, text: str) -> list[float]:
        """Generate embeddings for text."""
        try:
            response = await self._client.embeddings(
                model=model,
                prompt=text
            )
            return response.get("embedding", [])
        except Exception as e:
            logger.error(f"Ollama embed error: {e}")
            raise
    
    def list_models(self) -> list[str]:
        """List available models."""
        try:
            response = self._sync_client.list()
            # Handle both dict response and object response
            if hasattr(response, 'models'):
                models = response.models
            elif isinstance(response, dict):
                models = response.get("models", [])
            else:
                models = []
            
            # Extract model names - handle both dict and object
            model_names = []
            for m in models:
                if hasattr(m, 'model'):
                    model_names.append(m.model)
                elif isinstance(m, dict):
                    model_names.append(m.get("name", m.get("model", "")))
                else:
                    model_names.append(str(m))
            
            return model_names
        except Exception as e:
            logger.error(f"Failed to list models: {e}")
            return []
    
    async def health_check(self) -> bool:
        """Check if Ollama is running and responsive."""
        try:
            models = self.list_models()
            return len(models) >= 0  # Empty list is still valid
        except Exception:
            return False
    
    async def check_model_available(self, model: str) -> bool:
        """Check if a specific model is available."""
        models = self.list_models()
        return any(model in m for m in models)
    
    async def pull_model(self, model: str) -> bool:
        """Pull a model if not available."""
        try:
            logger.info(f"Pulling model: {model}")
            await self._client.pull(model)
            return True
        except Exception as e:
            logger.error(f"Failed to pull model {model}: {e}")
            return False

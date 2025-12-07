"""Context manager for codebase indexing and retrieval using ChromaDB."""

import os
from pathlib import Path
from typing import Optional
from loguru import logger

try:
    import chromadb
    from chromadb.config import Settings
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    logger.warning("ChromaDB not available. Context retrieval will be disabled.")

from utils.code_parser import CodeParser


class ContextManager:
    """Manages codebase context using ChromaDB for semantic search."""
    
    # File extensions to index
    INDEXABLE_EXTENSIONS = {".py", ".js", ".ts", ".go", ".rs", ".java", ".cpp", ".c", ".rb", ".md"}
    
    # Directories to skip
    SKIP_DIRS = {"node_modules", "__pycache__", ".git", "venv", ".venv", "dist", "build", ".tox"}
    
    def __init__(self, persist_directory: str = "data/vector_store"):
        self.persist_directory = persist_directory
        self.collection = None
        
        if CHROMADB_AVAILABLE:
            os.makedirs(persist_directory, exist_ok=True)
            self.client = chromadb.PersistentClient(path=persist_directory)
            self.collection = self.client.get_or_create_collection(
                name="codebase",
                metadata={"description": "Codebase context for multi-agent coder"}
            )
            logger.info(f"Initialized ChromaDB at {persist_directory}")
        else:
            self.client = None
    
    def index_codebase(self, directory: str) -> int:
        """Index all code files in a directory."""
        if not CHROMADB_AVAILABLE or self.collection is None:
            logger.warning("ChromaDB not available, skipping indexing")
            return 0
        
        directory = Path(directory)
        if not directory.exists():
            logger.error(f"Directory not found: {directory}")
            return 0
        
        indexed_count = 0
        documents = []
        metadatas = []
        ids = []
        
        for file_path in directory.rglob("*"):
            # Skip directories and non-indexable files
            if file_path.is_dir():
                continue
            if any(skip in file_path.parts for skip in self.SKIP_DIRS):
                continue
            if file_path.suffix not in self.INDEXABLE_EXTENSIONS:
                continue
            
            try:
                content = file_path.read_text(encoding="utf-8", errors="ignore")
                
                # Chunk large files
                chunks = CodeParser.chunk_code(content, chunk_size=300, overlap=30)
                
                for i, chunk in enumerate(chunks):
                    doc_id = f"{file_path}:{i}"
                    documents.append(chunk)
                    metadatas.append({
                        "file_path": str(file_path),
                        "language": CodeParser.detect_language(str(file_path)),
                        "chunk_index": i
                    })
                    ids.append(doc_id)
                    indexed_count += 1
                    
            except Exception as e:
                logger.warning(f"Failed to index {file_path}: {e}")
        
        # Add to collection in batches
        if documents:
            batch_size = 100
            for i in range(0, len(documents), batch_size):
                self.collection.add(
                    documents=documents[i:i+batch_size],
                    metadatas=metadatas[i:i+batch_size],
                    ids=ids[i:i+batch_size]
                )
        
        logger.info(f"Indexed {indexed_count} chunks from {directory}")
        return indexed_count
    
    def retrieve_context(self, query: str, top_k: int = 5) -> list[dict]:
        """Retrieve relevant code context for a query."""
        if not CHROMADB_AVAILABLE or self.collection is None:
            return []
        
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=top_k
            )
            
            contexts = []
            if results and results["documents"]:
                for i, doc in enumerate(results["documents"][0]):
                    metadata = results["metadatas"][0][i] if results["metadatas"] else {}
                    contexts.append({
                        "content": doc,
                        "file_path": metadata.get("file_path", "unknown"),
                        "language": metadata.get("language", "unknown"),
                        "distance": results["distances"][0][i] if results["distances"] else 0
                    })
            
            return contexts
        except Exception as e:
            logger.error(f"Context retrieval failed: {e}")
            return []
    
    def get_file_context(self, file_path: str) -> Optional[str]:
        """Get full content of a specific file."""
        try:
            return Path(file_path).read_text(encoding="utf-8")
        except Exception as e:
            logger.error(f"Failed to read file {file_path}: {e}")
            return None
    
    def summarize_codebase(self, directory: str) -> dict:
        """Generate a summary of the codebase structure."""
        directory = Path(directory)
        summary = {
            "total_files": 0,
            "languages": {},
            "structure": []
        }
        
        for file_path in directory.rglob("*"):
            if file_path.is_dir():
                continue
            if any(skip in file_path.parts for skip in self.SKIP_DIRS):
                continue
            
            ext = file_path.suffix
            if ext in self.INDEXABLE_EXTENSIONS:
                summary["total_files"] += 1
                lang = CodeParser.detect_language(str(file_path))
                summary["languages"][lang] = summary["languages"].get(lang, 0) + 1
                
                # Add to structure (limited depth)
                rel_path = file_path.relative_to(directory)
                if len(rel_path.parts) <= 3:
                    summary["structure"].append(str(rel_path))
        
        return summary
    
    def clear_index(self):
        """Clear the vector store index."""
        if CHROMADB_AVAILABLE and self.client:
            try:
                self.client.delete_collection("codebase")
                self.collection = self.client.create_collection(
                    name="codebase",
                    metadata={"description": "Codebase context for multi-agent coder"}
                )
                logger.info("Index cleared")
            except Exception as e:
                logger.error(f"Failed to clear index: {e}")

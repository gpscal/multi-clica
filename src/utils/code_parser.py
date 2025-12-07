"""Code parsing utilities for analyzing source files."""

import os
import ast
from pathlib import Path
from typing import Any
from loguru import logger


class CodeParser:
    """Utilities for parsing and analyzing code."""
    
    # Supported language extensions
    LANGUAGE_MAP = {
        ".py": "python",
        ".js": "javascript",
        ".ts": "typescript",
        ".go": "go",
        ".rs": "rust",
        ".java": "java",
        ".cpp": "cpp",
        ".c": "c",
        ".rb": "ruby",
        ".php": "php"
    }
    
    @staticmethod
    def detect_language(file_path: str) -> str:
        """Detect programming language from file extension."""
        ext = Path(file_path).suffix.lower()
        return CodeParser.LANGUAGE_MAP.get(ext, "unknown")
    
    @staticmethod
    def extract_python_structure(code: str) -> dict:
        """Extract structure from Python code using AST."""
        try:
            tree = ast.parse(code)
            
            structure = {
                "imports": [],
                "classes": [],
                "functions": [],
                "variables": []
            }
            
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        structure["imports"].append(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    for alias in node.names:
                        structure["imports"].append(f"{module}.{alias.name}")
                elif isinstance(node, ast.ClassDef):
                    methods = [n.name for n in node.body if isinstance(n, ast.FunctionDef)]
                    structure["classes"].append({
                        "name": node.name,
                        "methods": methods,
                        "line": node.lineno
                    })
                elif isinstance(node, ast.FunctionDef) and not any(
                    node.lineno >= c.get("line", 0) for c in structure["classes"]
                ):
                    structure["functions"].append({
                        "name": node.name,
                        "args": [arg.arg for arg in node.args.args],
                        "line": node.lineno
                    })
            
            return structure
        except SyntaxError as e:
            logger.warning(f"Failed to parse Python code: {e}")
            return {}
    
    @staticmethod
    def chunk_code(code: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
        """Split code into overlapping chunks for embedding."""
        lines = code.split("\n")
        chunks = []
        
        i = 0
        while i < len(lines):
            end = min(i + chunk_size, len(lines))
            chunk = "\n".join(lines[i:end])
            chunks.append(chunk)
            i += chunk_size - overlap
        
        return chunks
    
    @staticmethod
    def extract_functions(code: str, language: str = "python") -> list[dict]:
        """Extract function definitions from code."""
        if language == "python":
            return CodeParser._extract_python_functions(code)
        # Add other language support as needed
        return []
    
    @staticmethod
    def _extract_python_functions(code: str) -> list[dict]:
        """Extract Python function definitions."""
        try:
            tree = ast.parse(code)
            functions = []
            
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    # Get the function source
                    func_lines = code.split("\n")[node.lineno - 1:node.end_lineno]
                    
                    functions.append({
                        "name": node.name,
                        "args": [arg.arg for arg in node.args.args],
                        "start_line": node.lineno,
                        "end_line": node.end_lineno,
                        "source": "\n".join(func_lines),
                        "docstring": ast.get_docstring(node)
                    })
            
            return functions
        except SyntaxError:
            return []
    
    @staticmethod
    def get_imports(code: str, language: str = "python") -> list[str]:
        """Extract import statements from code."""
        if language == "python":
            structure = CodeParser.extract_python_structure(code)
            return structure.get("imports", [])
        return []
    
    @staticmethod
    def validate_syntax(code: str, language: str = "python") -> tuple[bool, str]:
        """Validate code syntax."""
        if language == "python":
            try:
                ast.parse(code)
                return True, ""
            except SyntaxError as e:
                return False, f"Line {e.lineno}: {e.msg}"
        return True, ""  # Default to valid for unknown languages

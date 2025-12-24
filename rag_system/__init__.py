"""
RAG System for AI Network Agent
Provides persistent, searchable memory of device configurations and firewall rules
"""

from .rag_manager import RAGManager
from .embeddings_manager import EmbeddingsManager
from .chromadb_manager import ChromaDBManager
from .device_data_extractor import DeviceDataExtractor
from .query_engine import QueryEngine
from .claude_rag_interface import ClaudeRAGInterface

__version__ = "1.0.0"
__all__ = [
    "RAGManager",
    "EmbeddingsManager",
    "ChromaDBManager",
    "DeviceDataExtractor",
    "QueryEngine",
    "ClaudeRAGInterface"
]

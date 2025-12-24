"""
RAG Manager - Main Orchestrator
Coordinates all RAG system components for device configuration indexing and querying
"""

import logging
from typing import Dict, List, Any, Optional
from pathlib import Path
import hashlib
import json

from .embeddings_manager import EmbeddingsManager
from .chromadb_manager import ChromaDBManager
from .device_data_extractor import DeviceDataExtractor
from .query_engine import QueryEngine
from .claude_rag_interface import ClaudeRAGInterface

logger = logging.getLogger(__name__)


class RAGManager:
    """
    Main RAG system orchestrator
    Provides high-level API for indexing devices and querying configurations
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize RAG Manager

        Args:
            config: Optional configuration dict with keys:
                   - embedding_model: str
                   - chroma_persist_dir: str
                   - models_cache_dir: str
                   - top_k_results: int
                   - similarity_threshold: float
                   - use_claude_for_queries: bool
                   - fallback_to_ollama: bool
                   - ollama_url: str
                   - claude_api_key: str
                   - claude_model: str
        """
        # Default configuration
        default_config = {
            "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
            "chroma_persist_dir": "./chroma_db",
            "models_cache_dir": "./models",
            "top_k_results": 5,
            "similarity_threshold": 0.7,
            "use_claude_for_queries": True,
            "fallback_to_ollama": True,
            "ollama_url": "http://192.168.178.154:11434",
            "claude_api_key": None,
            "claude_model": "claude-opus-4-5-20251101"
        }

        self.config = {**default_config, **(config or {})}

        # Initialize components
        logger.info("Initializing RAG System...")

        try:
            # Embeddings Manager (local, offline-capable)
            self.embeddings_manager = EmbeddingsManager(
                model_name=self.config["embedding_model"],
                cache_dir=self.config["models_cache_dir"]
            )

            # ChromaDB Manager (persistent vector database)
            self.chromadb_manager = ChromaDBManager(
                persist_dir=self.config["chroma_persist_dir"]
            )

            # Device Data Extractor (parsers)
            self.device_extractor = DeviceDataExtractor()

            # Claude/DeepSeek RAG Interface (LLM)
            use_ds = self.config.get("use_deepseek", False)
            ds_key = self.config.get("deepseek_api_key")
            logger.info(f"Initializing LLM interface: use_deepseek={use_ds}, deepseek_api_key={'SET' if ds_key else 'NOT SET'}")

            self.claude_interface = ClaudeRAGInterface(
                api_key=self.config["claude_api_key"],
                model=self.config["claude_model"],
                ollama_url=self.config["ollama_url"],
                fallback_to_ollama=self.config["fallback_to_ollama"],
                use_deepseek=use_ds,
                deepseek_api_key=ds_key,
                deepseek_base_url=self.config.get("deepseek_base_url", "https://api.deepseek.com/v1"),
                deepseek_model=self.config.get("deepseek_model", "deepseek-chat")
            )

            # Query Engine (hybrid search)
            self.query_engine = QueryEngine(
                embeddings_manager=self.embeddings_manager,
                chromadb_manager=self.chromadb_manager,
                claude_interface=self.claude_interface,
                top_k=self.config["top_k_results"],
                similarity_threshold=self.config["similarity_threshold"]
            )

            # State tracking
            self._indexed_devices = {}  # device_name -> hash
            self._index_file = Path(self.config["chroma_persist_dir"]) / "index_state.json"
            self._load_index_state()

            logger.info("RAG System initialized successfully")
            self.initialized = True

        except Exception as e:
            logger.error(f"Failed to initialize RAG System: {e}")
            self.initialized = False
            raise

    def index_device(
        self,
        device_name: str,
        device_type: str,
        vendor: str,
        device_output: Dict[str, str],
        device_ip: Optional[str] = None,
        force_reindex: bool = False
    ) -> Dict[str, Any]:
        """
        Index a device's configuration into the RAG system

        Args:
            device_name: Device identifier
            device_type: Device type (e.g., paloalto_panos, cisco_ios)
            vendor: Vendor name (e.g., Palo Alto Networks, Cisco)
            device_output: Dict of command outputs {command: output}
            device_ip: Optional device IP address
            force_reindex: Force re-indexing even if unchanged

        Returns:
            Dict with indexing results
        """
        logger.info(f"Indexing device: {device_name} ({vendor})")

        try:
            # Check if device data has changed (skip if unchanged)
            if not force_reindex:
                current_hash = self._hash_device_data(device_output)
                if device_name in self._indexed_devices and self._indexed_devices[device_name] == current_hash:
                    logger.info(f"Device {device_name} unchanged, skipping re-index")
                    return {
                        "success": True,
                        "device_name": device_name,
                        "status": "unchanged",
                        "documents_added": 0
                    }

            # Extract and structure device data
            documents = self.device_extractor.extract_device_data(
                device_name=device_name,
                device_type=device_type,
                vendor=vendor,
                device_output=device_output,
                device_ip=device_ip
            )

            if not documents:
                logger.warning(f"No data extracted from {device_name}")
                return {
                    "success": False,
                    "device_name": device_name,
                    "status": "no_data",
                    "documents_added": 0
                }

            # Generate embeddings
            logger.info(f"Generating embeddings for {len(documents)} documents...")
            embeddings = self.embeddings_manager.embed_texts(
                [doc["content"] for doc in documents],
                show_progress=False
            )

            # Clear old device data
            self.chromadb_manager.clear_device_data(device_name)

            # Add to ChromaDB
            doc_ids = [f"{device_name}_{i}" for i in range(len(documents))]
            success = self.chromadb_manager.add_documents(
                documents=[doc["content"] for doc in documents],
                metadatas=[doc["metadata"] for doc in documents],
                embeddings=embeddings.tolist(),
                ids=doc_ids
            )

            if success:
                # Update index state
                self._indexed_devices[device_name] = self._hash_device_data(device_output)
                self._save_index_state()

                logger.info(f"Successfully indexed {device_name}: {len(documents)} documents")
                return {
                    "success": True,
                    "device_name": device_name,
                    "status": "indexed",
                    "documents_added": len(documents),
                    "data_types": list(set(doc["metadata"]["data_type"] for doc in documents))
                }
            else:
                logger.error(f"Failed to add documents to ChromaDB for {device_name}")
                return {
                    "success": False,
                    "device_name": device_name,
                    "status": "failed",
                    "documents_added": 0
                }

        except Exception as e:
            logger.error(f"Error indexing device {device_name}: {e}")
            return {
                "success": False,
                "device_name": device_name,
                "status": "error",
                "error": str(e),
                "documents_added": 0
            }

    def query(
        self,
        question: str,
        device_filter: Optional[List[str]] = None,
        data_type_filter: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Query the RAG system with a natural language question

        Args:
            question: Natural language query
            device_filter: Optional list of device names to search
            data_type_filter: Optional data type to filter (e.g., "firewall_rule")

        Returns:
            Dict with answer, sources, and metadata
        """
        logger.info(f"RAG Query: {question}")

        if not self.initialized:
            return {
                "success": False,
                "answer": "RAG system not initialized",
                "sources": [],
                "num_sources": 0
            }

        try:
            result = self.query_engine.query(
                user_question=question,
                device_filter=device_filter,
                data_type_filter=data_type_filter
            )

            return result

        except Exception as e:
            logger.error(f"Error processing query: {e}")
            return {
                "success": False,
                "answer": f"Error processing query: {str(e)}",
                "sources": [],
                "num_sources": 0,
                "error": str(e)
            }

    def update_device_index(self, device_name: str) -> Dict[str, Any]:
        """
        Update index for a specific device (alias for force re-index)

        Args:
            device_name: Device to update

        Returns:
            Update result
        """
        logger.info(f"Update requested for device: {device_name}")
        # This would require re-fetching device data
        # For now, just return status
        return {
            "success": False,
            "message": "Update requires re-fetching device data. Use index_device() instead."
        }

    def delete_device(self, device_name: str) -> bool:
        """
        Remove all indexed data for a device

        Args:
            device_name: Device to remove

        Returns:
            True if successful
        """
        logger.info(f"Deleting device from RAG: {device_name}")

        try:
            success = self.chromadb_manager.clear_device_data(device_name)

            if success and device_name in self._indexed_devices:
                del self._indexed_devices[device_name]
                self._save_index_state()

            return success

        except Exception as e:
            logger.error(f"Error deleting device {device_name}: {e}")
            return False

    def get_device_summary(self, device_name: str) -> Dict[str, Any]:
        """Get summary of indexed data for a device"""
        return self.query_engine.get_device_summary(device_name)

    def list_devices(self) -> List[str]:
        """Get list of all indexed devices"""
        return self.query_engine.list_devices()

    def get_status(self) -> Dict[str, Any]:
        """Get RAG system status and statistics"""
        stats = self.query_engine.get_stats()

        return {
            "initialized": self.initialized,
            "indexed_devices": len(self._indexed_devices),
            "device_names": list(self._indexed_devices.keys()),
            "total_documents": stats["database"]["total_documents"],
            "deepseek_available": stats["llm"].get("deepseek_available", False),
            "claude_available": stats["llm"]["claude_available"],
            "ollama_available": stats["llm"]["ollama_available"],
            "primary_llm": stats["llm"].get("primary_llm", "None"),
            "embedding_model": self.config["embedding_model"],
            "vector_dimension": self.embeddings_manager.embedding_dimension,
            "configuration": {
                "top_k_results": self.config["top_k_results"],
                "similarity_threshold": self.config["similarity_threshold"],
                "fallback_to_ollama": self.config["fallback_to_ollama"]
            }
        }

    def test_system(self) -> Dict[str, Any]:
        """
        Test all RAG system components

        Returns:
            Test results dict
        """
        logger.info("Testing RAG system components...")

        results = {
            "embeddings": False,
            "chromadb": False,
            "claude": False,
            "ollama": False,
            "overall": False
        }

        try:
            # Test embeddings
            test_embedding = self.embeddings_manager.embed_text("test")
            results["embeddings"] = test_embedding is not None and len(test_embedding) > 0
            logger.info(f"Embeddings test: {'PASS' if results['embeddings'] else 'FAIL'}")

            # Test ChromaDB
            db_count = self.chromadb_manager.count()
            results["chromadb"] = db_count >= 0
            logger.info(f"ChromaDB test: {'PASS' if results['chromadb'] else 'FAIL'} ({db_count} docs)")

            # Test Claude and Ollama
            llm_tests = self.claude_interface.test_connection()
            results["claude"] = llm_tests.get("claude", False)
            results["ollama"] = llm_tests.get("ollama", False)
            logger.info(f"Claude test: {'PASS' if results['claude'] else 'FAIL'}")
            logger.info(f"Ollama test: {'PASS' if results['ollama'] else 'FAIL'}")

            # Overall status
            results["overall"] = (
                results["embeddings"] and
                results["chromadb"] and
                (results["claude"] or results["ollama"])
            )

            logger.info(f"RAG System test: {'PASS' if results['overall'] else 'FAIL'}")

        except Exception as e:
            logger.error(f"Error during system test: {e}")
            results["error"] = str(e)

        return results

    def _hash_device_data(self, device_output: Dict[str, str]) -> str:
        """Generate hash of device data to detect changes"""
        data_str = json.dumps(device_output, sort_keys=True)
        return hashlib.md5(data_str.encode()).hexdigest()

    def _load_index_state(self):
        """Load index state from disk"""
        if self._index_file.exists():
            try:
                with open(self._index_file, 'r') as f:
                    self._indexed_devices = json.load(f)
                logger.info(f"Loaded index state: {len(self._indexed_devices)} devices")
            except Exception as e:
                logger.warning(f"Failed to load index state: {e}")
                self._indexed_devices = {}

    def _save_index_state(self):
        """Save index state to disk"""
        try:
            self._index_file.parent.mkdir(exist_ok=True, parents=True)
            with open(self._index_file, 'w') as f:
                json.dump(self._indexed_devices, f, indent=2)
            logger.debug("Index state saved")
        except Exception as e:
            logger.warning(f"Failed to save index state: {e}")


# Singleton instance for global use
_global_rag_manager = None


def get_rag_manager(config: Optional[Dict[str, Any]] = None) -> Optional[RAGManager]:
    """
    Get or create global RAG Manager instance

    Args:
        config: Optional configuration dict

    Returns:
        RAGManager instance or None if disabled/failed
    """
    global _global_rag_manager

    if _global_rag_manager is None:
        try:
            _global_rag_manager = RAGManager(config)
        except Exception as e:
            logger.error(f"Failed to create RAG Manager: {e}")
            return None

    return _global_rag_manager

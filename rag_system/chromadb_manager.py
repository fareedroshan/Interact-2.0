"""
ChromaDB Manager for RAG System
Handles vector database operations for persistent, searchable device configurations
"""

import logging
from pathlib import Path
from typing import List, Dict, Optional, Any
from datetime import datetime
import json

try:
    import chromadb
    from chromadb.config import Settings
except ImportError:
    raise ImportError("chromadb not installed. Run: pip install chromadb")

logger = logging.getLogger(__name__)


class ChromaDBManager:
    """
    Manages ChromaDB vector database for device configuration storage and retrieval
    Provides persistent, offline-capable vector search
    """

    def __init__(self, persist_dir: str = "./chroma_db", collection_name: str = "device_configs"):
        """
        Initialize ChromaDB manager

        Args:
            persist_dir: Directory for ChromaDB persistence
            collection_name: Name of the default collection
        """
        self.persist_dir = Path(persist_dir)
        self.persist_dir.mkdir(exist_ok=True, parents=True)
        self.collection_name = collection_name

        # Initialize ChromaDB client with persistence
        try:
            self.client = chromadb.PersistentClient(
                path=str(self.persist_dir),
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            logger.info(f"ChromaDB initialized at {self.persist_dir}")
        except Exception as e:
            logger.error(f"Failed to initialize ChromaDB: {e}")
            raise

        # Get or create main collection
        self.collection = self._get_or_create_collection(collection_name)

    def _get_or_create_collection(self, name: str):
        """Get existing collection or create new one"""
        try:
            collection = self.client.get_or_create_collection(
                name=name,
                metadata={"description": "Network device configurations and firewall rules"}
            )
            logger.info(f"Collection '{name}' ready. Current count: {collection.count()}")
            return collection
        except Exception as e:
            logger.error(f"Error getting/creating collection: {e}")
            raise

    def add_documents(
        self,
        documents: List[str],
        metadatas: List[Dict[str, Any]],
        embeddings: List[List[float]],
        ids: Optional[List[str]] = None
    ) -> bool:
        """
        Add documents to the vector database

        Args:
            documents: List of text content
            metadatas: List of metadata dicts
            embeddings: List of embedding vectors
            ids: Optional list of unique IDs (auto-generated if None)

        Returns:
            True if successful
        """
        if not documents:
            logger.warning("No documents to add")
            return False

        # Auto-generate IDs if not provided
        if ids is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            ids = [f"doc_{timestamp}_{i}" for i in range(len(documents))]

        # Convert all metadata values to strings/ints/floats (ChromaDB requirement)
        sanitized_metadatas = []
        for meta in metadatas:
            sanitized = {}
            for key, value in meta.items():
                if isinstance(value, (list, dict)):
                    # Convert lists/dicts to JSON strings
                    sanitized[key] = json.dumps(value)
                elif isinstance(value, (str, int, float, bool)):
                    sanitized[key] = value
                elif value is None:
                    sanitized[key] = ""
                else:
                    sanitized[key] = str(value)
            sanitized_metadatas.append(sanitized)

        try:
            self.collection.add(
                documents=documents,
                metadatas=sanitized_metadatas,
                embeddings=embeddings,
                ids=ids
            )
            logger.info(f"Added {len(documents)} documents to collection '{self.collection_name}'")
            return True
        except Exception as e:
            logger.error(f"Error adding documents: {e}")
            return False

    def query(
        self,
        query_embeddings: List[List[float]],
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None,
        where_document: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Query the vector database with embedding vectors

        Args:
            query_embeddings: List of query embedding vectors
            n_results: Number of results to return per query
            where: Metadata filter (e.g., {"device_name": "PA01"})
            where_document: Document content filter

        Returns:
            Query results dict with ids, documents, metadatas, distances
        """
        try:
            results = self.collection.query(
                query_embeddings=query_embeddings,
                n_results=n_results,
                where=where,
                where_document=where_document
            )
            logger.info(f"Query returned {len(results['ids'][0])} results")
            return results
        except Exception as e:
            logger.error(f"Error querying collection: {e}")
            return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}

    def query_by_text(
        self,
        query_texts: List[str],
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Query using text (ChromaDB will auto-embed)
        Note: This requires ChromaDB's embedding function to be set

        Args:
            query_texts: List of query text strings
            n_results: Number of results per query
            where: Metadata filter

        Returns:
            Query results
        """
        try:
            results = self.collection.query(
                query_texts=query_texts,
                n_results=n_results,
                where=where
            )
            return results
        except Exception as e:
            logger.error(f"Error in text query: {e}")
            return {"ids": [[]], "documents": [[]], "metadatas": [[]], "distances": [[]]}

    def get_by_ids(self, ids: List[str]) -> Dict[str, Any]:
        """
        Retrieve specific documents by their IDs

        Args:
            ids: List of document IDs

        Returns:
            Dict with documents and metadatas
        """
        try:
            results = self.collection.get(ids=ids)
            return results
        except Exception as e:
            logger.error(f"Error retrieving documents by ID: {e}")
            return {"ids": [], "documents": [], "metadatas": []}

    def get_by_metadata(self, where: Dict[str, Any], limit: Optional[int] = None) -> Dict[str, Any]:
        """
        Get documents by metadata filter

        Args:
            where: Metadata filter dict
            limit: Maximum number of results

        Returns:
            Matching documents
        """
        try:
            results = self.collection.get(
                where=where,
                limit=limit
            )
            logger.info(f"Retrieved {len(results['ids'])} documents by metadata filter")
            return results
        except Exception as e:
            logger.error(f"Error getting documents by metadata: {e}")
            return {"ids": [], "documents": [], "metadatas": []}

    def update_documents(
        self,
        ids: List[str],
        documents: Optional[List[str]] = None,
        metadatas: Optional[List[Dict]] = None,
        embeddings: Optional[List[List[float]]] = None
    ) -> bool:
        """
        Update existing documents

        Args:
            ids: IDs of documents to update
            documents: New document content (optional)
            metadatas: New metadata (optional)
            embeddings: New embeddings (optional)

        Returns:
            True if successful
        """
        try:
            self.collection.update(
                ids=ids,
                documents=documents,
                metadatas=metadatas,
                embeddings=embeddings
            )
            logger.info(f"Updated {len(ids)} documents")
            return True
        except Exception as e:
            logger.error(f"Error updating documents: {e}")
            return False

    def delete_documents(self, ids: List[str]) -> bool:
        """
        Delete documents by ID

        Args:
            ids: List of document IDs to delete

        Returns:
            True if successful
        """
        try:
            self.collection.delete(ids=ids)
            logger.info(f"Deleted {len(ids)} documents")
            return True
        except Exception as e:
            logger.error(f"Error deleting documents: {e}")
            return False

    def delete_by_metadata(self, where: Dict[str, Any]) -> bool:
        """
        Delete documents by metadata filter

        Args:
            where: Metadata filter dict

        Returns:
            True if successful
        """
        try:
            self.collection.delete(where=where)
            logger.info(f"Deleted documents matching metadata filter")
            return True
        except Exception as e:
            logger.error(f"Error deleting by metadata: {e}")
            return False

    def count(self) -> int:
        """Get total number of documents in collection"""
        return self.collection.count()

    def clear_device_data(self, device_name: str) -> bool:
        """
        Remove all data for a specific device

        Args:
            device_name: Name of device to clear

        Returns:
            True if successful
        """
        return self.delete_by_metadata({"device_name": device_name})

    def get_device_summary(self, device_name: str) -> Dict[str, Any]:
        """
        Get summary of indexed data for a device

        Args:
            device_name: Device name

        Returns:
            Summary dict with counts by data_type
        """
        try:
            results = self.get_by_metadata({"device_name": device_name})

            summary = {
                "device_name": device_name,
                "total_documents": len(results["ids"]),
                "data_types": {}
            }

            # Count by data_type
            for meta in results["metadatas"]:
                data_type = meta.get("data_type", "unknown")
                summary["data_types"][data_type] = summary["data_types"].get(data_type, 0) + 1

            return summary
        except Exception as e:
            logger.error(f"Error getting device summary: {e}")
            return {}

    def get_all_devices(self) -> List[str]:
        """Get list of all indexed devices"""
        try:
            # Get all documents
            all_docs = self.collection.get()

            # Extract unique device names
            devices = set()
            for meta in all_docs["metadatas"]:
                if "device_name" in meta:
                    devices.add(meta["device_name"])

            return sorted(list(devices))
        except Exception as e:
            logger.error(f"Error getting device list: {e}")
            return []

    def get_stats(self) -> Dict[str, Any]:
        """Get database statistics"""
        try:
            total_docs = self.count()
            devices = self.get_all_devices()

            return {
                "total_documents": total_docs,
                "total_devices": len(devices),
                "devices": devices,
                "collection_name": self.collection_name,
                "persist_dir": str(self.persist_dir)
            }
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return {}

    def reset_collection(self) -> bool:
        """Clear all data from the collection (use with caution!)"""
        try:
            self.client.delete_collection(self.collection_name)
            self.collection = self._get_or_create_collection(self.collection_name)
            logger.warning(f"Collection '{self.collection_name}' has been reset")
            return True
        except Exception as e:
            logger.error(f"Error resetting collection: {e}")
            return False

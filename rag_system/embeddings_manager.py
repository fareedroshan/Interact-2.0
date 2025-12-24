"""
Embeddings Manager for RAG System
Handles local embedding generation using sentence-transformers
Provides offline-capable vector embeddings for device configurations
"""

import os
import logging
from pathlib import Path
from typing import List, Union
import numpy as np

try:
    from sentence_transformers import SentenceTransformer
except ImportError:
    raise ImportError("sentence-transformers not installed. Run: pip install sentence-transformers")

logger = logging.getLogger(__name__)


class EmbeddingsManager:
    """
    Manages embedding generation using local sentence-transformer models
    Provides offline-capable, persistent embedding functionality
    """

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2", cache_dir: str = "./models"):
        """
        Initialize the embeddings manager

        Args:
            model_name: HuggingFace model name (default: all-MiniLM-L6-v2)
            cache_dir: Directory to cache models locally for offline use
        """
        self.model_name = model_name
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True, parents=True)

        # Model will be loaded lazily on first use
        self._model = None
        self._embedding_dimension = None

        logger.info(f"EmbeddingsManager initialized with model: {model_name}")

    @property
    def model(self) -> SentenceTransformer:
        """Lazy load the embedding model"""
        if self._model is None:
            self._load_model()
        return self._model

    def _load_model(self):
        """Load or download the sentence-transformer model"""
        try:
            model_path = self.cache_dir / self.model_name.split("/")[-1]

            # Try to load from cache first
            if model_path.exists():
                logger.info(f"Loading cached model from {model_path}")
                self._model = SentenceTransformer(str(model_path), device='cpu')
            else:
                # Download and cache the model
                logger.info(f"Downloading model: {self.model_name} (first run only, ~80MB)")
                self._model = SentenceTransformer(self.model_name, device='cpu')

                # Save to cache for offline use
                logger.info(f"Caching model to {model_path}")
                self._model.save(str(model_path))

            # Get embedding dimension
            self._embedding_dimension = self._model.get_sentence_embedding_dimension()
            logger.info(f"Model loaded successfully on CPU. Embedding dimension: {self._embedding_dimension}")

        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            raise

    def embed_text(self, text: str) -> np.ndarray:
        """
        Generate embedding for a single text string

        Args:
            text: Input text to embed

        Returns:
            numpy array of shape (embedding_dimension,)
        """
        if not text or not text.strip():
            logger.warning("Empty text provided for embedding")
            return np.zeros(self.embedding_dimension)

        try:
            embedding = self.model.encode(text, convert_to_numpy=True, show_progress_bar=False)
            return embedding
        except Exception as e:
            logger.error(f"Error embedding text: {e}")
            raise

    def embed_texts(self, texts: List[str], batch_size: int = 32, show_progress: bool = True) -> np.ndarray:
        """
        Generate embeddings for multiple texts (batch processing)

        Args:
            texts: List of input texts to embed
            batch_size: Number of texts to process in parallel (default: 32)
            show_progress: Show progress bar during encoding

        Returns:
            numpy array of shape (num_texts, embedding_dimension)
        """
        if not texts:
            logger.warning("Empty text list provided for embedding")
            return np.array([])

        # Filter out empty texts
        non_empty_texts = [t if t and t.strip() else " " for t in texts]

        try:
            logger.info(f"Embedding {len(non_empty_texts)} texts in batches of {batch_size}")
            embeddings = self.model.encode(
                non_empty_texts,
                batch_size=batch_size,
                convert_to_numpy=True,
                show_progress_bar=show_progress,
                normalize_embeddings=True  # L2 normalization for better similarity
            )
            logger.info(f"Successfully embedded {len(embeddings)} texts")
            return embeddings
        except Exception as e:
            logger.error(f"Error embedding texts: {e}")
            raise

    def embed_documents(self, documents: List[dict]) -> List[dict]:
        """
        Embed a list of document dictionaries (with 'content' field)

        Args:
            documents: List of dicts with 'content' field to embed

        Returns:
            Same documents with 'embedding' field added
        """
        if not documents:
            return []

        # Extract content from documents
        contents = [doc.get('content', '') for doc in documents]

        # Generate embeddings
        embeddings = self.embed_texts(contents)

        # Add embeddings to documents
        for doc, embedding in zip(documents, embeddings):
            doc['embedding'] = embedding.tolist()  # Convert to list for JSON serialization

        logger.info(f"Added embeddings to {len(documents)} documents")
        return documents

    @property
    def embedding_dimension(self) -> int:
        """Get the embedding dimension of the current model"""
        if self._embedding_dimension is None:
            # Trigger model loading
            _ = self.model
        return self._embedding_dimension

    def similarity(self, embedding1: np.ndarray, embedding2: np.ndarray) -> float:
        """
        Calculate cosine similarity between two embeddings

        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector

        Returns:
            Cosine similarity score (0 to 1, higher is more similar)
        """
        # Normalize vectors
        norm1 = np.linalg.norm(embedding1)
        norm2 = np.linalg.norm(embedding2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        # Calculate cosine similarity
        similarity = np.dot(embedding1, embedding2) / (norm1 * norm2)
        return float(similarity)

    def get_model_info(self) -> dict:
        """Get information about the current embedding model"""
        return {
            "model_name": self.model_name,
            "embedding_dimension": self.embedding_dimension,
            "cache_dir": str(self.cache_dir),
            "model_loaded": self._model is not None
        }


# Singleton instance for global use
_global_embeddings_manager = None


def get_embeddings_manager(model_name: str = "sentence-transformers/all-MiniLM-L6-v2", cache_dir: str = "./models") -> EmbeddingsManager:
    """
    Get or create a global EmbeddingsManager instance

    Args:
        model_name: HuggingFace model name
        cache_dir: Directory to cache models

    Returns:
        EmbeddingsManager instance
    """
    global _global_embeddings_manager

    if _global_embeddings_manager is None:
        _global_embeddings_manager = EmbeddingsManager(model_name, cache_dir)

    return _global_embeddings_manager

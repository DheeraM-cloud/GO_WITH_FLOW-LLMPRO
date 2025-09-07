import os
import logging
import hashlib
from typing import List, Optional
from app.core.config import settings

logger = logging.getLogger(__name__)

class EmbeddingService:
    def __init__(self):
        self.model_name = "simple-hash-embeddings"
        self.embedding_dim = 384  # Standard embedding dimension
    
    def _load_model(self):
        """No model loading needed for simple hash-based embeddings"""
        pass
    
    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate simple hash-based embeddings for a list of texts"""
        try:
            embeddings = []
            for text in texts:
                embedding = self._text_to_embedding(text)
                embeddings.append(embedding)
            return embeddings
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            raise
    
    def generate_single_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text"""
        try:
            return self._text_to_embedding(text)
        except Exception as e:
            logger.error(f"Error generating single embedding: {e}")
            raise
    
    def _text_to_embedding(self, text: str) -> List[float]:
        """Convert text to a simple hash-based embedding"""
        try:
            # Create a hash of the text
            text_hash = hashlib.sha256(text.encode('utf-8')).hexdigest()
            
            # Convert hash to a list of floats
            embedding = []
            for i in range(0, len(text_hash), 2):
                # Take pairs of hex characters and convert to float
                hex_pair = text_hash[i:i+2]
                value = int(hex_pair, 16) / 255.0  # Normalize to 0-1
                embedding.append(value)
            
            # Pad or truncate to the desired dimension
            while len(embedding) < self.embedding_dim:
                embedding.append(0.0)
            
            return embedding[:self.embedding_dim]
            
        except Exception as e:
            logger.error(f"Error converting text to embedding: {e}")
            # Return a zero vector if there's an error
            return [0.0] * self.embedding_dim
    
    def get_embedding_dimension(self) -> int:
        """Get the dimension of the embeddings"""
        return self.embedding_dim
    
    def similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """Calculate cosine similarity between two embeddings"""
        try:
            # Simple dot product similarity (not true cosine similarity)
            if len(embedding1) != len(embedding2):
                return 0.0
            
            dot_product = sum(a * b for a, b in zip(embedding1, embedding2))
            return float(dot_product)
            
        except Exception as e:
            logger.error(f"Error calculating similarity: {e}")
            return 0.0
    
    def batch_similarity(self, query_embedding: List[float], embeddings: List[List[float]], top_k: int = 5) -> List[tuple]:
        """Find top-k most similar embeddings"""
        try:
            similarities = []
            
            for i, embedding in enumerate(embeddings):
                similarity = self.similarity(query_embedding, embedding)
                similarities.append((i, similarity))
            
            # Sort by similarity and return top-k
            similarities.sort(key=lambda x: x[1], reverse=True)
            return similarities[:top_k]
            
        except Exception as e:
            logger.error(f"Error calculating batch similarity: {e}")
            return []
import os
import logging
import json
import pickle
from typing import List, Dict, Any, Optional
from pathlib import Path
from app.core.config import settings

logger = logging.getLogger(__name__)

class VectorStoreService:
    def __init__(self):
        self.persist_directory = Path(settings.CHROMA_PERSIST_DIRECTORY)
        self.persist_directory.mkdir(exist_ok=True)
        self.collections = {}
        self._load_collections()
    
    def _load_collections(self):
        """Load existing collections from disk"""
        try:
            collections_file = self.persist_directory / "collections.json"
            if collections_file.exists():
                with open(collections_file, 'r') as f:
                    self.collections = json.load(f)
                logger.info(f"Loaded {len(self.collections)} collections")
        except Exception as e:
            logger.error(f"Error loading collections: {e}")
            self.collections = {}
    
    def _save_collections(self):
        """Save collections metadata to disk"""
        try:
            collections_file = self.persist_directory / "collections.json"
            with open(collections_file, 'w') as f:
                json.dump(self.collections, f)
        except Exception as e:
            logger.error(f"Error saving collections: {e}")
    
    def create_collection(self, collection_name: str) -> bool:
        """Create a new collection"""
        try:
            if collection_name not in self.collections:
                self.collections[collection_name] = {
                    "name": collection_name,
                    "created_at": str(Path().cwd()),
                    "count": 0
                }
                self._save_collections()
                logger.info(f"Created collection: {collection_name}")
            return True
        except Exception as e:
            logger.error(f"Error creating collection {collection_name}: {e}")
            return False
    
    def get_collection(self, collection_name: str) -> Optional[Dict[str, Any]]:
        """Get collection information"""
        try:
            if collection_name not in self.collections:
                # Create collection if it doesn't exist
                self.create_collection(collection_name)
            return self.collections.get(collection_name)
        except Exception as e:
            logger.error(f"Error getting collection {collection_name}: {e}")
            return None
    
    def add_embeddings(self, collection_name: str, embeddings: List[List[float]], 
                      documents: List[str], metadatas: List[Dict[str, Any]]) -> List[str]:
        """Add embeddings to a collection"""
        try:
            # Ensure collection exists
            self.get_collection(collection_name)
            
            # Generate IDs for the embeddings
            embedding_ids = []
            for i in range(len(embeddings)):
                embedding_id = f"{collection_name}_{i}_{len(self.collections[collection_name].get('embeddings', []))}"
                embedding_ids.append(embedding_id)
            
            # Store embeddings data
            collection_file = self.persist_directory / f"{collection_name}.pkl"
            
            # Load existing data or create new
            if collection_file.exists():
                with open(collection_file, 'rb') as f:
                    collection_data = pickle.load(f)
            else:
                collection_data = {
                    "embeddings": [],
                    "documents": [],
                    "metadatas": [],
                    "ids": []
                }
            
            # Add new data
            collection_data["embeddings"].extend(embeddings)
            collection_data["documents"].extend(documents)
            collection_data["metadatas"].extend(metadatas)
            collection_data["ids"].extend(embedding_ids)
            
            # Save to disk
            with open(collection_file, 'wb') as f:
                pickle.dump(collection_data, f)
            
            # Update collection metadata
            self.collections[collection_name]["count"] = len(collection_data["embeddings"])
            self._save_collections()
            
            logger.info(f"Added {len(embeddings)} embeddings to collection {collection_name}")
            return embedding_ids
            
        except Exception as e:
            logger.error(f"Error adding embeddings to {collection_name}: {e}")
            return []
    
    def search(self, collection_name: str, query_embedding: List[float], 
               n_results: int = 5) -> List[Dict[str, Any]]:
        """Search for similar embeddings in a collection"""
        try:
            collection_file = self.persist_directory / f"{collection_name}.pkl"
            
            if not collection_file.exists():
                logger.warning(f"Collection {collection_name} not found")
                return []
            
            # Load collection data
            with open(collection_file, 'rb') as f:
                collection_data = pickle.load(f)
            
            if not collection_data["embeddings"]:
                return []
            
            # Calculate similarities (simple dot product)
            similarities = []
            for i, embedding in enumerate(collection_data["embeddings"]):
                similarity = self._calculate_similarity(query_embedding, embedding)
                similarities.append({
                    "id": collection_data["ids"][i],
                    "distance": 1.0 - similarity,  # Convert similarity to distance
                    "document": collection_data["documents"][i],
                    "metadata": collection_data["metadatas"][i]
                })
            
            # Sort by distance (lower is better)
            similarities.sort(key=lambda x: x["distance"])
            
            return similarities[:n_results]
            
        except Exception as e:
            logger.error(f"Error searching collection {collection_name}: {e}")
            return []
    
    def _calculate_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """Calculate simple dot product similarity"""
        try:
            if len(embedding1) != len(embedding2):
                return 0.0
            
            dot_product = sum(a * b for a, b in zip(embedding1, embedding2))
            return float(dot_product)
            
        except Exception as e:
            logger.error(f"Error calculating similarity: {e}")
            return 0.0
    
    def delete_collection(self, collection_name: str) -> bool:
        """Delete a collection"""
        try:
            # Remove from memory
            if collection_name in self.collections:
                del self.collections[collection_name]
                self._save_collections()
            
            # Remove from disk
            collection_file = self.persist_directory / f"{collection_name}.pkl"
            if collection_file.exists():
                collection_file.unlink()
            
            logger.info(f"Deleted collection: {collection_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting collection {collection_name}: {e}")
            return False
    
    def list_collections(self) -> List[str]:
        """List all collection names"""
        try:
            return list(self.collections.keys())
        except Exception as e:
            logger.error(f"Error listing collections: {e}")
            return []
    
    def get_collection_count(self, collection_name: str) -> int:
        """Get the number of embeddings in a collection"""
        try:
            collection_file = self.persist_directory / f"{collection_name}.pkl"
            
            if not collection_file.exists():
                return 0
            
            with open(collection_file, 'rb') as f:
                collection_data = pickle.load(f)
            
            return len(collection_data.get("embeddings", []))
            
        except Exception as e:
            logger.error(f"Error getting collection count for {collection_name}: {e}")
            return 0
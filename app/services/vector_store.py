"""Vector store service using ChromaDB for document embeddings."""
import os
from typing import List, Optional, Dict
import chromadb
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer

from app.config import settings
from app.models.document import DocumentChunk, RetrievedContext


class VectorStoreService:
    """Service for managing document embeddings and similarity search."""
    
    def __init__(self):
        """Initialize ChromaDB client and embedding model."""
        # Ensure vector DB directory exists
        os.makedirs(settings.vector_db_path, exist_ok=True)
        
        # Initialize ChromaDB client with persistent storage
        self.client = chromadb.PersistentClient(
            path=settings.vector_db_path,
            settings=ChromaSettings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Initialize embedding model
        self.embedding_model = SentenceTransformer(settings.embedding_model)
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name=settings.collection_name,
            metadata={"description": "PDF document chunks with embeddings"}
        )
        
        # Cache for document IDs to avoid re-embedding
        self._document_cache: Dict[str, bool] = {}
    
    def _generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for a list of texts.
        
        Args:
            texts: List of text strings to embed
            
        Returns:
            List of embedding vectors
        """
        embeddings = self.embedding_model.encode(
            texts,
            show_progress_bar=False,
            convert_to_numpy=True
        )
        return embeddings.tolist()
    
    def is_document_cached(self, document_id: str) -> bool:
        """
        Check if a document is already in the vector store.
        
        Args:
            document_id: Unique document identifier
            
        Returns:
            True if document exists, False otherwise
        """
        if not settings.enable_cache:
            return False
        
        # Check in-memory cache first
        if document_id in self._document_cache:
            return self._document_cache[document_id]
        
        # Query ChromaDB for any chunks with this document_id
        try:
            results = self.collection.get(
                where={"document_id": document_id},
                limit=1
            )
            exists = len(results['ids']) > 0
            self._document_cache[document_id] = exists
            return exists
        except Exception:
            return False
    
    async def add_chunks(self, chunks: List[DocumentChunk]) -> int:
        """
        Add document chunks to the vector store with embeddings.
        
        Args:
            chunks: List of DocumentChunk objects to add
            
        Returns:
            Number of chunks added
        """
        if not chunks:
            return 0
        
        # Check if document is already cached
        document_id = chunks[0].document_id
        if self.is_document_cached(document_id):
            return 0  # Skip re-embedding
        
        # Prepare data for ChromaDB
        ids = [chunk.chunk_id for chunk in chunks]
        texts = [chunk.text for chunk in chunks]
        metadatas = [
            {
                "document_id": chunk.document_id,
                "page_number": chunk.page_number,
                "chunk_index": chunk.chunk_index,
                **chunk.metadata
            }
            for chunk in chunks
        ]
        
        # Generate embeddings
        embeddings = self._generate_embeddings(texts)
        
        # Add to ChromaDB
        self.collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas
        )
        
        # Update cache
        self._document_cache[document_id] = True
        
        return len(chunks)
    
    async def search(
        self,
        query: str,
        top_k: int = 3,
    ) -> List[RetrievedContext]:
        """
        Search for relevant document chunks using semantic similarity.
        
        Args:
            query: Search query text
            top_k: Number of top results to return
            
        Returns:
            List of RetrievedContext objects
        """
        # Generate query embedding
        query_embedding = self._generate_embeddings([query])[0]
        
        # Perform similarity search across all documents
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k
        )
        
        # Parse results into RetrievedContext objects
        contexts = []
        if results['ids'] and len(results['ids'][0]) > 0:
            for i in range(len(results['ids'][0])):
                context = RetrievedContext(
                    text=results['documents'][0][i],
                    document_id=results['metadatas'][0][i]['document_id'],
                    page_number=results['metadatas'][0][i]['page_number'],
                    relevance_score=1.0 - results['distances'][0][i]  # Convert distance to similarity
                )
                contexts.append(context)
        
        return contexts
    
    def get_collection_stats(self) -> Dict:
        """
        Get statistics about the vector store collection.
        
        Returns:
            Dictionary with collection statistics
        """
        count = self.collection.count()
        return {
            "total_chunks": count,
            "collection_name": settings.collection_name
        }
    
    def clear_collection(self):
        """Clear all data from the collection."""
        self.client.delete_collection(settings.collection_name)
        self.collection = self.client.get_or_create_collection(
            name=settings.collection_name,
            metadata={"description": "PDF document chunks with embeddings"}
        )
        self._document_cache.clear()

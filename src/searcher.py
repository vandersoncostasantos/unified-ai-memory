# ABOUTME: Searcher for unified AI memory - semantic search in Qdrant.
# ABOUTME: Queries Qdrant collection and returns formatted results.

import logging
from typing import List, Optional

from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer

from .config import Config
from .models import SearchResult, Chunk, Message
from datetime import datetime


logger = logging.getLogger(__name__)


class Searcher:
    """Handles semantic search in Qdrant."""
    
    def __init__(self, config: Config):
        self.config = config
        self.client = QdrantClient(url=config.qdrant_url)
        self.model = SentenceTransformer(config.embedding_model)
    
    def search(
        self,
        query: str,
        limit: Optional[int] = None,
        threshold: Optional[float] = None,
        source_filter: Optional[List[str]] = None,
    ) -> List[SearchResult]:
        """Perform semantic search."""
        limit = limit or self.config.search_default_limit
        threshold = threshold or self.config.search_default_threshold
        
        # Check collection exists
        collections = [c.name for c in self.client.get_collections().collections]
        if self.config.qdrant_collection not in collections:
            logger.warning(f"Collection {self.config.qdrant_collection} does not exist")
            return []
        
        # Generate query embedding
        logger.debug(f"Searching for: {query}")
        query_embedding = self.model.encode(query).tolist()
        
        # Build filter if source is specified
        search_filter = None
        if source_filter:
            from qdrant_client.models import Filter, FieldCondition, MatchAny
            search_filter = Filter(
                must=[
                    FieldCondition(
                        key="source",
                        match=MatchAny(any=source_filter)
                    )
                ]
            )
        
        # Search Qdrant
        results = self.client.query_points(
            collection_name=self.config.qdrant_collection,
            query=query_embedding,
            limit=limit,
            score_threshold=threshold,
            query_filter=search_filter,
        ).points
        
        logger.debug(f"Found {len(results)} results above threshold {threshold}")
        
        # Convert to SearchResult objects
        search_results = []
        for result in results:
            payload = result.payload
            
            # Reconstruct Message
            message = Message(
                source=payload["source"],
                session_id=payload["session_id"],
                message_id=payload["message_id"],
                timestamp=datetime.fromisoformat(payload["timestamp"]),
                role=payload["role"],
                text=payload["text"],
                project=payload.get("project"),
                model=payload.get("model"),
                file_path=payload.get("file_path"),
            )
            
            # Create Chunk
            chunk = Chunk(
                message=message,
                chunk_index=payload["chunk_index"],
                total_chunks=payload["total_chunks"],
                chunk_text=payload["text"],
            )
            
            search_results.append(SearchResult(
                score=result.score,
                chunk=chunk,
            ))
        
        return search_results

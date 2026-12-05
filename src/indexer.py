# ABOUTME: Indexer for unified AI memory - handles embedding and Qdrant upsert.
# ABOUTME: Chunks messages, generates embeddings, and stores in Qdrant.

import json
import logging
from pathlib import Path
from typing import Generator, List
from glob import glob

from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
from sentence_transformers import SentenceTransformer

from .config import Config
from .models import Message, Chunk
from .parsers import ALL_PARSERS


logger = logging.getLogger(__name__)


class Indexer:
    """Handles indexing of messages into Qdrant."""
    
    def __init__(self, config: Config):
        self.config = config
        self.client = QdrantClient(url=config.qdrant_url)
        self.model = SentenceTransformer(config.embedding_model)
        self.state_file = config.state_file
        self._indexed_files = self._load_state()
    
    def _load_state(self) -> dict[str, float]:
        """Load indexed files state."""
        if not self.state_file.exists():
            self.state_file.parent.mkdir(parents=True, exist_ok=True)
            return {}
        
        try:
            with open(self.state_file) as f:
                return json.load(f)
        except (json.JSONDecodeError, FileNotFoundError):
            return {}
    
    def _save_state(self):
        """Save indexed files state."""
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.state_file, "w") as f:
            json.dump(self._indexed_files, f, indent=2)
    
    def ensure_collection_exists(self):
        """Create Qdrant collection if it doesn't exist."""
        collections = [c.name for c in self.client.get_collections().collections]
        
        if self.config.qdrant_collection not in collections:
            logger.info(f"Creating collection: {self.config.qdrant_collection}")
            self.client.create_collection(
                collection_name=self.config.qdrant_collection,
                vectors_config=VectorParams(size=384, distance=Distance.COSINE),
            )
    
    def chunk_message(self, message: Message) -> Generator[Chunk, None, None]:
        """Chunk a message into smaller pieces."""
        text = message.text
        chunk_size = self.config.chunk_size
        overlap = self.config.chunk_overlap
        
        if len(text) <= chunk_size:
            yield Chunk(
                message=message,
                chunk_index=0,
                total_chunks=1,
                chunk_text=text,
            )
            return
        
        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk_text = text[start:end]
            chunks.append(chunk_text)
            start = end - overlap
        
        for idx, chunk_text in enumerate(chunks):
            yield Chunk(
                message=message,
                chunk_index=idx,
                total_chunks=len(chunks),
                chunk_text=chunk_text,
            )
    
    def index_file(self, file_path: Path, force: bool = False) -> int:
        """Index a single file, return number of chunks indexed."""
        # Check if already indexed
        file_key = str(file_path)
        file_mtime = file_path.stat().st_mtime
        
        if not force and file_key in self._indexed_files:
            if self._indexed_files[file_key] >= file_mtime:
                logger.debug(f"Skipping already indexed: {file_path}")
                return 0
        
        # Find appropriate parser
        parser = None
        for p in ALL_PARSERS:
            if p.can_parse(file_path):
                parser = p
                break
        
        if not parser:
            logger.warning(f"No parser found for: {file_path}")
            return 0
        
        logger.info(f"Indexing {file_path} with {parser.__class__.__name__}")
        
        # Parse messages and chunk
        all_chunks = []
        try:
            for message in parser.parse_file(file_path):
                for chunk in self.chunk_message(message):
                    all_chunks.append(chunk)
        except Exception as e:
            logger.error(f"Error parsing {file_path}: {e}")
            return 0
        
        if not all_chunks:
            logger.debug(f"No chunks extracted from {file_path}")
            self._indexed_files[file_key] = file_mtime
            self._save_state()
            return 0
        
        embedding_batch_size = self.config.embedding_batch_size
        qdrant_upsert_batch_size = 1000
        total_indexed = 0
        pending_points = []
        
        for i in range(0, len(all_chunks), embedding_batch_size):
            chunk_batch = all_chunks[i:i + embedding_batch_size]
            texts = [c.chunk_text for c in chunk_batch]
            
            embeddings = self.model.encode(texts, show_progress_bar=False)
            
            for chunk, embedding in zip(chunk_batch, embeddings):
                pending_points.append(PointStruct(
                    id=chunk.get_id(),
                    vector=embedding.tolist(),
                    payload=chunk.to_payload(),
                ))
            
            if len(pending_points) >= qdrant_upsert_batch_size or i + embedding_batch_size >= len(all_chunks):
                try:
                    self.client.upsert(
                        collection_name=self.config.qdrant_collection,
                        points=pending_points,
                    )
                    total_indexed += len(pending_points)
                    if len(all_chunks) > 100:
                        logger.debug(f"Upserted batch: {total_indexed}/{len(all_chunks)} chunks")
                    pending_points = []
                except Exception as e:
                    logger.error(f"Error upserting batch to Qdrant: {e}")
                    return total_indexed
        
        logger.info(f"Indexed {total_indexed} chunks from {file_path}")
        
        self._indexed_files[file_key] = file_mtime
        self._save_state()
        
        return total_indexed
    
    def index_all_sources(self, force: bool = False) -> dict[str, int]:
        """Index all enabled sources, return counts per source."""
        self.ensure_collection_exists()
        
        counts = {}
        
        for source_name, source_config in self.config.sources.items():
            if not source_config.get("enabled", False):
                continue
            
            logger.info(f"Indexing source: {source_name}")
            source_count = 0
            
            for path_pattern in source_config.get("paths", []):
                expanded = Path(path_pattern).expanduser()
                
                # Use glob to find matching files
                for file_path_str in glob(str(expanded), recursive=True):
                    file_path = Path(file_path_str)
                    
                    if not file_path.is_file():
                        continue
                    
                    try:
                        count = self.index_file(file_path, force=force)
                        source_count += count
                    except Exception as e:
                        logger.error(f"Error indexing {file_path}: {e}")
            
            counts[source_name] = source_count
            logger.info(f"  {source_name}: {source_count} chunks")
        
        return counts

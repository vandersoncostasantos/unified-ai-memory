# ABOUTME: Data models for unified AI memory system.
# ABOUTME: Defines Message, Chunk, and SearchResult classes.

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Message:
    """Represents a single message from any AI agent."""
    
    source: str  # "claude-code" | "opencode" | "cursor" | "cc-mirror" | "clawdbot" | "antigravity"
    session_id: str
    message_id: str
    timestamp: datetime
    role: str  # "user" | "assistant" | "system" | "task" | "walkthrough"
    text: str
    project: Optional[str] = None
    model: Optional[str] = None
    file_path: Optional[str] = None
    
    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "source": self.source,
            "session_id": self.session_id,
            "message_id": self.message_id,
            "timestamp": self.timestamp.isoformat(),
            "role": self.role,
            "text": self.text,
            "project": self.project,
            "model": self.model,
            "file_path": self.file_path,
        }


@dataclass
class Chunk:
    """Represents a chunk of a message for embedding."""
    
    message: Message
    chunk_index: int
    total_chunks: int
    chunk_text: str
    
    def get_id(self) -> str:
        """Generate deterministic ID for deduplication."""
        import hashlib
        unique_str = f"{self.message.source}:{self.message.file_path}:{self.message.message_id}:{self.chunk_index}"
        return hashlib.md5(unique_str.encode()).hexdigest()
    
    def to_payload(self) -> dict:
        """Convert to Qdrant payload format."""
        return {
            "source": self.message.source,
            "session_id": self.message.session_id,
            "message_id": self.message.message_id,
            "timestamp": self.message.timestamp.isoformat(),
            "role": self.message.role,
            "text": self.chunk_text,
            "project": self.message.project,
            "model": self.message.model,
            "file_path": self.message.file_path,
            "chunk_index": self.chunk_index,
            "total_chunks": self.total_chunks,
        }


@dataclass
class SearchResult:
    """Represents a search result from Qdrant."""
    
    score: float
    chunk: Chunk
    
    def format(self) -> str:
        """Format result for display."""
        timestamp = self.chunk.message.timestamp.strftime("%Y-%m-%d %H:%M:%S")
        source = self.chunk.message.source
        role = self.chunk.message.role
        session = self.chunk.message.session_id[:8]
        text = self.chunk.chunk_text
        
        # Truncate very long texts
        if len(text) > 500:
            text = text[:500] + "..."
        
        project_info = f" @ {self.chunk.message.project}" if self.chunk.message.project else ""
        
        return f"""[{timestamp}] {role} ({source}{project_info}, session: {session}, score: {self.score:.2f})
{text}
---"""

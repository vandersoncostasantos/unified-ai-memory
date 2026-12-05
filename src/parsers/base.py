# ABOUTME: Abstract base parser for all AI agent conversation sources.
# ABOUTME: Defines the interface that all parsers must implement.

from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Generator, Optional
from ..models import Message


class MessageParser(ABC):
    """Abstract base class for parsing messages from different AI agents."""
    
    def __init__(self, source_name: str):
        self.source_name = source_name
    
    @abstractmethod
    def can_parse(self, file_path: Path) -> bool:
        """Check if this parser can handle the given file."""
        pass
    
    @abstractmethod
    def parse_file(self, file_path: Path) -> Generator[Message, None, None]:
        """Parse a file and yield Message objects."""
        pass
    
    def extract_project(self, file_path: Path) -> Optional[str]:
        """Extract project name from file path (can be overridden)."""
        # Default implementation: try to find a meaningful parent directory
        parts = file_path.parts
        
        # Common patterns for project paths
        if "projects" in parts:
            idx = parts.index("projects")
            if idx + 1 < len(parts):
                return parts[idx + 1]
        
        if "repos" in parts:
            idx = parts.index("repos")
            # Usually: /home/user/repos/org/project
            if idx + 2 < len(parts):
                return f"{parts[idx + 1]}/{parts[idx + 2]}"
        
        return None
    
    def _parse_iso_timestamp(self, ts_str: str) -> Optional[datetime]:
        """Parse ISO 8601 timestamp string."""
        from datetime import datetime
        
        if not ts_str:
            return None
        
        try:
            # Handle 'Z' suffix
            if ts_str.endswith('Z'):
                ts_str = ts_str[:-1] + '+00:00'
            return datetime.fromisoformat(ts_str)
        except (ValueError, AttributeError):
            return None
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text content."""
        if not text:
            return ""
        
        # Remove excessive whitespace
        text = " ".join(text.split())
        
        # Remove null bytes
        text = text.replace("\x00", "")
        
        return text.strip()

# ABOUTME: Parser for Antigravity (Gemini) markdown files.
# ABOUTME: Parses task.md, walkthrough.md, and implementation_plan.md from brain directories.

import logging
from pathlib import Path
from typing import Generator
from datetime import datetime

from .base import MessageParser
from ..models import Message


logger = logging.getLogger(__name__)


class AntigravityParser(MessageParser):
    """Parser for Antigravity markdown files."""
    
    def __init__(self):
        super().__init__("antigravity")
    
    @classmethod
    def can_parse(cls, file_path: Path) -> bool:
        """Check if this is an Antigravity markdown file."""
        # Antigravity stores files in ~/.gemini/antigravity/brain/<session_id>/*.md
        return (
            file_path.suffix == ".md" and
            "antigravity/brain" in str(file_path) and
            file_path.name in ("task.md", "walkthrough.md", "implementation_plan.md", "test_report.md")
        )
    
    def parse_file(self, file_path: Path) -> Generator[Message, None, None]:
        """Parse Antigravity markdown file."""
        try:
            with open(file_path, encoding="utf-8") as f:
                content = f.read()
        except (OSError, UnicodeDecodeError) as e:
            logger.error(f"Failed to read {file_path}: {e}")
            return
        
        # Skip empty files
        if not content.strip():
            logger.debug(f"Skipping empty file: {file_path}")
            return
        
        # Extract session ID from path
        # Path structure: ~/.gemini/antigravity/brain/<session_id>/<filename>.md
        try:
            session_id = file_path.parent.name
        except:
            session_id = "unknown"
        
        # Use file modification time as timestamp
        timestamp = datetime.fromtimestamp(file_path.stat().st_mtime)
        
        # Determine role based on file type
        file_type = file_path.stem  # "task", "walkthrough", "implementation_plan", etc.
        role = "assistant"  # Antigravity generates these files
        
        # Message ID is session + filename
        message_id = f"{session_id}_{file_type}"
        
        # Try to extract project from parent directories
        project = None
        parts = file_path.parts
        if "repos" in parts:
            idx = parts.index("repos")
            if idx + 1 < len(parts):
                project = parts[idx + 1]
        
        # Create Message object
        yield Message(
            source="antigravity",
            session_id=session_id,
            message_id=message_id,
            timestamp=timestamp,
            role=role,
            text=content,
            project=project,
            model="gemini",  # Antigravity uses Gemini
            file_path=str(file_path),
        )

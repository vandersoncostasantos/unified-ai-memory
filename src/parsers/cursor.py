# ABOUTME: Parser for Cursor agent transcript JSON files.
# ABOUTME: Parses ~/.cursor/projects/*/agent-transcripts/*.json format.

import json
import logging
import re
from pathlib import Path
from typing import Generator
from datetime import datetime

from .base import MessageParser
from ..models import Message


logger = logging.getLogger(__name__)


class CursorAgentParser(MessageParser):
    """Parser for Cursor agent transcript JSON files."""
    
    def __init__(self):
        super().__init__("cursor")
    
    def can_parse(self, file_path: Path) -> bool:
        """Check if file is a Cursor agent transcript file."""
        return (
            "agent-transcripts" in str(file_path) and
            file_path.suffix == ".json"
        )
    
    def parse_file(self, file_path: Path) -> Generator[Message, None, None]:
        """Parse Cursor agent transcript JSON file and yield Message objects."""
        # Extract project name from path: home-user-repos-org-project -> org/project
        parts = file_path.parts
        project = self._extract_project_name(file_path)
        
        try:
            with open(file_path) as f:
                data = json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            logger.error(f"Failed to parse {file_path}: {e}")
            return
        
        if not isinstance(data, list):
            logger.debug(f"Skipping {file_path}: not a list")
            return
        
        session_id = file_path.stem
        
        for idx, item in enumerate(data):
            # Skip non-message entries
            if not isinstance(item, dict) or "role" not in item:
                continue
            
            role = item.get("role")
            
            # Only index user and assistant roles, skip tool messages
            if role not in ("user", "assistant"):
                continue
            
            text = item.get("text", "")
            
            # Skip empty or very short messages
            if not text or len(text.strip()) < 10:
                continue
            
            # Clean and normalize text
            text = self._clean_text(text)
            
            # Extract model if available in toolCalls
            model = None
            tool_calls = item.get("toolCalls", [])
            if tool_calls and isinstance(tool_calls, list) and len(tool_calls) > 0:
                # Try to infer model from first tool call
                first_tool = tool_calls[0] if isinstance(tool_calls[0], dict) else None
                if first_tool and "model" in first_tool:
                    model = first_tool.get("model")
            
            # Use file modification time as timestamp (no timestamps in JSON)
            try:
                timestamp = datetime.fromtimestamp(file_path.stat().st_mtime)
            except (OSError, ValueError):
                timestamp = datetime.now()
            
            # Generate message ID
            message_id = f"{session_id}_{idx}"
            
            yield Message(
                source=self.source_name,
                session_id=session_id,
                message_id=message_id,
                timestamp=timestamp,
                role=role,
                text=text,
                project=project,
                model=model,
                file_path=str(file_path),
            )
    
    def _extract_project_name(self, file_path: Path) -> str | None:
        """Extract clean project name from Cursor agent transcript path."""
        parts = file_path.parts
        for i, part in enumerate(parts):
            if re.match(r"^home-[^-]+-repos-", part):
                # Extract the project path after the prefix
                # Format: home-user-repos-org-project -> org/project
                project_parts = parts[i+1:]
                # Replace hyphens with slashes for readability
                project_path = "/".join(project_parts).replace("-", "/", 1)
                # Remove any leading/trailing hyphens
                return project_path.strip("-").strip("/")
        return None

# ABOUTME: Parser for OpenCode session files.
# ABOUTME: Parses message and part JSON files from OpenCode storage directory.

import json
import logging
from pathlib import Path
from typing import Generator
from datetime import datetime

from .base import MessageParser
from ..models import Message


logger = logging.getLogger(__name__)


class OpenCodeParser(MessageParser):
    """Parser for OpenCode message and part files."""
    
    def __init__(self):
        super().__init__("opencode")
    
    @classmethod
    def can_parse(cls, file_path: Path) -> bool:
        """Check if this is an OpenCode message file."""
        # OpenCode stores messages in message/<session_id>/msg_*.json
        return (
            file_path.suffix == ".json" and
            file_path.parent.parent.name == "message" and
            file_path.name.startswith("msg_")
        )
    
    def parse_file(self, file_path: Path) -> Generator[Message, None, None]:
        """Parse OpenCode message file and associated parts."""
        try:
            with open(file_path) as f:
                msg_data = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            logger.error(f"Failed to parse {file_path}: {e}")
            return
        
        # Skip error messages
        if "error" in msg_data:
            logger.debug(f"Skipping error message: {file_path}")
            return
        
        # Extract basic message info
        message_id = msg_data.get("id", "")
        session_id = msg_data.get("sessionID", "")
        role = msg_data.get("role", "assistant")
        
        # Get timestamp
        time_data = msg_data.get("time", {})
        created_ts = time_data.get("created", 0)
        if created_ts:
            timestamp = datetime.fromtimestamp(created_ts / 1000)  # OpenCode uses milliseconds
        else:
            timestamp = datetime.fromtimestamp(file_path.stat().st_mtime)
        
        # Get project path
        path_data = msg_data.get("path", {})
        project = path_data.get("root", "")
        
        # Get model
        model = msg_data.get("modelID")
        
        # Find associated part files
        parts_dir = file_path.parent.parent.parent / "part" / message_id
        text_parts = []
        
        if parts_dir.exists():
            for part_file in sorted(parts_dir.glob("prt_*.json")):
                try:
                    with open(part_file) as f:
                        part_data = json.load(f)
                    
                    part_type = part_data.get("type")
                    
                    # Collect text and reasoning parts
                    if part_type == "text" and "text" in part_data:
                        text_parts.append(part_data["text"])
                    elif part_type == "reasoning" and "text" in part_data:
                        text_parts.append(f"[Reasoning] {part_data['text']}")
                        
                except (json.JSONDecodeError, OSError) as e:
                    logger.debug(f"Failed to parse part {part_file}: {e}")
                    continue
        
        # If no text parts found, skip this message
        if not text_parts:
            logger.debug(f"No text content in message: {message_id}")
            return
        
        # Combine all text parts
        full_text = "\n\n".join(text_parts)
        
        # Create Message object
        yield Message(
            source="opencode",
            session_id=session_id,
            message_id=message_id,
            timestamp=timestamp,
            role=role,
            text=full_text,
            project=project if project else None,
            model=model,
            file_path=str(file_path),
        )

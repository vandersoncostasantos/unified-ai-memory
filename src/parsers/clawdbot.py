# ABOUTME: Parser for Clawdbot JSONL session files.
# ABOUTME: Parses ~/.clawdbot/agents/main/sessions/*.jsonl files.

import json
from pathlib import Path
from typing import Generator
from datetime import datetime

from .base import MessageParser
from ..models import Message


class ClawdbotParser(MessageParser):
    """Parser for Clawdbot session files."""
    
    def __init__(self):
        super().__init__("clawdbot")
    
    def can_parse(self, file_path: Path) -> bool:
        """Check if file is a Clawdbot session file."""
        return (
            ".clawdbot" in str(file_path) and
            file_path.suffix == ".jsonl" and
            file_path.parent.name == "sessions"
        )
    
    def parse_file(self, file_path: Path) -> Generator[Message, None, None]:
        """Parse Clawdbot JSONL session file."""
        session_id = file_path.stem
        
        with open(file_path) as f:
            for line_num, line in enumerate(f):
                line = line.strip()
                if not line:
                    continue
                
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue
                
                # Skip non-message entries
                if entry.get("type") != "message":
                    continue
                
                message = entry.get("message", {})
                role = message.get("role")
                
                # Only index user and assistant messages
                if role not in ("user", "assistant"):
                    continue
                
                # Extract content
                content = message.get("content", "")
                text = self._extract_text_content(content)
                
                if not text or len(text) < 10:
                    continue
                
                # Parse timestamp
                timestamp = entry.get("timestamp") or message.get("timestamp")
                dt = self._parse_iso_timestamp(timestamp) or datetime.now()
                
                # Extract model info
                model = message.get("model")
                
                # Get project from cwd if available
                project = entry.get("cwd")
                
                message_id = entry.get("id", f"{session_id}_{line_num}")
                
                yield Message(
                    source=self.source_name,
                    session_id=session_id,
                    message_id=message_id,
                    timestamp=dt,
                    role=role,
                    text=self._clean_text(text),
                    project=project,
                    model=model,
                    file_path=str(file_path),
                )
    
    def _extract_text_content(self, content) -> str:
        """Extract text from message content."""
        if isinstance(content, str):
            return content
        
        if isinstance(content, list):
            texts = []
            for item in content:
                if isinstance(item, dict):
                    if item.get("type") == "text":
                        texts.append(item.get("text", ""))
                elif isinstance(item, str):
                    texts.append(item)
            return " ".join(texts)
        
        return str(content) if content else ""

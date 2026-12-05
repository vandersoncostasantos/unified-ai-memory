# ABOUTME: Parser for cc-mirror JSONL session files.
# ABOUTME: Parses ~/.cc-mirror/*/config/projects/*/*.jsonl files.

import json
from pathlib import Path
from typing import Generator
from datetime import datetime

from .base import MessageParser
from ..models import Message


class CCMirrorParser(MessageParser):
    """Parser for cc-mirror (zai) session files."""
    
    def __init__(self):
        super().__init__("cc-mirror")
    
    def can_parse(self, file_path: Path) -> bool:
        """Check if file is a cc-mirror session file."""
        return (
            ".cc-mirror" in str(file_path) and
            file_path.suffix == ".jsonl" and
            "config/projects" in str(file_path)
        )
    
    def parse_file(self, file_path: Path) -> Generator[Message, None, None]:
        """Parse cc-mirror JSONL session file."""
        session_id = file_path.stem
        project = self.extract_project(file_path)
        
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
                entry_type = entry.get("type")
                if entry_type not in ("user", "assistant") and not entry.get("message"):
                    continue
                
                # Extract message
                if "message" in entry:
                    message = entry["message"]
                    role = message.get("role")
                    content = message.get("content", "")
                else:
                    role = entry_type
                    content = entry.get("content", "")
                
                if role not in ("user", "assistant"):
                    continue
                
                text = self._extract_text_content(content)
                
                if not text or len(text) < 10:
                    continue
                
                # Parse timestamp
                timestamp = entry.get("timestamp")
                dt = self._parse_iso_timestamp(timestamp) or datetime.now()
                
                # Extract cwd and version
                cwd = entry.get("cwd")
                version = entry.get("version")
                
                message_id = entry.get("uuid") or entry.get("id") or f"{session_id}_{line_num}"
                
                yield Message(
                    source=self.source_name,
                    session_id=session_id,
                    message_id=message_id,
                    timestamp=dt,
                    role=role,
                    text=self._clean_text(text),
                    project=cwd or project,
                    model=f"zai (v{version})" if version else "zai",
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
    
    def extract_project(self, file_path: Path) -> str | None:
        """Extract project name from cc-mirror file path."""
        # Path format: ~/.cc-mirror/zai/config/projects/<project-name>/<session-id>.jsonl
        parts = file_path.parts
        if "projects" in parts:
            idx = parts.index("projects")
            if idx + 1 < len(parts):
                project_name = parts[idx + 1]
                # Clean up encoded path
                project_name = project_name.lstrip("-").replace("-", "/", 3)
                return project_name
        return None

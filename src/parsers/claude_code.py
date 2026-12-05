# ABOUTME: Parser for Claude Code JSONL session files.
# ABOUTME: Parses ~/.claude/projects/*/*.jsonl files.

import json
from pathlib import Path
from typing import Generator
from datetime import datetime

from .base import MessageParser
from ..models import Message


class ClaudeCodeParser(MessageParser):
    """Parser for Claude Code session files."""
    
    def __init__(self):
        super().__init__("claude-code")
    
    def can_parse(self, file_path: Path) -> bool:
        """Check if file is a Claude Code session file."""
        return (
            ".claude/projects" in str(file_path) and
            file_path.suffix == ".jsonl"
        )
    
    def parse_file(self, file_path: Path) -> Generator[Message, None, None]:
        """Parse Claude Code JSONL session file."""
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
                
                # Skip non-user entries and metadata
                entry_type = entry.get("type")
                if entry_type not in ("user", "assistant") and not entry.get("message"):
                    continue
                
                # Extract message
                if "message" in entry:
                    message = entry["message"]
                    role = message.get("role")
                    content = message.get("content", "")
                else:
                    role = entry.get("type")
                    content = entry.get("message", {}).get("content", "")
                
                if role not in ("user", "assistant"):
                    continue
                
                text = self._extract_text_content(content)
                
                if not text or len(text) < 10:
                    continue
                
                # Parse timestamp
                timestamp = entry.get("timestamp")
                dt = self._parse_iso_timestamp(timestamp) or datetime.now()
                
                # Extract model and version
                model = None
                if "message" in entry:
                    model = entry["message"].get("model")
                version = entry.get("version")
                
                message_id = entry.get("uuid") or entry.get("id") or f"{session_id}_{line_num}"
                
                yield Message(
                    source=self.source_name,
                    session_id=session_id,
                    message_id=message_id,
                    timestamp=dt,
                    role=role,
                    text=self._clean_text(text),
                    project=project,
                    model=f"{model} (v{version})" if model and version else model,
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
        
        if isinstance(content, dict):
            # Sometimes content is a dict with nested structure
            if "content" in content:
                return self._extract_text_content(content["content"])
            if "text" in content:
                return content["text"]
        
        return str(content) if content else ""
    
    def extract_project(self, file_path: Path) -> str | None:
        """Extract project name from Claude Code file path."""
        # Path format: ~/.claude/projects/<project-name>/<session-id>.jsonl
        parts = file_path.parts
        if "projects" in parts:
            idx = parts.index("projects")
            if idx + 1 < len(parts):
                # Clean up the encoded project name
                project_name = parts[idx + 1]
                # Remove leading dashes and decode path-like names
                project_name = project_name.lstrip("-").replace("-", "/", 3)
                return project_name
        return None

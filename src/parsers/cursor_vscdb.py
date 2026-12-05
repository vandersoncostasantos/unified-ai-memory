# ABOUTME: Parser for Cursor vscdb SQLite format.
# ABOUTME: Parses state.vscdb files for both composer and chat data.

import json
import logging
import sqlite3
from pathlib import Path
from typing import Generator
from datetime import datetime

from .base import MessageParser
from ..models import Message


logger = logging.getLogger(__name__)


class CursorVSCDBParser(MessageParser):
    """Parser for Cursor vscdb SQLite files (state.vscdb)."""
    
    def __init__(self):
        super().__init__("cursor-vscdb")
    
    def can_parse(self, file_path: Path) -> bool:
        """Check if file is a Cursor vscdb state file."""
        return file_path.name == "state.vscdb" and (
            "workspaceStorage" in str(file_path) or 
            "globalStorage" in str(file_path)
        )
    
    def parse_file(self, file_path: Path) -> Generator[Message, None, None]:
        """Parse Cursor vscdb file and yield Message objects."""
        # Extract project name from path
        project = self._extract_project_name(file_path)
        
        try:
            conn = sqlite3.connect(file_path)
            conn.row_factory = sqlite3.Row
        except sqlite3.Error as e:
            logger.error(f"Failed to connect to {file_path}: {e}")
            return
        
        try:
            # Parse from cursorDiskKV table (bubbles)
            yield from self._parse_bubbles(conn, file_path, project)
            
            # Parse composer conversations from ItemTable
            yield from self._parse_composer_data(conn, file_path, project)
            
        except Exception as e:
            logger.error(f"Error parsing {file_path}: {e}")
        finally:
            conn.close()
    
    def _parse_bubbles(self, conn: sqlite3.Connection, file_path: Path, project: str | None) -> Generator[Message, None, None]:
        """Parse bubble data from cursorDiskKV table with row streaming for large datasets."""
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT key, value FROM cursorDiskKV WHERE key LIKE 'bubbleId:%'")
            
            for key, value_blob in cursor:
                if value_blob is None:
                    continue
                
                if not isinstance(value_blob, str):
                    continue
                
                try:
                    data = json.loads(value_blob)
                except json.JSONDecodeError:
                    continue
                
                if not isinstance(data, dict):
                    continue
                
                bubble_type = data.get("type")
                bubble_text = data.get("text", "")
                created_at = data.get("createdAt", 0)
                bubble_id = data.get("bubbleId", "")
                
                if bubble_type not in (1, 2):
                    continue
                if not bubble_text or len(bubble_text.strip()) < 10:
                    continue
                
                try:
                    parts = key.split(":")
                    if len(parts) >= 3:
                        chat_id = parts[1]
                    else:
                        chat_id = bubble_id[:8] if bubble_id else "unknown"
                except Exception:
                    chat_id = "unknown"
                
                # Map type to role
                role = "user" if bubble_type == 1 else "assistant"
                
                # Parse timestamp
                try:
                    if created_at:
                        timestamp = datetime.fromtimestamp(created_at / 1000)
                    else:
                        timestamp = datetime.fromtimestamp(file_path.stat().st_mtime)
                except (ValueError, TypeError):
                    timestamp = datetime.fromtimestamp(file_path.stat().st_mtime)
                
                message_id = f"{chat_id}_{bubble_id}" if (bubble_id and chat_id) else f"{(chat_id or 'unknown')}_{(bubble_id or str(len(bubble_text)))}"
                
                yield Message(
                    source=self.source_name,
                    session_id=chat_id,
                    message_id=message_id,
                    timestamp=timestamp,
                    role=role,
                    text=bubble_text,
                    project=project,
                    model=data.get("modelInfo", {}).get("model") if isinstance(data.get("modelInfo"), dict) else None,
                    file_path=str(file_path),
                )
                
        except sqlite3.Error as e:
            logger.error(f"Error querying cursorDiskKV: {e}")
    
    def _parse_composer_data(self, conn: sqlite3.Connection, file_path: Path, project: str | None) -> Generator[Message, None, None]:
        """Parse composer.composerData from ItemTable."""
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT value FROM ItemTable WHERE key = 'composer.composerData'")
            result = cursor.fetchone()
            
            if not result or not result[0]:
                return
            
            try:
                data = json.loads(result[0])
            except (json.JSONDecodeError, TypeError) as e:
                logger.debug(f"Failed to parse composer data: {e}")
                return
            
            if not isinstance(data, dict):
                return
            
            all_composers = data.get("allComposers", [])
            if not isinstance(all_composers, list):
                return
            
            for composer in all_composers:
                if not isinstance(composer, dict):
                    continue
                    
                composer_id = composer.get("composerId") or "unknown"
                name = composer.get("name", "")
                text = composer.get("text", "")
                created_at = composer.get("createdAt", 0)
                last_updated_at = composer.get("lastUpdatedAt", 0)
                
                if not text or len(text.strip()) < 10:
                    continue
                
                try:
                    timestamp = datetime.fromtimestamp(created_at / 1000)
                except (ValueError, TypeError):
                    timestamp = datetime.fromtimestamp(file_path.stat().st_mtime)
                
                conversation = composer.get("conversation")
                if not isinstance(conversation, list) or len(conversation) < 2:
                    continue
                
                for msg in conversation:
                    if not isinstance(msg, dict):
                        continue
                        
                    msg_type = msg.get("type")
                    msg_id = f"{composer_id}_{msg.get('bubbleId', 'unknown')}"
                    msg_text = msg.get("text", "")
                    timestamp_ms = msg.get("timestamp", last_updated_at)
                    
                    if timestamp_ms:
                        try:
                            msg_timestamp = datetime.fromtimestamp(timestamp_ms / 1000)
                        except (ValueError, TypeError):
                            msg_timestamp = timestamp
                    else:
                        msg_timestamp = timestamp
                    
                    if msg_type == 1:
                        role = "user"
                    elif msg_type == 2:
                        role = "assistant"
                    else:
                        continue
                    
                    if msg_text and len(msg_text.strip()) >= 10:
                        yield Message(
                            source=self.source_name,
                            session_id=composer_id or "unknown",
                            message_id=msg_id,
                            timestamp=msg_timestamp,
                            role=role,
                            text=msg_text,
                            project=project,
                            model=None,
                            file_path=str(file_path),
                        )
                
        except sqlite3.Error as e:
            logger.error(f"Error querying composer data: {e}")
    
    def _extract_project_name(self, file_path: Path) -> str | None:
        """Extract project name from Cursor vscdb file path."""
        parts = file_path.parts
        
        if "workspaceStorage" in parts:
            idx = parts.index("workspaceStorage")
            if idx + 1 < len(parts):
                workspace_hash = parts[idx + 1]
                workspace_dir = file_path.parent
                workspace_json = workspace_dir / "workspace.json"
                if workspace_json.exists():
                    try:
                        with open(workspace_json) as f:
                            ws_data = json.load(f)
                            project_path = ws_data.get("folderPath", "")
                            if project_path:
                                path_parts = project_path.split("/")
                                if len(path_parts) >= 3:
                                    return "/".join(path_parts[-2:])
                    except (json.JSONDecodeError, IOError):
                        pass
        
        if "globalStorage" in parts:
            return "global"
        
        return None

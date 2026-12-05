# PARSERS

Parser plugins for extracting messages from AI agent conversation files.

## ADDING A NEW PARSER

1. Create `new_agent.py` inheriting `MessageParser` from `base.py`
2. Implement `can_parse(file_path)` — return True for files this parser handles
3. Implement `parse_file(file_path)` — yield `Message` objects
4. Register in `__init__.py`: import class, add to `ALL_PARSERS` list
5. Add source config in root `config.yaml`

## EXISTING PARSERS

| Parser | Source | File Format | Path Pattern |
|--------|--------|-------------|--------------|
| `ClaudeCodeParser` | Claude Code | JSONL | `~/.claude/projects/*/*.jsonl` |
| `OpenCodeParser` | OpenCode | JSON | `~/.local/share/opencode/storage/*/*.json` |
| `CCMirrorParser` | cc-mirror (zai) | JSONL | `~/.cc-mirror/*/config/projects/*/*.jsonl` |
| `ClawdbotParser` | Clawdbot | JSONL | `~/.clawdbot/agents/main/sessions/*.jsonl` |
| `AntigravityParser` | Antigravity | Markdown | `~/.gemini/antigravity/brain/*/*.md` |

## PARSER CONTRACT

```python
class MyParser(MessageParser):
    def __init__(self):
        super().__init__(source_name="my-agent")  # Used in search results
    
    def can_parse(self, file_path: Path) -> bool:
        # Return True if this parser handles this file
        
    def parse_file(self, file_path: Path) -> Generator[Message, None, None]:
        # Yield Message objects with: source, session_id, message_id,
        # timestamp, role, text, project (optional), model (optional)
```

## HELPERS (from base.py)

- `_parse_iso_timestamp(ts_str)` — handles Z suffix and ISO 8601
- `_clean_text(text)` — normalizes whitespace, removes null bytes
- `extract_project(file_path)` — extracts project from path (override if needed)

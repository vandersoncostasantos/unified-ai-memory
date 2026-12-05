# PROJECT KNOWLEDGE BASE

## OVERVIEW

Unified AI memory system that indexes conversations from multiple AI coding agents (Claude Code, OpenCode, Cursor, Clawdbot, etc.) into Qdrant vector database for semantic search.

## STRUCTURE

```
unified-ai-memory/
├── src/               # Core Python package
│   ├── parsers/       # Plugin parsers for each AI agent format
│   ├── indexer.py     # Embedding + Qdrant upsert
│   ├── searcher.py    # Semantic search
│   ├── watcher.py     # File system watcher for daemon
│   └── models.py      # Message, Chunk, SearchResult dataclasses
├── scripts/           # Shell wrappers (index-all.sh, search.sh)
├── systemd/           # User service for background daemon
└── config.yaml        # Sources, Qdrant URL, embedding settings
```

## WHERE TO LOOK

| Task | Location | Notes |
|------|----------|-------|
| Add new AI agent source | `src/parsers/` | Extend `MessageParser`, add to `ALL_PARSERS` |
| Modify chunking strategy | `src/indexer.py` | `chunk_message()` method |
| Change embedding model | `config.yaml` | `embedding.model` key |
| Add search filters | `src/searcher.py` | Qdrant filter in `search()` |
| Configure sources | `config.yaml` | Enable/disable, set glob paths |
| Run as daemon | `systemd/` | See `INSTALL.md` for setup |

## CONVENTIONS

- **ABOUTME comments**: Every `.py` file starts with 2-line ABOUTME comment
- **Parser pattern**: Each parser inherits `MessageParser`, implements `can_parse()` and `parse_file()`
- **Config loading**: All paths support `~` expansion via `pathlib.Path.expanduser()`
- **State tracking**: `~/.local/state/unified-ai-memory/indexed.json` tracks processed files

## ANTI-PATTERNS (THIS PROJECT)

- Do NOT hardcode file paths — use `config.yaml` or `~` expansion
- Do NOT skip the parser registry — all parsers must be in `ALL_PARSERS` list
- Do NOT embed models other than 384-dim without updating Qdrant collection config

## UNIQUE STYLES

- Shell scripts activate venv and call Python modules directly (no console_scripts entry points)

## COMMANDS

```bash
# Development setup
uv venv && source .venv/bin/activate
uv pip install -e .

# Index all sources
./scripts/index-all.sh

# Search memories
./scripts/search.sh "kubernetes deployment issue"
./scripts/search.sh "query" --source claude-code --limit 10

# Syntax verification
python3 -m py_compile src/*.py src/parsers/*.py
bash -n scripts/*.sh

# Start daemon (requires Qdrant running)
python -m src.main
```

## NOTES

- **Qdrant required**: Must run on `localhost:6333` (`127.0.0.1` loopback recommended)
- **Incremental**: Subsequent runs only process new/modified files
- **Search threshold**: Default 0.3 — lower for more results, higher for precision

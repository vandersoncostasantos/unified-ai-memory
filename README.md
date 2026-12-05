# 🧠 Unified AI Memory

Unified semantic memory system that indexes conversations from **all AI coding agents** on your machine into a Qdrant vector database.

## Features

- **Multi-Agent Support**: Indexes Claude Code, OpenCode, Cursor, cc-mirror (zai), Clawdbot, and Antigravity
- **Semantic Search**: Find relevant conversations using natural language queries
- **Source Attribution**: Know which agent/tool each memory came from
- **Incremental Indexing**: Only indexes new or modified files
- **Automated Updates**: Hourly cron job keeps index fresh

## Quick Start

### 1. Install Dependencies

```bash
git clone https://github.com/vandersoncostasantos/unified-ai-memory.git
cd unified-ai-memory
uv venv
source .venv/bin/activate
uv pip install -e .
```

### 2. Start and Verify Qdrant (Loopback Only)

```bash
docker run -d --name qdrant -p 127.0.0.1:6333:6333 qdrant/qdrant
curl http://127.0.0.1:6333/collections
```

### 3. Index All Conversations

```bash
./scripts/index-all.sh
```

The first full run downloads the embedding model and indexes existing transcripts on disk (subsequent runs are incremental).

### 4. Search Your Memories

```bash
./scripts/search.sh "kubernetes deployment issue"
./scripts/search.sh "auth middleware refactor" --limit 10
./scripts/search.sh "redis migration" --source claude-code --source opencode
```

## Configuration

Edit `config.yaml` to:
- Enable/disable sources
- Change embedding model
- Adjust chunk size and overlap
- Configure Qdrant connection

## Supported Sources

| Source | Location | Format | Status |
|--------|----------|--------|--------|
| Claude Code | `~/.claude/projects/*/*.jsonl` | JSONL | ✅ Implemented |
| OpenCode | `~/.local/share/opencode/storage/` | JSON | ✅ Implemented |
| Cursor (Agent) | `~/.cursor/projects/*/agent-transcripts/*.json` | JSON | ✅ Implemented |
| Cursor (CMD+K) | `~/.config/Cursor/User/globalStorage/state.vscdb` | SQLite | ✅ Implemented |
| cc-mirror | `~/.cc-mirror/*/config/projects/` | JSONL | ✅ Implemented |
| Clawdbot | `~/.clawdbot/agents/main/sessions/` | JSONL | ✅ Implemented |
| Antigravity | `~/.gemini/antigravity/brain/` | Markdown | ✅ Implemented |

## Architecture

```
Sources → Parsers → Chunking → Embeddings → Qdrant
                                    ↓
                            Semantic Search ← Query
```

- **Embedding Model**: all-MiniLM-L6-v2 (384 dimensions)
- **Chunking**: 500 chars with 50 char overlap
- **Vector DB**: Qdrant (collection: unified-memory)

## Verification

```bash
# Bytecode check
python3 -m py_compile src/*.py src/parsers/*.py

# Shell syntax check
bash -n scripts/*.sh
```

## Security & Privacy

Because AI coding-agent transcripts frequently include proprietary source code, internal hostnames, or accidentally pasted tokens:

- **Bind Qdrant to loopback only (`127.0.0.1:6333`)**, never `0.0.0.0`, when running without Qdrant API authentication.
- Keep `indexed.json` and `qdrant_storage/` local and excluded from backups/sync if they should not leave your workstation.

## Agent Skill Integration (Optional)

Any skill-capable coding agent can invoke `./scripts/search.sh` as a local semantic memory tool once Qdrant is running on `127.0.0.1:6333` and the index is populated. For example, create a skill wrapper symlinking `scripts/search` to `./scripts/search.sh`.

### Example Queries

```
"What have we discussed about kubernetes deployments?"
"Find conversations about redis migration"
"Recall solutions for authentication bugs"
"Search memory for docker compose configurations"
```

## Troubleshooting

**No results found**: Try lowering threshold with `--threshold 0.2`

**Qdrant offline**: Check Docker with `docker ps | grep qdrant`

**Import errors**: Ensure venv is activated and dependencies installed

## License

MIT

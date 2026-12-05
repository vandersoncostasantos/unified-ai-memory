#!/usr/bin/env bash
# ABOUTME: Cron-friendly indexing script that runs incrementally.
# ABOUTME: Logs output and only indexes new/modified files.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
LOG_DIR="$HOME/.local/state/unified-ai-memory"
LOG_FILE="$LOG_DIR/cron-index.log"

mkdir -p "$LOG_DIR"

# Log rotation: Keep only last 10MB of logs
if [ -f "$LOG_FILE" ] && [ $(stat -f%z "$LOG_FILE" 2>/dev/null || stat -c%s "$LOG_FILE") -gt 10485760 ]; then
    tail -c 5242880 "$LOG_FILE" > "$LOG_FILE.tmp"
    mv "$LOG_FILE.tmp" "$LOG_FILE"
fi

{
    echo "=== Unified AI Memory - Cron Index ==="
    echo "Started: $(date '+%Y-%m-%d %H:%M:%S')"
    echo ""
    
    if [ -d "$PROJECT_ROOT/.venv" ]; then
        source "$PROJECT_ROOT/.venv/bin/activate"
    fi
    
    PROJECT_ROOT="$PROJECT_ROOT" python3 -c "
import os
import sys
sys.path.insert(0, os.environ['PROJECT_ROOT'])

from src.config import Config
from src.indexer import Indexer
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

config = Config()
indexer = Indexer(config)

counts = indexer.index_all_sources(force=False)

print()
print('Summary:')
total = 0
for source, count in counts.items():
    if count > 0:
        print(f'  {source}: {count} new chunks')
        total += count

if total == 0:
    print('  No new files to index')
else:
    print(f'  Total: {total} chunks indexed')
"
    
    echo ""
    echo "Completed: $(date '+%Y-%m-%d %H:%M:%S')"
    echo ""
    
} >> "$LOG_FILE" 2>&1

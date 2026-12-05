#!/usr/bin/env bash
# ABOUTME: Force reindex all sources from scratch.
# ABOUTME: Usage: index-all.sh [--force]

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Activate virtual environment if it exists
if [ -d "$PROJECT_ROOT/.venv" ]; then
    source "$PROJECT_ROOT/.venv/bin/activate"
fi

FORCE=""
if [ "${1:-}" = "--force" ]; then
    FORCE="--force"
fi

# Run Python indexer
PROJECT_ROOT="$PROJECT_ROOT" FORCE="$FORCE" python3 -c "
import os
import sys
sys.path.insert(0, os.environ['PROJECT_ROOT'])

from src.config import Config
from src.indexer import Indexer
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

force = os.environ.get('FORCE') == '--force'

config = Config()
indexer = Indexer(config)

print('🧠 Starting unified AI memory indexing...')
print()

counts = indexer.index_all_sources(force=force)

print()
print('✅ Indexing complete!')
print()
print('Summary:')
for source, count in counts.items():
    print(f'  {source}: {count} chunks')
print()
print(f'Total: {sum(counts.values())} chunks indexed')
"

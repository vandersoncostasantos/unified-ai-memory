#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Activate venv if present
if [ -d "$PROJECT_ROOT/.venv" ]; then
    # shellcheck disable=SC1091
    source "$PROJECT_ROOT/.venv/bin/activate"
fi

# Run search with all arguments passed through
PROJECT_ROOT="$PROJECT_ROOT" exec python3 -c "
import os
import sys
sys.path.insert(0, os.environ['PROJECT_ROOT'])

from src.config import Config
from src.searcher import Searcher
import argparse

parser = argparse.ArgumentParser(description='Search unified AI memory')
parser.add_argument('query', type=str, help='Search query')
parser.add_argument('--limit', type=int, default=5, help='Number of results')
parser.add_argument('--threshold', type=float, default=0.3, help='Minimum similarity score')
parser.add_argument('--source', type=str, action='append', help='Filter by source (can be repeated)')
parser.add_argument('--json', action='store_true', help='Output as JSON')

args = parser.parse_args()

config = Config()
searcher = Searcher(config)

results = searcher.search(
    query=args.query,
    limit=args.limit,
    threshold=args.threshold,
    source_filter=args.source,
)

if args.json:
    import json
    output = [
        {
            'score': r.score,
            'source': r.chunk.message.source,
            'timestamp': r.chunk.message.timestamp.isoformat(),
            'role': r.chunk.message.role,
            'text': r.chunk.chunk_text,
            'project': r.chunk.message.project,
            'session_id': r.chunk.message.session_id,
        }
        for r in results
    ]
    print(json.dumps(output, indent=2, ensure_ascii=False))
else:
    if not results:
        print(f'No memories found matching: {args.query}')
    else:
        print(f'Found {len(results)} relevant memories for: {args.query}\\n')
        for result in results:
            print(result.format())
" "$@"

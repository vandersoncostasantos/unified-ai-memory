# ABOUTME: File watcher for unified AI memory - monitors source directories for changes.
# ABOUTME: Uses watchdog to detect file modifications and triggers reindexing.

import logging
import time
from pathlib import Path
from typing import Set
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler, FileModifiedEvent, FileCreatedEvent

from .config import Config
from .indexer import Indexer


logger = logging.getLogger(__name__)


class MemoryFileHandler(FileSystemEventHandler):
    """Handler for file system events."""
    
    def __init__(self, indexer: Indexer, debounce_seconds: int = 5):
        super().__init__()
        self.indexer = indexer
        self.debounce_seconds = debounce_seconds
        self.pending_files: Set[Path] = set()
        self.last_process_time = 0
    
    def on_modified(self, event: FileModifiedEvent):
        """Handle file modification events."""
        if event.is_directory:
            return
        
        file_path = Path(event.src_path)
        
        # Check if any parser can handle this file
        from .parsers import ALL_PARSERS
        can_parse = any(p.can_parse(file_path) for p in ALL_PARSERS)
        
        if can_parse:
            logger.debug(f"File modified: {file_path}")
            self.pending_files.add(file_path)
            self._process_pending()
    
    def on_created(self, event: FileCreatedEvent):
        """Handle file creation events."""
        if event.is_directory:
            return
        
        file_path = Path(event.src_path)
        
        # Check if any parser can handle this file
        from .parsers import ALL_PARSERS
        can_parse = any(p.can_parse(file_path) for p in ALL_PARSERS)
        
        if can_parse:
            logger.debug(f"File created: {file_path}")
            self.pending_files.add(file_path)
            self._process_pending()
    
    def _process_pending(self):
        """Process pending files after debounce period."""
        current_time = time.time()
        
        # Only process if enough time has passed since last process
        if current_time - self.last_process_time < self.debounce_seconds:
            return
        
        if not self.pending_files:
            return
        
        self.last_process_time = current_time
        files_to_process = list(self.pending_files)
        self.pending_files.clear()
        
        logger.info(f"Processing {len(files_to_process)} modified files")
        
        for file_path in files_to_process:
            try:
                count = self.indexer.index_file(file_path, force=True)
                if count > 0:
                    logger.info(f"Reindexed {file_path}: {count} chunks")
            except Exception as e:
                logger.error(f"Error reindexing {file_path}: {e}")


class FileWatcher:
    """Watches source directories for file changes and triggers reindexing."""
    
    def __init__(self, config: Config):
        self.config = config
        self.indexer = Indexer(config)
        self.observer = Observer()
        self.handler = MemoryFileHandler(self.indexer)
    
    def start(self):
        """Start watching configured source directories."""
        logger.info("Starting file watcher...")
        
        # Collect all directories to watch
        watch_dirs: Set[Path] = set()
        
        for source_name, source_config in self.config.sources.items():
            if not source_config.get("enabled", False):
                continue
            
            for path_pattern in source_config.get("paths", []):
                path = Path(path_pattern).expanduser()
                
                # Get parent directories to watch
                # For patterns like ~/.claude/projects/*/*.jsonl
                # we want to watch ~/.claude/projects/
                if "*" in str(path):
                    # Find the first parent without wildcard
                    parts = path.parts
                    for i, part in enumerate(parts):
                        if "*" in part:
                            parent = Path(*parts[:i])
                            watch_dirs.add(parent)
                            break
                else:
                    # Watch the parent directory of the file
                    if path.is_file():
                        watch_dirs.add(path.parent)
                    elif path.is_dir():
                        watch_dirs.add(path)
        
        # Start observers for each directory
        for watch_dir in watch_dirs:
            if not watch_dir.exists():
                logger.warning(f"Watch directory does not exist: {watch_dir}")
                continue
            
            logger.info(f"Watching directory: {watch_dir}")
            self.observer.schedule(self.handler, str(watch_dir), recursive=True)
        
        self.observer.start()
        logger.info("File watcher started")
    
    def stop(self):
        """Stop watching."""
        logger.info("Stopping file watcher...")
        self.observer.stop()
        self.observer.join()
        logger.info("File watcher stopped")
    
    def run(self):
        """Run the watcher until interrupted."""
        self.start()
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.stop()

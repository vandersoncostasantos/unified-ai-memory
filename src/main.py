# ABOUTME: Main daemon entry point for unified AI memory.
# ABOUTME: Runs file watcher and handles graceful shutdown.

import logging
import signal
import sys
from pathlib import Path

from .config import Config
from .watcher import FileWatcher


def setup_logging(config: Config):
    """Setup logging configuration."""
    log_file = config.log_file
    log_file.parent.mkdir(parents=True, exist_ok=True)
    
    logging.basicConfig(
        level=getattr(logging, config.log_level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(sys.stdout),
        ]
    )


def main():
    """Main daemon entry point."""
    config = Config()
    setup_logging(config)
    
    logger = logging.getLogger(__name__)
    logger.info("Starting unified-ai-memory daemon...")
    
    watcher = FileWatcher(config)
    
    # Setup signal handlers for graceful shutdown
    def signal_handler(signum, frame):
        logger.info(f"Received signal {signum}, shutting down...")
        watcher.stop()
        sys.exit(0)
    
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)
    
    try:
        watcher.run()
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()

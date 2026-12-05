# ABOUTME: Configuration loader for unified AI memory system.
# ABOUTME: Loads and validates config.yaml with path expansion.

import os
import yaml
from pathlib import Path
from typing import Any, Dict


class Config:
    """Configuration manager for unified-ai-memory."""
    
    def __init__(self, config_path: str | None = None):
        if config_path is None:
            self.config_path = Path(__file__).parent.parent / "config.yaml"
        else:
            self.config_path = Path(config_path)
        self._config = self._load()
    
    def _load(self) -> Dict[str, Any]:
        """Load and parse YAML config."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")
        
        with open(self.config_path) as f:
            config = yaml.safe_load(f)
        
        return config
    
    def _expand_path(self, path: str) -> Path:
        """Expand ~ and environment variables in path."""
        return Path(os.path.expanduser(os.path.expandvars(path)))
    
    @property
    def qdrant_url(self) -> str:
        return self._config["qdrant"]["url"]
    
    @property
    def qdrant_collection(self) -> str:
        return self._config["qdrant"]["collection"]
    
    @property
    def embedding_model(self) -> str:
        return self._config["embedding"]["model"]
    
    @property
    def embedding_batch_size(self) -> int:
        return self._config["embedding"]["batch_size"]
    
    @property
    def chunk_size(self) -> int:
        return self._config["embedding"]["chunk_size"]
    
    @property
    def chunk_overlap(self) -> int:
        return self._config["embedding"]["chunk_overlap"]
    
    @property
    def sources(self) -> Dict[str, Any]:
        return self._config["sources"]
    
    @property
    def search_default_limit(self) -> int:
        return self._config["search"]["default_limit"]
    
    @property
    def search_default_threshold(self) -> float:
        return self._config["search"]["default_threshold"]
    
    @property
    def state_file(self) -> Path:
        return self._expand_path(self._config["state"]["file"])
    
    @property
    def log_level(self) -> str:
        return self._config.get("logging", {}).get("level", "INFO")
    
    @property
    def log_file(self) -> Path:
        return self._expand_path(self._config.get("logging", {}).get("file", "~/.local/state/unified-ai-memory/indexer.log"))
    
    def get_source_paths(self, source_name: str) -> list[Path]:
        """Get expanded paths for a source."""
        source_config = self.sources.get(source_name, {})
        if not source_config.get("enabled", False):
            return []
        
        paths = source_config.get("paths", [])
        return [self._expand_path(p) for p in paths]
    
    def is_source_enabled(self, source_name: str) -> bool:
        """Check if a source is enabled."""
        return self.sources.get(source_name, {}).get("enabled", False)

"""Configuration management using pydantic-settings."""
import os
from functools import lru_cache
from pathlib import Path
from typing import Literal, Optional, Dict, Any

import yaml
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and YAML config."""
    
    # Environment
    env: Literal["dev", "test", "prod"] = "dev"
    debug: bool = False
    
    # Data and model paths
    data_dir: str = "data"
    index_path: str = "data/vector_store"
    model_name: str = "llama2"
    chat_model_name: str = "llama2"
    embedding_model_name: str = "bge-small-en-v1.5"
    vector_store_type: Literal["faiss", "chromadb"] = "faiss"
    
    # API settings
    api_host: str = "localhost"
    api_port: int = 8000
    
    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    
    model_config = SettingsConfigDict(
        env_prefix="AGENT_",
        case_sensitive=False,
        env_nested_delimiter="__",
        env_file=None,  # Disable .env file loading
        extra="allow"
    )


def load_yaml_config() -> dict:
    """Load and merge YAML configuration files.
    
    Returns:
        dict: Merged configuration from YAML files
    """
    def load_yaml(path: Path) -> dict:
        if not path.exists():
            return {}
        with open(path) as f:
            return yaml.safe_load(f) or {}

    # Load configurations in priority order
    base_config = load_yaml(Path("configs/settings.yaml"))
    local_config = load_yaml(Path("configs/settings.local.yaml"))
    
    # Merge with local overriding base
    return {**base_config, **local_config}


@lru_cache()
def get_settings() -> Settings:
    """Get application settings with configuration file overrides.
    
    The priority order is:
    1. Environment variables (AGENT_*)
    2. settings.local.yaml (if exists)
    3. settings.yaml
    4. Default values
    
    Returns:
        Settings: Application settings instance
    """
    # Create settings with defaults and environment variables
    settings = Settings()
    
    # Apply YAML config, but allow env vars to take precedence
    yaml_config = load_yaml_config()
    for key, value in yaml_config.items():
        if not value:
            continue
        # Only set from YAML if not set by environment
        env_key = f"AGENT_{key.upper()}"
        if env_key not in os.environ:
            setattr(settings, key, value)
    
    return settings
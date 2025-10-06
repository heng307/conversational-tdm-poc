"""Test configuration management."""
import os
from pathlib import Path

import pytest
import yaml

from agent.core import get_settings


def test_default_settings():
    """Test default settings values."""
    settings = get_settings()
    assert settings.env == "dev"
    assert settings.data_dir == "data"
    assert settings.model_name == "llama2"


def test_yaml_override(tmp_path, monkeypatch):
    """Test YAML configuration override."""
    # Create a temporary settings.yaml
    config_dir = tmp_path / "configs"
    config_dir.mkdir()
    config_path = config_dir / "settings.yaml"
    
    test_config = {
        "env": "test",
        "model_name": "test-model"
    }
    
    with open(config_path, "w") as f:
        yaml.dump(test_config, f)
    
    # Patch the current working directory
    monkeypatch.chdir(tmp_path)
    
    # Clear lru_cache to force reload of settings
    get_settings.cache_clear()
    
    settings = get_settings()
    assert settings.env == "test"
    assert settings.model_name == "test-model"


def test_env_override(monkeypatch):
    """Test environment variable override."""
    # Use monkeypatch to avoid affecting real environment
    monkeypatch.setenv("AGENT_MODEL_NAME", "env-model")
    monkeypatch.setenv("AGENT_DEBUG", "true")
    
    # Clear lru_cache to force reload of settings
    get_settings.cache_clear()
    
    settings = get_settings()
    assert settings.model_name == "env-model"
    assert settings.debug is True
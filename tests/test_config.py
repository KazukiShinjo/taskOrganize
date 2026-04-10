"""Tests for configuration module"""

import os
import tempfile
from pathlib import Path
from src.config import Config, load_config


def test_config_defaults():
    """Test default configuration values"""
    config = Config()
    assert config.google_drive["folder_id"] is None
    assert config.google_drive["credentials_path"] == "credentials.json"
    assert config.notion["database_id"] is None
    assert config.notion["api_token"] is None
    assert config.sync["verbose"] is False
    assert config.sync["dry_run"] is False


def test_config_load_from_env(monkeypatch):
    """Test loading configuration from environment variables"""
    monkeypatch.setenv("GOOGLE_DRIVE_FOLDER_ID", "test_folder_123")
    monkeypatch.setenv("NOTION_DATABASE_ID", "test_db_456")
    monkeypatch.setenv("NOTION_API_TOKEN", "test_token_789")
    monkeypatch.setenv("VERBOSE", "true")
    
    config = Config()
    config.load_from_env()
    
    assert config.google_drive["folder_id"] == "test_folder_123"
    assert config.notion["database_id"] == "test_db_456"
    assert config.notion["api_token"] == "test_token_789"
    assert config.sync["verbose"] is True


def test_config_apply_cli_args():
    """Test applying CLI arguments"""
    config = Config()
    config.apply_cli_args(
        drive_folder_id="cli_folder",
        notion_database_id="cli_db",
        verbose=True,
        dry_run=True
    )
    
    assert config.google_drive["folder_id"] == "cli_folder"
    assert config.notion["database_id"] == "cli_db"
    assert config.sync["verbose"] is True
    assert config.sync["dry_run"] is True


def test_config_to_dict():
    """Test converting config to dictionary"""
    config = Config()
    config.google_drive["folder_id"] = "test_folder"
    config.notion["api_token"] = "secret_token"
    
    config_dict = config.to_dict()
    
    assert config_dict["google_drive"]["folder_id"] == "test_folder"
    assert config_dict["notion"]["api_token"] == "***REDACTED***"


def test_config_validate_missing_fields():
    """Test validation with missing required fields"""
    config = Config()
    is_valid, errors = config.validate()
    
    assert is_valid is False
    assert len(errors) > 0


def test_config_validate_missing_credentials_file():
    """Test validation when credentials file doesn't exist"""
    config = Config()
    config.google_drive["folder_id"] = "test_folder"
    config.notion["database_id"] = "test_db"
    config.notion["api_token"] = "test_token"
    config.google_drive["credentials_path"] = "/nonexistent/path/credentials.json"
    
    is_valid, errors = config.validate()
    assert is_valid is False


def test_config_validate_all_present():
    """Test validation when all required fields are present"""
    with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as f:
        credentials_path = f.name
    
    try:
        config = Config()
        config.google_drive["folder_id"] = "test_folder"
        config.google_drive["credentials_path"] = credentials_path
        config.notion["database_id"] = "test_db"
        config.notion["api_token"] = "test_token"
        
        is_valid, errors = config.validate()
        assert is_valid is True
        assert len(errors) == 0
    
    finally:
        Path(credentials_path).unlink()


def test_load_config_priority():
    """Test configuration loading priority: CLI > file > env"""
    os.environ["GOOGLE_DRIVE_FOLDER_ID"] = "env_folder"
    
    # CLI args should override environment
    config = load_config(
        config_file=None,
        drive_folder_id="cli_folder"
    )
    
    assert config.google_drive["folder_id"] == "cli_folder"

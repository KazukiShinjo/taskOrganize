"""Configuration management module"""

import os
import json
from pathlib import Path
from typing import Optional, Dict, Any
import yaml

from src.logger import get_logger

logger = get_logger(__name__)


class Config:
    """Configuration management class"""
    
    def __init__(self):
        """Initialize configuration with defaults"""
        self.google_drive = {
            "folder_id": None,
            "credentials_path": "credentials.json"
        }
        self.notion = {
            "database_id": None,
            "api_token": None
        }
        self.sync = {
            "verbose": False,
            "dry_run": False,
            "max_retries": 5,
            "retry_delay": 1
        }
    
    def load_from_env(self) -> None:
        """Load configuration from environment variables"""
        logger.debug("Loading configuration from environment variables...")
        
        # Google Drive settings
        if env_val := os.getenv("GOOGLE_DRIVE_FOLDER_ID"):
            self.google_drive["folder_id"] = env_val
            logger.debug("Loaded GOOGLE_DRIVE_FOLDER_ID from environment")
        
        if env_val := os.getenv("GOOGLE_CREDENTIALS_PATH"):
            self.google_drive["credentials_path"] = env_val
            logger.debug("Loaded GOOGLE_CREDENTIALS_PATH from environment")
        
        # Notion settings
        if env_val := os.getenv("NOTION_DATABASE_ID"):
            self.notion["database_id"] = env_val
            logger.debug("Loaded NOTION_DATABASE_ID from environment")
        
        if env_val := os.getenv("NOTION_API_TOKEN"):
            self.notion["api_token"] = env_val
            logger.debug("Loaded NOTION_API_TOKEN from environment")
        
        # Sync settings
        if env_val := os.getenv("VERBOSE"):
            self.sync["verbose"] = env_val.lower() in ("true", "1", "yes")
        
        if env_val := os.getenv("DRY_RUN"):
            self.sync["dry_run"] = env_val.lower() in ("true", "1", "yes")
    
    def load_from_file(self, config_path: str) -> None:
        """
        Load configuration from YAML file
        
        Args:
            config_path: Path to YAML configuration file
        """
        path = Path(config_path)
        
        if not path.exists():
            logger.warning(f"Configuration file not found: {config_path}")
            return
        
        try:
            with open(path, 'r', encoding='utf-8') as f:
                config_data = yaml.safe_load(f) or {}
            
            logger.debug(f"Loaded configuration from {config_path}")
            
            # Merge Google Drive settings
            if "google_drive" in config_data:
                self.google_drive.update(config_data["google_drive"])
            
            # Merge Notion settings
            if "notion" in config_data:
                self.notion.update(config_data["notion"])
            
            # Merge Sync settings
            if "sync" in config_data:
                self.sync.update(config_data["sync"])
        
        except Exception as e:
            logger.error(f"Error loading configuration file: {e}")
            raise
    
    def apply_cli_args(self, **kwargs) -> None:
        """
        Apply CLI arguments to configuration (override previous values)
        
        Args:
            **kwargs: CLI arguments from click
        """
        logger.debug("Applying CLI arguments...")
        
        # Only override if values are provided
        if kwargs.get("drive_folder_id"):
            self.google_drive["folder_id"] = kwargs["drive_folder_id"]
            logger.debug("Set folder_id from CLI")
        
        if kwargs.get("notion_database_id"):
            self.notion["database_id"] = kwargs["notion_database_id"]
            logger.debug("Set database_id from CLI")
        
        if kwargs.get("verbose"):
            self.sync["verbose"] = True
            logger.debug("Set verbose from CLI")
        
        if kwargs.get("dry_run"):
            self.sync["dry_run"] = True
            logger.debug("Set dry_run from CLI")
    
    def validate(self) -> tuple[bool, list[str]]:
        """
        Validate that all required configuration values are set
        
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        if not self.google_drive.get("folder_id"):
            errors.append("Google Drive folder ID is required (--drive-folder-id or GOOGLE_DRIVE_FOLDER_ID)")
        
        if not self.notion.get("database_id"):
            errors.append("Notion database ID is required (--notion-database-id or NOTION_DATABASE_ID)")
        
        if not self.notion.get("api_token"):
            errors.append("Notion API token is required (environment variable NOTION_API_TOKEN or config file)")
        
        # Check Google credentials
        cred_path = Path(self.google_drive["credentials_path"])
        if not cred_path.exists():
            errors.append(f"Google credentials file not found: {self.google_drive['credentials_path']}")
        
        return len(errors) == 0, errors
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary (safe to log, excludes tokens)"""
        safe_config = {
            "google_drive": {
                "folder_id": self.google_drive["folder_id"],
                "credentials_path": self.google_drive["credentials_path"]
            },
            "notion": {
                "database_id": self.notion["database_id"],
                "api_token": "***REDACTED***"
            },
            "sync": self.sync
        }
        return safe_config


def load_config(config_file: Optional[str] = None, **cli_args) -> Config:
    """
    Load and merge configuration from all sources
    
    Priority: CLI args > config file > environment variables > defaults
    
    Args:
        config_file: Path to YAML configuration file
        **cli_args: CLI arguments
    
    Returns:
        Configured Config instance
    """
    config = Config()
    
    # Load in priority order
    config.load_from_env()
    
    if config_file:
        config.load_from_file(config_file)
    
    config.apply_cli_args(**cli_args)
    
    return config

"""Logging configuration module"""

import logging
import sys
from datetime import datetime


def setup_logger(verbose: bool = False, log_file: str = None) -> logging.Logger:
    """
    Setup and configure logger for the application.
    
    Args:
        verbose: If True, set log level to DEBUG; otherwise INFO
        log_file: Optional path to log file. If provided, logs are written to file as well
    
    Returns:
        Configured logger instance
    """
    logger = logging.getLogger("task_organize")
    logger.handlers.clear()  # Clear any existing handlers
    
    level = logging.DEBUG if verbose else logging.INFO
    logger.setLevel(level)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    
    # Format
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler (optional)
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def get_logger(name: str = "task_organize") -> logging.Logger:
    """Get logger instance by name"""
    return logging.getLogger(name)

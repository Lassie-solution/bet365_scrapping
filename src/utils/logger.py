"""Logging configuration using Loguru."""

import sys
from pathlib import Path
from loguru import logger
from src.config.settings import settings

# Remove default handler
logger.remove()

# Add console handler
logger.add(
    sys.stdout,
    colorize=True,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level=settings.log_level,
)

# Add file handler
logger.add(
    settings.log_file,
    rotation="100 MB",
    retention="30 days",
    compression="zip",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
    level=settings.log_level,
)

# Export logger
__all__ = ["logger"]

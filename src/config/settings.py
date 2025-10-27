"""Configuration management for Bet365 scraper."""

import os
from pathlib import Path
from typing import List, Optional
from dotenv import load_dotenv
from pydantic_settings import BaseSettings

# Load environment variables
load_dotenv()

# Project root directory
ROOT_DIR = Path(__file__).parent.parent.parent


class Settings(BaseSettings):
    """Application settings."""

    # Database
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./bet365_odds.db")
    mongo_url: str = os.getenv("MONGO_URL", "mongodb://localhost:27017/")
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379")

    # Scraping
    headless_mode: bool = os.getenv("HEADLESS_MODE", "true").lower() == "true"
    browser_type: str = os.getenv("BROWSER_TYPE", "chrome")
    max_workers: int = int(os.getenv("MAX_WORKERS", "5"))
    request_timeout: int = int(os.getenv("REQUEST_TIMEOUT", "30"))

    # Proxy
    use_proxy: bool = os.getenv("USE_PROXY", "false").lower() == "true"
    proxy_list: Optional[str] = os.getenv("PROXY_LIST")

    # API
    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    api_port: int = int(os.getenv("API_PORT", "8000"))
    api_key: str = os.getenv("API_KEY", "dev-api-key")

    # Logging
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    log_file: str = os.getenv("LOG_FILE", "logs/scraper.log")

    # Bet365
    bet365_username: Optional[str] = os.getenv("BET365_USERNAME")
    bet365_password: Optional[str] = os.getenv("BET365_PASSWORD")
    bet365_base_url: str = "https://www.bet365.com"

    # Directories
    data_dir: Path = ROOT_DIR / "data"
    logs_dir: Path = ROOT_DIR / "logs"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Create directories if they don't exist
        self.data_dir.mkdir(exist_ok=True)
        self.logs_dir.mkdir(exist_ok=True)

    def get_proxy_list(self) -> List[str]:
        """Parse and return proxy list."""
        if self.proxy_list:
            return [p.strip() for p in self.proxy_list.split(",") if p.strip()]
        return []

    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()

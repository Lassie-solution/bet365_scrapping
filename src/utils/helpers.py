"""Helper utilities for scraping."""

import random
import hashlib
from datetime import datetime
from typing import Dict, Any, List, Optional
from fake_useragent import UserAgent


class UserAgentRotator:
    """Rotate user agents to avoid detection."""

    def __init__(self):
        self.ua = UserAgent()

    def get_random(self) -> str:
        """Get a random user agent."""
        return self.ua.random

    def get_chrome(self) -> str:
        """Get a Chrome user agent."""
        return self.ua.chrome

    def get_firefox(self) -> str:
        """Get a Firefox user agent."""
        return self.ua.firefox


class ProxyRotator:
    """Rotate proxies for requests."""

    def __init__(self, proxy_list: List[str]):
        self.proxies = proxy_list
        self.current_index = 0

    def get_next(self) -> Optional[str]:
        """Get next proxy in rotation."""
        if not self.proxies:
            return None

        proxy = self.proxies[self.current_index]
        self.current_index = (self.current_index + 1) % len(self.proxies)
        return proxy

    def get_random(self) -> Optional[str]:
        """Get random proxy."""
        if not self.proxies:
            return None
        return random.choice(self.proxies)


def generate_request_id() -> str:
    """Generate unique request ID."""
    timestamp = datetime.utcnow().isoformat()
    random_str = str(random.random())
    return hashlib.md5(f"{timestamp}{random_str}".encode()).hexdigest()


def clean_odds_value(value: str) -> Optional[float]:
    """Clean and convert odds value to float."""
    if not value:
        return None

    try:
        # Remove common non-numeric characters
        cleaned = value.strip().replace('+', '').replace('−', '-')
        return float(cleaned)
    except (ValueError, AttributeError):
        return None


def parse_event_time(time_str: str) -> Optional[datetime]:
    """Parse event time string to datetime."""
    if not time_str:
        return None

    # Add parsing logic for various time formats
    # This is a placeholder - implement based on actual Bet365 formats
    try:
        return datetime.fromisoformat(time_str)
    except (ValueError, AttributeError):
        return None


def normalize_team_name(name: str) -> str:
    """Normalize team name for consistency."""
    if not name:
        return ""

    # Remove extra whitespace and standardize
    return " ".join(name.strip().split())


def extract_market_type(market_string: str) -> str:
    """Extract and normalize market type."""
    if not market_string:
        return "unknown"

    return market_string.strip().lower().replace(" ", "_")


def calculate_implied_probability(decimal_odds: float) -> float:
    """Calculate implied probability from decimal odds."""
    if decimal_odds <= 0:
        return 0.0
    return 1.0 / decimal_odds


def format_currency(amount: float, currency: str = "USD") -> str:
    """Format amount as currency string."""
    return f"{currency} {amount:.2f}"

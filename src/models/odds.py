"""Data models for odds and events."""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class OddsValue(BaseModel):
    """Individual odds value."""

    outcome: str = Field(..., description="Outcome name (e.g., 'Home', '1', 'Over')")
    decimal_odds: Optional[float] = Field(None, description="Decimal odds value")
    fractional_odds: Optional[str] = Field(None, description="Fractional odds (e.g., '5/1')")
    american_odds: Optional[int] = Field(None, description="American odds (e.g., +200)")
    implied_probability: Optional[float] = Field(None, description="Implied probability")
    is_available: bool = Field(True, description="Whether this odds is currently available")


class Market(BaseModel):
    """Betting market."""

    market_id: str = Field(..., description="Unique market identifier")
    market_name: str = Field(..., description="Market name (e.g., 'Match Winner', 'Over/Under')")
    market_type: str = Field(..., description="Market type category")
    odds: List[OddsValue] = Field(default_factory=list, description="List of odds for this market")
    is_live: bool = Field(False, description="Whether this is a live market")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")


class Team(BaseModel):
    """Team information."""

    name: str = Field(..., description="Team name")
    normalized_name: str = Field(..., description="Normalized team name")
    country: Optional[str] = Field(None, description="Team country")
    logo_url: Optional[str] = Field(None, description="Team logo URL")


class Event(BaseModel):
    """Sporting event."""

    event_id: str = Field(..., description="Unique event identifier")
    sport: str = Field(..., description="Sport type (football, basketball, etc.)")
    league: str = Field(..., description="League/Competition name")
    home_team: Team = Field(..., description="Home team")
    away_team: Team = Field(..., description="Away team")
    event_time: Optional[datetime] = Field(None, description="Event start time")
    is_live: bool = Field(False, description="Whether event is currently live")
    markets: List[Market] = Field(default_factory=list, description="Available markets")
    score: Optional[Dict[str, int]] = Field(None, description="Current score (for live events)")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    scraped_at: datetime = Field(default_factory=datetime.utcnow, description="Scraping timestamp")

    class Config:
        json_schema_extra = {
            "example": {
                "event_id": "12345",
                "sport": "football",
                "league": "Premier League",
                "home_team": {"name": "Manchester United", "normalized_name": "manchester_united"},
                "away_team": {"name": "Liverpool", "normalized_name": "liverpool"},
                "event_time": "2024-01-15T15:00:00",
                "is_live": False,
                "markets": []
            }
        }


class ScrapingResult(BaseModel):
    """Result of a scraping operation."""

    request_id: str = Field(..., description="Unique request identifier")
    sport: str = Field(..., description="Sport that was scraped")
    events_count: int = Field(..., description="Number of events scraped")
    events: List[Event] = Field(default_factory=list, description="Scraped events")
    started_at: datetime = Field(default_factory=datetime.utcnow, description="Scraping start time")
    completed_at: Optional[datetime] = Field(None, description="Scraping completion time")
    status: str = Field("pending", description="Status: pending, running, completed, failed")
    error: Optional[str] = Field(None, description="Error message if failed")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class LiveOddsUpdate(BaseModel):
    """Real-time odds update."""

    event_id: str
    market_id: str
    outcome: str
    old_odds: Optional[float]
    new_odds: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    change_percentage: Optional[float] = None


class ScrapingStats(BaseModel):
    """Statistics about scraping operations."""

    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    total_events: int = 0
    total_markets: int = 0
    average_duration: float = 0.0
    last_scrape: Optional[datetime] = None

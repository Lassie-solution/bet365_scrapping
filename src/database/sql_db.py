"""SQL database integration using SQLAlchemy."""

from datetime import datetime
from typing import List, Optional
from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, JSON, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, Session
from src.config.settings import settings
from src.utils.logger import logger

Base = declarative_base()


class EventDB(Base):
    """Event database model."""

    __tablename__ = "events"

    id = Column(Integer, primary_key=True)
    event_id = Column(String, unique=True, index=True)
    sport = Column(String, index=True)
    league = Column(String)
    home_team_name = Column(String)
    away_team_name = Column(String)
    event_time = Column(DateTime, nullable=True)
    is_live = Column(Boolean, default=False)
    score = Column(JSON, nullable=True)
    metadata = Column(JSON, default={})
    scraped_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    markets = relationship("MarketDB", back_populates="event", cascade="all, delete-orphan")


class MarketDB(Base):
    """Market database model."""

    __tablename__ = "markets"

    id = Column(Integer, primary_key=True)
    market_id = Column(String, unique=True, index=True)
    event_id = Column(Integer, ForeignKey("events.id"))
    market_name = Column(String)
    market_type = Column(String, index=True)
    is_live = Column(Boolean, default=False)
    updated_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    event = relationship("EventDB", back_populates="markets")
    odds = relationship("OddsDB", back_populates="market", cascade="all, delete-orphan")


class OddsDB(Base):
    """Odds database model."""

    __tablename__ = "odds"

    id = Column(Integer, primary_key=True)
    market_id = Column(Integer, ForeignKey("markets.id"))
    outcome = Column(String)
    decimal_odds = Column(Float, nullable=True)
    fractional_odds = Column(String, nullable=True)
    american_odds = Column(Integer, nullable=True)
    implied_probability = Column(Float, nullable=True)
    is_available = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    market = relationship("MarketDB", back_populates="odds")


class OddsHistoryDB(Base):
    """Historical odds tracking."""

    __tablename__ = "odds_history"

    id = Column(Integer, primary_key=True)
    event_id = Column(String, index=True)
    market_type = Column(String)
    outcome = Column(String)
    decimal_odds = Column(Float)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)


class SQLDatabase:
    """SQL database manager."""

    def __init__(self, database_url: str = None):
        """Initialize database connection."""
        self.database_url = database_url or settings.database_url
        self.engine = create_engine(self.database_url)
        self.SessionLocal = sessionmaker(bind=self.engine)

        # Create tables
        Base.metadata.create_all(bind=self.engine)
        logger.info("SQL database initialized")

    def get_session(self) -> Session:
        """Get database session."""
        return self.SessionLocal()

    def save_event(self, event_data: dict) -> EventDB:
        """Save event to database."""
        session = self.get_session()

        try:
            # Check if event exists
            existing = session.query(EventDB).filter_by(event_id=event_data['event_id']).first()

            if existing:
                # Update existing event
                for key, value in event_data.items():
                    if hasattr(existing, key):
                        setattr(existing, key, value)
                existing.updated_at = datetime.utcnow()
                event = existing
            else:
                # Create new event
                event = EventDB(**event_data)
                session.add(event)

            session.commit()
            session.refresh(event)
            logger.debug(f"Saved event {event.event_id}")
            return event

        except Exception as e:
            session.rollback()
            logger.error(f"Failed to save event: {str(e)}")
            raise
        finally:
            session.close()

    def save_market(self, market_data: dict, event_db_id: int) -> MarketDB:
        """Save market to database."""
        session = self.get_session()

        try:
            market_data['event_id'] = event_db_id
            market = MarketDB(**market_data)
            session.add(market)
            session.commit()
            session.refresh(market)
            return market

        except Exception as e:
            session.rollback()
            logger.error(f"Failed to save market: {str(e)}")
            raise
        finally:
            session.close()

    def save_odds(self, odds_data: dict, market_db_id: int) -> OddsDB:
        """Save odds to database."""
        session = self.get_session()

        try:
            odds_data['market_id'] = market_db_id
            odds = OddsDB(**odds_data)
            session.add(odds)
            session.commit()
            session.refresh(odds)
            return odds

        except Exception as e:
            session.rollback()
            logger.error(f"Failed to save odds: {str(e)}")
            raise
        finally:
            session.close()

    def save_odds_history(self, event_id: str, market_type: str, outcome: str, odds: float):
        """Save historical odds data."""
        session = self.get_session()

        try:
            history = OddsHistoryDB(
                event_id=event_id,
                market_type=market_type,
                outcome=outcome,
                decimal_odds=odds
            )
            session.add(history)
            session.commit()

        except Exception as e:
            session.rollback()
            logger.error(f"Failed to save odds history: {str(e)}")
        finally:
            session.close()

    def get_events_by_sport(self, sport: str, limit: int = 100) -> List[EventDB]:
        """Get events by sport."""
        session = self.get_session()
        try:
            events = session.query(EventDB).filter_by(sport=sport).limit(limit).all()
            return events
        finally:
            session.close()

    def get_live_events(self) -> List[EventDB]:
        """Get all live events."""
        session = self.get_session()
        try:
            events = session.query(EventDB).filter_by(is_live=True).all()
            return events
        finally:
            session.close()

    def get_event_with_markets(self, event_id: str) -> Optional[EventDB]:
        """Get event with all markets and odds."""
        session = self.get_session()
        try:
            event = session.query(EventDB).filter_by(event_id=event_id).first()
            return event
        finally:
            session.close()

    def cleanup_old_events(self, days: int = 7):
        """Remove events older than specified days."""
        session = self.get_session()
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            deleted = session.query(EventDB).filter(EventDB.scraped_at < cutoff_date).delete()
            session.commit()
            logger.info(f"Cleaned up {deleted} old events")
        except Exception as e:
            session.rollback()
            logger.error(f"Cleanup failed: {str(e)}")
        finally:
            session.close()

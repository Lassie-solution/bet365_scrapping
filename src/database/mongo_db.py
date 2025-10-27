"""MongoDB integration for flexible document storage."""

from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from pymongo import MongoClient, ASCENDING, DESCENDING
from src.config.settings import settings
from src.utils.logger import logger


class MongoDatabase:
    """MongoDB manager for odds data."""

    def __init__(self, connection_url: str = None):
        """Initialize MongoDB connection."""
        self.connection_url = connection_url or settings.mongo_url
        self.client = MongoClient(self.connection_url)
        self.db = self.client['bet365_scraper']

        # Collections
        self.events = self.db['events']
        self.odds_history = self.db['odds_history']
        self.scraping_logs = self.db['scraping_logs']

        # Create indexes
        self._create_indexes()
        logger.info("MongoDB initialized")

    def _create_indexes(self):
        """Create database indexes for performance."""
        # Events indexes
        self.events.create_index([("event_id", ASCENDING)], unique=True)
        self.events.create_index([("sport", ASCENDING)])
        self.events.create_index([("is_live", ASCENDING)])
        self.events.create_index([("scraped_at", DESCENDING)])

        # Odds history indexes
        self.odds_history.create_index([("event_id", ASCENDING)])
        self.odds_history.create_index([("timestamp", DESCENDING)])

        # Scraping logs indexes
        self.scraping_logs.create_index([("timestamp", DESCENDING)])

    def save_event(self, event: Dict[str, Any]) -> str:
        """
        Save or update event.

        Args:
            event: Event data dictionary

        Returns:
            Event ID
        """
        try:
            event['updated_at'] = datetime.utcnow()

            result = self.events.update_one(
                {"event_id": event['event_id']},
                {"$set": event},
                upsert=True
            )

            logger.debug(f"Saved event {event['event_id']} to MongoDB")
            return event['event_id']

        except Exception as e:
            logger.error(f"Failed to save event to MongoDB: {str(e)}")
            raise

    def save_events_bulk(self, events: List[Dict[str, Any]]) -> int:
        """
        Save multiple events in bulk.

        Args:
            events: List of event dictionaries

        Returns:
            Number of events saved
        """
        try:
            from pymongo import UpdateOne

            operations = []
            for event in events:
                event['updated_at'] = datetime.utcnow()
                operations.append(
                    UpdateOne(
                        {"event_id": event['event_id']},
                        {"$set": event},
                        upsert=True
                    )
                )

            if operations:
                result = self.events.bulk_write(operations)
                logger.info(f"Bulk saved {len(events)} events to MongoDB")
                return result.upserted_count + result.modified_count

            return 0

        except Exception as e:
            logger.error(f"Bulk save failed: {str(e)}")
            raise

    def get_event(self, event_id: str) -> Optional[Dict[str, Any]]:
        """Get event by ID."""
        return self.events.find_one({"event_id": event_id})

    def get_events_by_sport(self, sport: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Get events by sport."""
        return list(
            self.events.find({"sport": sport})
            .sort("scraped_at", DESCENDING)
            .limit(limit)
        )

    def get_live_events(self) -> List[Dict[str, Any]]:
        """Get all live events."""
        return list(self.events.find({"is_live": True}))

    def save_odds_snapshot(self, event_id: str, markets: List[Dict[str, Any]]):
        """Save historical odds snapshot."""
        try:
            snapshot = {
                "event_id": event_id,
                "markets": markets,
                "timestamp": datetime.utcnow()
            }

            self.odds_history.insert_one(snapshot)
            logger.debug(f"Saved odds snapshot for event {event_id}")

        except Exception as e:
            logger.error(f"Failed to save odds snapshot: {str(e)}")

    def get_odds_history(
        self,
        event_id: str,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """Get historical odds for an event."""
        query = {"event_id": event_id}

        if start_time or end_time:
            query["timestamp"] = {}
            if start_time:
                query["timestamp"]["$gte"] = start_time
            if end_time:
                query["timestamp"]["$lte"] = end_time

        return list(
            self.odds_history.find(query)
            .sort("timestamp", ASCENDING)
        )

    def log_scraping_operation(
        self,
        operation_type: str,
        status: str,
        details: Dict[str, Any]
    ):
        """Log scraping operation."""
        try:
            log_entry = {
                "operation_type": operation_type,
                "status": status,
                "details": details,
                "timestamp": datetime.utcnow()
            }

            self.scraping_logs.insert_one(log_entry)

        except Exception as e:
            logger.error(f"Failed to log operation: {str(e)}")

    def get_scraping_stats(self, days: int = 7) -> Dict[str, Any]:
        """Get scraping statistics."""
        cutoff = datetime.utcnow() - timedelta(days=days)

        pipeline = [
            {"$match": {"timestamp": {"$gte": cutoff}}},
            {
                "$group": {
                    "_id": "$status",
                    "count": {"$sum": 1}
                }
            }
        ]

        results = list(self.scraping_logs.aggregate(pipeline))

        stats = {
            "total": sum(r['count'] for r in results),
            "by_status": {r['_id']: r['count'] for r in results}
        }

        return stats

    def cleanup_old_data(self, days: int = 30):
        """Remove old data."""
        cutoff = datetime.utcnow() - timedelta(days=days)

        try:
            # Clean old events
            events_result = self.events.delete_many({"scraped_at": {"$lt": cutoff}})
            logger.info(f"Deleted {events_result.deleted_count} old events")

            # Clean old odds history
            odds_result = self.odds_history.delete_many({"timestamp": {"$lt": cutoff}})
            logger.info(f"Deleted {odds_result.deleted_count} old odds snapshots")

            # Clean old logs
            logs_result = self.scraping_logs.delete_many({"timestamp": {"$lt": cutoff}})
            logger.info(f"Deleted {logs_result.deleted_count} old logs")

        except Exception as e:
            logger.error(f"Cleanup failed: {str(e)}")

    def close(self):
        """Close MongoDB connection."""
        self.client.close()
        logger.info("MongoDB connection closed")

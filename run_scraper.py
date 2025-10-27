"""Main entry point for running the scraper."""

import asyncio
import argparse
from src.scrapers.football import FootballScraper
from src.scrapers.basketball import BasketballScraper
from src.core.exporter import DataExporter
from src.database.mongo_db import MongoDatabase
from src.utils.logger import logger


async def run_scraper(
    sport: str,
    export_format: str = 'json',
    save_to_db: bool = True,
    headless: bool = True
):
    """
    Run the scraper for specified sport.

    Args:
        sport: Sport to scrape (football, basketball)
        export_format: Export format (json, csv, excel)
        save_to_db: Save to MongoDB
        headless: Run browser in headless mode
    """
    logger.info(f"Starting scraper for {sport}")

    # Initialize scraper based on sport
    if sport == 'football':
        scraper = FootballScraper(use_playwright=True, headless=headless)
    elif sport == 'basketball':
        scraper = BasketballScraper(use_playwright=True, headless=headless)
    else:
        raise ValueError(f"Unsupported sport: {sport}")

    try:
        # Initialize browser
        await scraper.initialize_async()
        logger.info("Browser initialized")

        # Scrape data
        result = await scraper.scrape_sport_async(sport)

        logger.success(f"Scraping completed: {result.events_count} events")

        # Save to database
        if save_to_db and result.events:
            logger.info("Saving to database...")
            db = MongoDatabase()
            events_data = [e.model_dump(mode='json') for e in result.events]
            saved_count = db.save_events_bulk(events_data)
            logger.success(f"Saved {saved_count} events to database")

        # Export data
        if result.events:
            logger.info(f"Exporting to {export_format}...")
            exporter = DataExporter()
            filepath = exporter.export_scraping_result(result, format=export_format)
            logger.success(f"Data exported to: {filepath}")

        return result

    except Exception as e:
        logger.error(f"Scraping failed: {str(e)}")
        raise

    finally:
        await scraper.close_async()
        logger.info("Browser closed")


def main():
    """Main function with CLI argument parsing."""
    parser = argparse.ArgumentParser(description="Bet365 Odds Scraper")

    parser.add_argument(
        'sport',
        choices=['football', 'basketball'],
        help='Sport to scrape'
    )

    parser.add_argument(
        '--format',
        choices=['json', 'csv', 'excel'],
        default='json',
        help='Export format (default: json)'
    )

    parser.add_argument(
        '--no-db',
        action='store_true',
        help='Do not save to database'
    )

    parser.add_argument(
        '--visible',
        action='store_true',
        help='Run browser in visible mode (not headless)'
    )

    args = parser.parse_args()

    # Run scraper
    asyncio.run(run_scraper(
        sport=args.sport,
        export_format=args.format,
        save_to_db=not args.no_db,
        headless=not args.visible
    ))


if __name__ == "__main__":
    main()

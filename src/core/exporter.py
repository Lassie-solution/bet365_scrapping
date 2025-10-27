"""Data export functionality for multiple formats."""

import json
import csv
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
import pandas as pd
from src.models.odds import Event, ScrapingResult
from src.config.settings import settings
from src.utils.logger import logger


class DataExporter:
    """Export scraped data to various formats."""

    def __init__(self, output_dir: Optional[Path] = None):
        """
        Initialize exporter.

        Args:
            output_dir: Directory for exported files (default: settings.data_dir)
        """
        self.output_dir = output_dir or settings.data_dir
        self.output_dir.mkdir(exist_ok=True)

    def export_to_json(
        self,
        data: Any,
        filename: Optional[str] = None,
        pretty: bool = True
    ) -> Path:
        """
        Export data to JSON file.

        Args:
            data: Data to export (ScrapingResult, list of Events, or dict)
            filename: Output filename (auto-generated if None)
            pretty: Pretty print JSON

        Returns:
            Path to exported file
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"odds_export_{timestamp}.json"

        filepath = self.output_dir / filename

        # Convert Pydantic models to dict
        if isinstance(data, (Event, ScrapingResult)):
            data = data.model_dump(mode='json')
        elif isinstance(data, list) and data and isinstance(data[0], Event):
            data = [event.model_dump(mode='json') for event in data]

        with open(filepath, 'w', encoding='utf-8') as f:
            if pretty:
                json.dump(data, f, indent=2, ensure_ascii=False, default=str)
            else:
                json.dump(data, f, ensure_ascii=False, default=str)

        logger.info(f"Exported data to JSON: {filepath}")
        return filepath

    def export_to_csv(
        self,
        events: List[Event],
        filename: Optional[str] = None,
        flatten: bool = True
    ) -> Path:
        """
        Export events to CSV file.

        Args:
            events: List of Event objects
            filename: Output filename (auto-generated if None)
            flatten: Flatten nested structures

        Returns:
            Path to exported file
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"odds_export_{timestamp}.csv"

        filepath = self.output_dir / filename

        if flatten:
            # Flatten events and markets into rows
            rows = []
            for event in events:
                base_data = {
                    'event_id': event.event_id,
                    'sport': event.sport,
                    'league': event.league,
                    'home_team': event.home_team.name,
                    'away_team': event.away_team.name,
                    'event_time': event.event_time,
                    'is_live': event.is_live,
                    'scraped_at': event.scraped_at
                }

                if event.markets:
                    for market in event.markets:
                        for odd in market.odds:
                            row = base_data.copy()
                            row.update({
                                'market_name': market.market_name,
                                'market_type': market.market_type,
                                'outcome': odd.outcome,
                                'decimal_odds': odd.decimal_odds,
                                'fractional_odds': odd.fractional_odds,
                                'american_odds': odd.american_odds,
                            })
                            rows.append(row)
                else:
                    rows.append(base_data)

            # Write to CSV
            if rows:
                df = pd.DataFrame(rows)
                df.to_csv(filepath, index=False, encoding='utf-8')
        else:
            # Simple CSV without flattening
            data = [event.model_dump(mode='json') for event in events]
            df = pd.DataFrame(data)
            df.to_csv(filepath, index=False, encoding='utf-8')

        logger.info(f"Exported data to CSV: {filepath}")
        return filepath

    def export_to_excel(
        self,
        events: List[Event],
        filename: Optional[str] = None
    ) -> Path:
        """
        Export events to Excel file with multiple sheets.

        Args:
            events: List of Event objects
            filename: Output filename (auto-generated if None)

        Returns:
            Path to exported file
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"odds_export_{timestamp}.xlsx"

        filepath = self.output_dir / filename

        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            # Events sheet
            events_data = []
            for event in events:
                events_data.append({
                    'event_id': event.event_id,
                    'sport': event.sport,
                    'league': event.league,
                    'home_team': event.home_team.name,
                    'away_team': event.away_team.name,
                    'event_time': event.event_time,
                    'is_live': event.is_live,
                    'markets_count': len(event.markets),
                    'scraped_at': event.scraped_at
                })

            df_events = pd.DataFrame(events_data)
            df_events.to_excel(writer, sheet_name='Events', index=False)

            # Markets and odds sheet
            markets_data = []
            for event in events:
                for market in event.markets:
                    for odd in market.odds:
                        markets_data.append({
                            'event_id': event.event_id,
                            'home_team': event.home_team.name,
                            'away_team': event.away_team.name,
                            'market_name': market.market_name,
                            'outcome': odd.outcome,
                            'decimal_odds': odd.decimal_odds,
                            'fractional_odds': odd.fractional_odds,
                            'is_live': market.is_live
                        })

            if markets_data:
                df_markets = pd.DataFrame(markets_data)
                df_markets.to_excel(writer, sheet_name='Markets & Odds', index=False)

        logger.info(f"Exported data to Excel: {filepath}")
        return filepath

    def export_scraping_result(
        self,
        result: ScrapingResult,
        format: str = 'json'
    ) -> Path:
        """
        Export ScrapingResult to specified format.

        Args:
            result: ScrapingResult object
            format: Export format ('json', 'csv', 'excel')

        Returns:
            Path to exported file
        """
        sport = result.sport
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        if format == 'json':
            filename = f"{sport}_odds_{timestamp}.json"
            return self.export_to_json(result, filename)

        elif format == 'csv':
            filename = f"{sport}_odds_{timestamp}.csv"
            return self.export_to_csv(result.events, filename)

        elif format == 'excel':
            filename = f"{sport}_odds_{timestamp}.xlsx"
            return self.export_to_excel(result.events, filename)

        else:
            raise ValueError(f"Unsupported format: {format}")

    def create_summary_report(self, results: List[ScrapingResult]) -> Dict[str, Any]:
        """
        Create summary report from multiple scraping results.

        Args:
            results: List of ScrapingResult objects

        Returns:
            Summary dictionary
        """
        total_events = sum(r.events_count for r in results)
        successful = [r for r in results if r.status == 'completed']
        failed = [r for r in results if r.status == 'failed']

        summary = {
            'total_operations': len(results),
            'successful': len(successful),
            'failed': len(failed),
            'total_events': total_events,
            'by_sport': {},
            'timestamp': datetime.utcnow()
        }

        # Group by sport
        for result in results:
            sport = result.sport
            if sport not in summary['by_sport']:
                summary['by_sport'][sport] = {
                    'events': 0,
                    'operations': 0
                }

            summary['by_sport'][sport]['events'] += result.events_count
            summary['by_sport'][sport]['operations'] += 1

        return summary

    def export_summary_report(
        self,
        results: List[ScrapingResult],
        filename: Optional[str] = None
    ) -> Path:
        """Export summary report to JSON."""
        summary = self.create_summary_report(results)

        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"summary_report_{timestamp}.json"

        return self.export_to_json(summary, filename)

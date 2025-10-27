"""Main scraper class with memory extraction."""

import asyncio
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from bs4 import BeautifulSoup
from src.core.browser import PlaywrightBrowser, SeleniumBrowser
from src.models.odds import Event, Market, Team, OddsValue, ScrapingResult
from src.config.settings import settings
from src.utils.logger import logger
from src.utils.decorators import retry, log_execution
from src.utils.helpers import generate_request_id, normalize_team_name, clean_odds_value


class Bet365Scraper:
    """Main scraper for Bet365 odds."""

    def __init__(self, use_playwright: bool = True, headless: bool = None, proxy: Optional[str] = None):
        """
        Initialize scraper.

        Args:
            use_playwright: Use Playwright (True) or Selenium (False)
            headless: Run browser in headless mode (default: from settings)
            proxy: Proxy server to use
        """
        self.use_playwright = use_playwright
        self.headless = headless if headless is not None else settings.headless_mode
        self.proxy = proxy
        self.browser = None
        self.base_url = settings.bet365_base_url

    async def initialize_async(self):
        """Initialize async browser (Playwright)."""
        if self.use_playwright:
            self.browser = PlaywrightBrowser()
            await self.browser.initialize(headless=self.headless, proxy=self.proxy)
        else:
            raise ValueError("Use initialize() for Selenium browser")

    def initialize(self):
        """Initialize sync browser (Selenium)."""
        if not self.use_playwright:
            self.browser = SeleniumBrowser()
            self.browser.initialize(headless=self.headless, proxy=self.proxy)
        else:
            raise ValueError("Use initialize_async() for Playwright browser")

    @retry(max_attempts=3, delay=2.0)
    async def extract_javascript_data(self) -> Dict[str, Any]:
        """
        Extract data from JavaScript variables and browser memory.

        This method extracts odds data that is stored in JavaScript variables
        and browser memory, which is often more complete than rendered HTML.
        """
        logger.info("Extracting data from JavaScript/browser memory")

        # Common Bet365 JavaScript variable patterns
        extraction_scripts = [
            # Extract odds data from config objects
            """() => window.config || window.CONFIG || {}""",
            # Extract from React/Angular state
            """() => {
                const reactRoot = document.querySelector('[data-reactroot]');
                if (reactRoot && reactRoot._reactRootContainer) {
                    return reactRoot._reactRootContainer._internalRoot.current.memoizedState;
                }
                return {};
            }""",
            # Extract from window.__INITIAL_STATE__
            """() => window.__INITIAL_STATE__ || window.__PRELOADED_STATE__ || {}""",
            # Extract odds from data attributes
            """() => {
                const oddsElements = document.querySelectorAll('[data-odds], [data-price]');
                return Array.from(oddsElements).map(el => ({
                    odds: el.getAttribute('data-odds') || el.getAttribute('data-price'),
                    market: el.getAttribute('data-market'),
                    selection: el.getAttribute('data-selection'),
                    eventId: el.getAttribute('data-event-id')
                }));
            }""",
            # Extract from JSON-LD structured data
            """() => {
                const scripts = document.querySelectorAll('script[type="application/ld+json"]');
                return Array.from(scripts).map(s => {
                    try { return JSON.parse(s.textContent); }
                    catch(e) { return null; }
                }).filter(Boolean);
            }""",
        ]

        extracted_data = {}

        for i, script in enumerate(extraction_scripts):
            try:
                data = await self.browser.execute_script(script)
                if data:
                    extracted_data[f"source_{i}"] = data
                    logger.debug(f"Extracted data from source {i}")
            except Exception as e:
                logger.warning(f"Failed to extract from source {i}: {str(e)}")

        return extracted_data

    async def extract_network_requests(self) -> List[Dict[str, Any]]:
        """
        Monitor and extract data from network requests.

        Many betting sites load odds via AJAX/API calls. This method
        intercepts those requests to get real-time data.
        """
        logger.info("Extracting data from network requests")

        # This is a simplified version - in production, you'd set up
        # request interception before navigating to the page
        network_data = []

        if isinstance(self.browser, PlaywrightBrowser):
            network_data = await self.browser.extract_network_data()

        return network_data

    def parse_html_odds(self, html: str) -> List[Dict[str, Any]]:
        """
        Parse odds from HTML as fallback.

        Args:
            html: Page HTML content

        Returns:
            List of parsed odds data
        """
        logger.info("Parsing HTML for odds data")

        soup = BeautifulSoup(html, 'lxml')
        parsed_data = []

        # Common selectors for betting sites (adjust based on actual Bet365 structure)
        event_selectors = [
            '.event-block',
            '.match-container',
            '[class*="event"]',
            '[class*="fixture"]'
        ]

        for selector in event_selectors:
            events = soup.select(selector)
            if events:
                logger.debug(f"Found {len(events)} events with selector: {selector}")

                for event in events:
                    try:
                        event_data = self._parse_event_element(event)
                        if event_data:
                            parsed_data.append(event_data)
                    except Exception as e:
                        logger.warning(f"Failed to parse event: {str(e)}")

        return parsed_data

    def _parse_event_element(self, element) -> Optional[Dict[str, Any]]:
        """Parse individual event element."""
        # This is a template - adjust selectors based on actual Bet365 structure
        try:
            event_data = {
                'teams': [],
                'odds': [],
                'metadata': {}
            }

            # Extract team names
            team_elements = element.select('.team-name, .participant')
            event_data['teams'] = [normalize_team_name(t.text) for t in team_elements]

            # Extract odds
            odds_elements = element.select('.odds, .price, [class*="odd"]')
            for odd_el in odds_elements:
                odds_value = clean_odds_value(odd_el.text)
                if odds_value:
                    event_data['odds'].append({
                        'value': odds_value,
                        'selection': odd_el.get('data-selection', '')
                    })

            # Extract event ID
            event_id = element.get('data-event-id') or element.get('id', '')
            event_data['event_id'] = event_id

            return event_data if event_data['teams'] or event_data['odds'] else None

        except Exception as e:
            logger.error(f"Error parsing event element: {str(e)}")
            return None

    @log_execution
    async def scrape_sport_async(self, sport: str, league: Optional[str] = None) -> ScrapingResult:
        """
        Scrape odds for a specific sport (async).

        Args:
            sport: Sport type (football, basketball, etc.)
            league: Optional league filter

        Returns:
            ScrapingResult with events and odds
        """
        request_id = generate_request_id()
        logger.info(f"Starting scrape for {sport} (Request ID: {request_id})")

        result = ScrapingResult(
            request_id=request_id,
            sport=sport,
            events_count=0,
            status="running"
        )

        try:
            # Navigate to sport page
            sport_url = f"{self.base_url}/#/AC/B1/C1/D13/E{self._get_sport_code(sport)}/F2/"
            await self.browser.goto(sport_url)

            # Wait for content to load
            await asyncio.sleep(3)  # Adjust based on actual load time

            # Extract data from multiple sources
            js_data = await self.extract_javascript_data()
            network_data = await self.extract_network_requests()
            html = await self.browser.get_html()
            html_data = self.parse_html_odds(html)

            # Merge and process all data sources
            events = self._process_scraped_data(js_data, network_data, html_data, sport)

            result.events = events
            result.events_count = len(events)
            result.completed_at = datetime.utcnow()
            result.status = "completed"

            logger.success(f"Scraped {len(events)} events for {sport}")

        except Exception as e:
            logger.error(f"Scraping failed: {str(e)}")
            result.status = "failed"
            result.error = str(e)
            result.completed_at = datetime.utcnow()

        return result

    def _get_sport_code(self, sport: str) -> str:
        """Get Bet365 sport code."""
        sport_codes = {
            'football': '1',
            'basketball': '18',
            'tennis': '13',
            'ice_hockey': '17',
            'baseball': '16',
            'volleyball': '91',
        }
        return sport_codes.get(sport.lower(), '1')

    def _process_scraped_data(
        self,
        js_data: Dict[str, Any],
        network_data: List[Dict[str, Any]],
        html_data: List[Dict[str, Any]],
        sport: str
    ) -> List[Event]:
        """
        Process and merge data from different sources into Event objects.

        Args:
            js_data: Data from JavaScript extraction
            network_data: Data from network requests
            html_data: Data from HTML parsing
            sport: Sport type

        Returns:
            List of Event objects
        """
        events = []

        # Process HTML data (most reliable fallback)
        for item in html_data:
            try:
                if len(item.get('teams', [])) >= 2:
                    event = Event(
                        event_id=item.get('event_id', generate_request_id()),
                        sport=sport,
                        league=item.get('metadata', {}).get('league', 'Unknown'),
                        home_team=Team(
                            name=item['teams'][0],
                            normalized_name=normalize_team_name(item['teams'][0])
                        ),
                        away_team=Team(
                            name=item['teams'][1],
                            normalized_name=normalize_team_name(item['teams'][1])
                        ),
                        markets=self._create_markets_from_odds(item.get('odds', []))
                    )
                    events.append(event)
            except Exception as e:
                logger.warning(f"Failed to create event from HTML data: {str(e)}")

        # TODO: Merge with JS and network data for enrichment

        return events

    def _create_markets_from_odds(self, odds_data: List[Dict[str, Any]]) -> List[Market]:
        """Create Market objects from odds data."""
        markets = []

        if not odds_data:
            return markets

        # Group odds by market type
        market = Market(
            market_id=generate_request_id(),
            market_name="Match Winner",
            market_type="match_winner"
        )

        for odd in odds_data:
            odds_value = OddsValue(
                outcome=odd.get('selection', 'Unknown'),
                decimal_odds=odd.get('value')
            )
            market.odds.append(odds_value)

        if market.odds:
            markets.append(market)

        return markets

    async def close_async(self):
        """Close async browser."""
        if self.browser:
            await self.browser.close()

    def close(self):
        """Close sync browser."""
        if self.browser:
            self.browser.close()

"""Run real Bet365 scraping using undetected Chrome browser."""

import time
from datetime import datetime
from src.core.undetected_browser import UndetectedBrowser
from src.core.exporter import DataExporter
from src.utils.logger import logger
from src.models.odds import Event, Market, OddsValue, Team
from bs4 import BeautifulSoup
from typing import List, Dict, Any


def scrape_bet365_live():
    """Scrape real Bet365 live odds using undetected browser."""
    logger.info("=" * 70)
    logger.info("REAL BET365 SCRAPING - UNDETECTED MODE")
    logger.info("=" * 70)

    # Initialize undetected browser
    browser = UndetectedBrowser()

    try:
        # Initialize browser
        logger.info("\n1. Initializing undetected Chrome browser...")
        browser.initialize(headless=False)  # Keep visible to see what happens
        logger.success("Browser initialized!")

        # Navigate to Bet365
        logger.info("\n2. Navigating to Bet365...")
        bet365_url = "https://www.bet365.com"
        success = browser.goto(bet365_url, wait_time=10)

        if not success:
            logger.error("Failed to navigate to Bet365")
            return []

        # Check page title
        title = browser.get_title()
        logger.info(f"Page title: {title}")

        # Check if Cloudflare blocked us
        if "cloudflare" in title.lower() or "attention required" in title.lower():
            logger.warning("Cloudflare detected! Waiting for automatic bypass...")
            time.sleep(15)  # Give undetected-chromedriver time to bypass
            title = browser.get_title()
            logger.info(f"New page title: {title}")

        logger.success(f"Successfully opened: {bet365_url}")

        # Try to navigate to football section
        logger.info("\n3. Attempting to access football odds...")

        # Try different Bet365 URLs for football
        football_urls = [
            "https://www.bet365.com/#/HO/",  # Home page
            "https://www.bet365.com/#/IP/",  # In-Play
            "https://www.bet365.com/#/AC/B1/C1/D13/E1/F2/",  # Football
        ]

        all_events = []

        for url in football_urls:
            try:
                logger.info(f"\nTrying URL: {url}")
                browser.goto(url, wait_time=8)

                # Get page info
                title = browser.get_title()
                current_url = browser.get_current_url()
                logger.info(f"Page title: {title}")
                logger.info(f"Current URL: {current_url}")

                # Extract data using JavaScript
                logger.info("\n4. Extracting odds data...")

                # Try to extract from window objects
                js_scripts = [
                    "return window.config || {};",
                    "return window.__INITIAL_STATE__ || {};",
                    "return window.__PRELOADED_STATE__ || {};",
                    "return document.querySelectorAll('[data-odds]').length;",
                    "return document.querySelectorAll('.event-block').length;",
                    "return document.querySelectorAll('[class*=\"fixture\"]').length;",
                ]

                for idx, script in enumerate(js_scripts):
                    result = browser.execute_script(script)
                    if result:
                        logger.info(f"JS extraction {idx+1}: {type(result)} - {str(result)[:100]}")

                # Get HTML and parse
                html = browser.get_html()
                logger.info(f"Page HTML size: {len(html)} characters")

                # Save HTML for debugging
                with open("data/bet365_page.html", "w", encoding="utf-8") as f:
                    f.write(html)
                logger.info("Saved HTML to data/bet365_page.html for debugging")

                # Parse HTML with BeautifulSoup
                soup = BeautifulSoup(html, 'lxml')

                # Try different selectors to find events
                selectors = [
                    '.event-block',
                    '.match-container',
                    '[class*="event"]',
                    '[class*="fixture"]',
                    '[class*="match"]',
                    '[data-eventid]',
                ]

                found_elements = False
                for selector in selectors:
                    elements = soup.select(selector)
                    if elements:
                        logger.info(f"Found {len(elements)} elements with selector: {selector}")
                        found_elements = True

                if found_elements:
                    logger.success("Found betting data on page!")

                    # Extract events (simplified parsing)
                    events = extract_events_from_html(soup)

                    if events:
                        logger.success(f"Extracted {len(events)} events!")
                        all_events.extend(events)
                        break  # Stop trying other URLs
                else:
                    logger.warning(f"No betting elements found on {url}")

            except Exception as e:
                logger.warning(f"Error processing {url}: {e}")
                continue

        # Display and export results
        if all_events:
            logger.success(f"\n5. Successfully scraped {len(all_events)} events!")

            # Display results
            logger.info("\n" + "=" * 70)
            logger.info("SCRAPED EVENTS")
            logger.info("=" * 70)

            for idx, event in enumerate(all_events[:5], 1):  # Show first 5
                event_dict = event if isinstance(event, dict) else event.model_dump()
                logger.info(f"\nEvent {idx}:")
                logger.info(f"  ID: {event_dict.get('event_id', 'N/A')}")
                logger.info(f"  Sport: {event_dict.get('sport', 'N/A')}")
                logger.info(f"  League: {event_dict.get('league', 'N/A')}")

                if 'home_team' in event_dict and 'away_team' in event_dict:
                    home = event_dict['home_team'].get('name', 'N/A') if isinstance(event_dict['home_team'], dict) else event_dict['home_team'].name
                    away = event_dict['away_team'].get('name', 'N/A') if isinstance(event_dict['away_team'], dict) else event_dict['away_team'].name
                    logger.info(f"  Match: {home} vs {away}")

            # Export results
            logger.info("\n6. Exporting results...")
            exporter = DataExporter()

            # Convert to dict if needed
            events_data = []
            for event in all_events:
                if isinstance(event, dict):
                    events_data.append(event)
                else:
                    events_data.append(event.model_dump())

            json_file = exporter.export_to_json(events_data, "real_bet365_scrape.json")
            logger.success(f"Exported to JSON: {json_file}")

            csv_file = exporter.export_to_csv(events_data, "real_bet365_scrape.csv")
            logger.success(f"Exported to CSV: {csv_file}")

            return all_events
        else:
            # No data found
            logger.warning("\n" + "=" * 70)
            logger.warning("NOTICE: Could not extract odds data")
            logger.warning("=" * 70)
            logger.warning("\nPossible reasons:")
            logger.warning("1. Bet365 HTML structure is different than expected")
            logger.warning("2. Geo-blocking (Bet365 not available in your region)")
            logger.warning("3. Login required to see odds")
            logger.warning("4. Page uses dynamic loading (data loads after page loads)")
            logger.warning("\nWhat you can do:")
            logger.warning("1. Check browser window - can you see odds?")
            logger.warning("2. Check data/bet365_page.html to see page structure")
            logger.warning("3. Look for betting data in the HTML file")
            logger.warning("4. Update selectors in this script based on actual HTML")

            # Keep browser open for manual inspection
            logger.info("\nBrowser will stay open for 60 seconds for manual inspection...")
            logger.info("You can manually navigate to see the page structure")
            time.sleep(60)

            return []

    except Exception as e:
        logger.error(f"\nScraping failed: {e}")
        import traceback
        traceback.print_exc()
        return []

    finally:
        logger.info("\nClosing browser...")
        browser.close()
        logger.info("Done!")


def extract_events_from_html(soup: BeautifulSoup) -> List[Dict[str, Any]]:
    """
    Extract betting events from HTML.

    This is a basic parser - you'll need to customize based on actual Bet365 HTML.
    """
    events = []

    # Try to find event containers
    # NOTE: These selectors are examples - adjust based on actual Bet365 HTML
    event_containers = soup.select('[class*="event"], [class*="fixture"], [class*="match"]')

    for container in event_containers[:10]:  # Limit to first 10 for testing
        try:
            # Extract event data
            event_data = {
                'event_id': container.get('data-eventid') or container.get('id') or f"event_{len(events)}",
                'sport': 'football',
                'league': 'Unknown',
                'home_team': {'name': 'Team 1', 'score': None},
                'away_team': {'name': 'Team 2', 'score': None},
                'event_time': None,
                'is_live': False,
                'markets': [],
                'scraped_at': datetime.utcnow().isoformat(),
            }

            # Try to extract team names
            team_elements = container.select('[class*="team"], [class*="participant"]')
            if len(team_elements) >= 2:
                event_data['home_team']['name'] = team_elements[0].get_text(strip=True)
                event_data['away_team']['name'] = team_elements[1].get_text(strip=True)

            # Try to extract odds
            odds_elements = container.select('[class*="odd"], [class*="price"], [data-odds]')
            if odds_elements:
                market_data = {
                    'market_id': f"market_{len(events)}",
                    'market_name': 'Match Winner',
                    'market_type': 'match_winner',
                    'odds': []
                }

                for odd_el in odds_elements[:3]:  # Get first 3 odds
                    odd_text = odd_el.get_text(strip=True)
                    if odd_text and odd_text.replace('.', '').isdigit():
                        market_data['odds'].append({
                            'outcome': odd_el.get('data-selection', 'Unknown'),
                            'decimal_odds': float(odd_text),
                            'american_odds': None,
                            'fractional_odds': None,
                        })

                if market_data['odds']:
                    event_data['markets'].append(market_data)

            # Only add if we have meaningful data
            if event_data['home_team']['name'] != 'Team 1' or event_data['markets']:
                events.append(event_data)

        except Exception as e:
            logger.debug(f"Error parsing event container: {e}")
            continue

    return events


def main():
    """Main function."""
    logger.info("\nStarting Real Bet365 Scraping (Undetected Mode)\n")

    events = scrape_bet365_live()

    if events:
        logger.success(f"\nSUCCESS! Scraped {len(events)} events from Bet365")
        logger.info("\nCheck these files:")
        logger.info("  - data/real_bet365_scrape.json")
        logger.info("  - data/real_bet365_scrape.csv")
        logger.info("  - data/bet365_page.html (for debugging)")
    else:
        logger.warning("\nNo events scraped")
        logger.info("\nOptions:")
        logger.info("1. Check data/bet365_page.html to see the page structure")
        logger.info("2. Update HTML selectors in this script")
        logger.info("3. Try using a VPN if Bet365 is geo-blocked")
        logger.info("4. Run demo server instead: python run_realtime_demo.py")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("\n\nScraping interrupted by user")
    except Exception as e:
        logger.error(f"\nFatal error: {e}")
        import traceback
        traceback.print_exc()

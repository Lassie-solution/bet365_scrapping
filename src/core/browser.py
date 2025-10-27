"""Browser automation with anti-detection measures."""

import asyncio
from typing import Optional, Dict, Any, List
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
import undetected_chromedriver as uc
from selenium import webdriver
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.support.ui import WebDriverWait
from src.config.settings import settings
from src.utils.logger import logger
from src.utils.helpers import UserAgentRotator


class PlaywrightBrowser:
    """Playwright-based browser with stealth mode."""

    def __init__(self):
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.ua_rotator = UserAgentRotator()

    async def initialize(self, headless: bool = True, proxy: Optional[str] = None):
        """Initialize browser."""
        logger.info("Initializing Playwright browser")

        self.playwright = await async_playwright().start()

        # Browser launch options
        launch_options = {
            "headless": headless,
            "args": [
                "--disable-blink-features=AutomationControlled",
                "--disable-dev-shm-usage",
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--disable-web-security",
                "--disable-features=IsolateOrigins,site-per-process",
                "--window-size=1920,1080",
            ]
        }

        if proxy:
            launch_options["proxy"] = {"server": proxy}

        self.browser = await self.playwright.chromium.launch(**launch_options)

        # Context options with anti-detection
        context_options = {
            "viewport": {"width": 1920, "height": 1080},
            "user_agent": self.ua_rotator.get_chrome(),
            "locale": "en-US",
            "timezone_id": "America/New_York",
            "permissions": ["geolocation"],
        }

        self.context = await self.browser.new_context(**context_options)

        # Add stealth scripts
        await self.context.add_init_script("""
            // Overwrite the `plugins` property to use a custom getter.
            Object.defineProperty(navigator, 'webdriver', {
                get: () => false,
            });

            // Overwrite the `plugins` property to use a custom getter.
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5],
            });

            // Overwrite the `languages` property to use a custom getter.
            Object.defineProperty(navigator, 'languages', {
                get: () => ['en-US', 'en'],
            });

            // Pass the Chrome Test.
            window.chrome = {
                runtime: {},
            };

            // Pass the Permissions Test.
            const originalQuery = window.navigator.permissions.query;
            window.navigator.permissions.query = (parameters) => (
                parameters.name === 'notifications' ?
                    Promise.resolve({ state: Notification.permission }) :
                    originalQuery(parameters)
            );
        """)

        self.page = await self.context.new_page()
        logger.success("Browser initialized successfully")

    async def goto(self, url: str, wait_until: str = "domcontentloaded") -> bool:
        """Navigate to URL."""
        try:
            logger.info(f"Navigating to {url}")
            response = await self.page.goto(url, wait_until=wait_until, timeout=60000)
            return response.ok
        except Exception as e:
            logger.error(f"Navigation failed: {str(e)}")
            return False

    async def execute_script(self, script: str) -> Any:
        """Execute JavaScript."""
        return await self.page.evaluate(script)

    async def extract_network_data(self) -> List[Dict[str, Any]]:
        """Extract data from network requests."""
        network_data = []

        async def handle_response(response):
            if "bet365" in response.url and response.status == 200:
                try:
                    data = await response.json()
                    network_data.append({
                        "url": response.url,
                        "data": data,
                        "headers": response.headers
                    })
                except Exception:
                    pass

        self.page.on("response", handle_response)
        return network_data

    async def wait_for_selector(self, selector: str, timeout: int = 30000):
        """Wait for element to appear."""
        try:
            await self.page.wait_for_selector(selector, timeout=timeout)
            return True
        except Exception as e:
            logger.warning(f"Selector not found: {selector} - {str(e)}")
            return False

    async def get_html(self) -> str:
        """Get page HTML."""
        return await self.page.content()

    async def screenshot(self, path: str):
        """Take screenshot."""
        await self.page.screenshot(path=path, full_page=True)

    async def close(self):
        """Close browser."""
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        logger.info("Browser closed")


class SeleniumBrowser:
    """Selenium-based browser with undetected-chromedriver."""

    def __init__(self):
        self.driver = None
        self.ua_rotator = UserAgentRotator()

    def initialize(self, headless: bool = True, proxy: Optional[str] = None):
        """Initialize browser."""
        logger.info("Initializing Selenium browser with undetected-chromedriver")

        options = uc.ChromeOptions()

        if headless:
            options.add_argument("--headless=new")

        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--no-sandbox")
        options.add_argument("--window-size=1920,1080")
        options.add_argument(f"user-agent={self.ua_rotator.get_chrome()}")

        if proxy:
            options.add_argument(f"--proxy-server={proxy}")

        self.driver = uc.Chrome(options=options, version_main=None)
        self.driver.set_page_load_timeout(60)

        # Inject anti-detection scripts
        self.driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": """
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => false,
                });
            """
        })

        logger.success("Selenium browser initialized")

    def goto(self, url: str) -> bool:
        """Navigate to URL."""
        try:
            logger.info(f"Navigating to {url}")
            self.driver.get(url)
            return True
        except Exception as e:
            logger.error(f"Navigation failed: {str(e)}")
            return False

    def execute_script(self, script: str) -> Any:
        """Execute JavaScript."""
        return self.driver.execute_script(script)

    def extract_local_storage(self) -> Dict[str, Any]:
        """Extract localStorage data."""
        return self.driver.execute_script("return window.localStorage;")

    def extract_session_storage(self) -> Dict[str, Any]:
        """Extract sessionStorage data."""
        return self.driver.execute_script("return window.sessionStorage;")

    def extract_cookies(self) -> List[Dict[str, Any]]:
        """Extract cookies."""
        return self.driver.get_cookies()

    def wait_for_element(self, by: str, value: str, timeout: int = 30):
        """Wait for element."""
        from selenium.webdriver.support import expected_conditions as EC
        try:
            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((by, value))
            )
            return True
        except Exception as e:
            logger.warning(f"Element not found: {value} - {str(e)}")
            return False

    def get_html(self) -> str:
        """Get page source."""
        return self.driver.page_source

    def screenshot(self, path: str):
        """Take screenshot."""
        self.driver.save_screenshot(path)

    def close(self):
        """Close browser."""
        if self.driver:
            self.driver.quit()
            logger.info("Browser closed")

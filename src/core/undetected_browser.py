"""Undetected Chrome browser for bypassing bot detection."""

import time
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from typing import Optional, Any, List, Dict
from src.utils.logger import logger


class UndetectedBrowser:
    """Browser using undetected-chromedriver to bypass Cloudflare and bot detection."""

    def __init__(self):
        """Initialize undetected browser."""
        self.driver: Optional[uc.Chrome] = None
        logger.info("UndetectedBrowser initialized")

    def initialize(self, headless: bool = False, proxy: Optional[str] = None):
        """
        Initialize the undetected Chrome browser.

        Args:
            headless: Whether to run in headless mode (not recommended for bot detection)
            proxy: Proxy server URL (optional)
        """
        logger.info("Starting undetected Chrome browser")

        options = uc.ChromeOptions()

        # Basic options for better stealth
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-web-security')
        options.add_argument('--disable-features=IsolateOrigins,site-per-process')

        # Set window size
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--start-maximized')

        # User agent (looks like real Chrome)
        options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')

        # Language and timezone
        options.add_argument('--lang=en-US,en;q=0.9')
        options.add_argument('--accept-lang=en-US,en;q=0.9')

        # Proxy configuration
        if proxy:
            options.add_argument(f'--proxy-server={proxy}')
            logger.info(f"Using proxy: {proxy}")

        # Headless mode (not recommended for bypassing detection)
        if headless:
            options.add_argument('--headless=new')
            logger.warning("Headless mode enabled - may be detected by anti-bot systems")

        try:
            # Create undetected Chrome instance
            self.driver = uc.Chrome(
                options=options,
                version_main=None,  # Auto-detect Chrome version
                use_subprocess=True,
                driver_executable_path=None,  # Auto-download driver
            )

            # Set page load timeout
            self.driver.set_page_load_timeout(60)

            # Execute CDP commands to make detection harder
            self.driver.execute_cdp_cmd('Network.setUserAgentOverride', {
                "userAgent": 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                "platform": "Windows",
                "acceptLanguage": "en-US,en;q=0.9"
            })

            # Hide webdriver property
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

            logger.success("Undetected Chrome browser started successfully")

        except Exception as e:
            logger.error(f"Failed to start undetected browser: {e}")
            raise

    def goto(self, url: str, wait_time: int = 5) -> bool:
        """
        Navigate to URL and wait for page load.

        Args:
            url: Target URL
            wait_time: Seconds to wait after navigation

        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info(f"Navigating to: {url}")
            self.driver.get(url)

            # Wait for page to load
            time.sleep(wait_time)

            # Check if Cloudflare challenge appeared
            page_source = self.driver.page_source.lower()
            if 'cloudflare' in page_source and 'checking your browser' in page_source:
                logger.warning("Cloudflare challenge detected - waiting for automatic bypass...")
                time.sleep(10)  # Wait for undetected-chromedriver to bypass

            logger.info(f"Successfully navigated to: {url}")
            return True

        except Exception as e:
            logger.error(f"Navigation failed: {e}")
            return False

    def execute_script(self, script: str) -> Any:
        """
        Execute JavaScript in the browser.

        Args:
            script: JavaScript code to execute

        Returns:
            Result of script execution
        """
        try:
            result = self.driver.execute_script(script)
            return result
        except Exception as e:
            logger.warning(f"Script execution failed: {e}")
            return None

    def get_html(self) -> str:
        """Get current page HTML."""
        return self.driver.page_source

    def get_current_url(self) -> str:
        """Get current page URL."""
        return self.driver.current_url

    def get_title(self) -> str:
        """Get current page title."""
        return self.driver.title

    def wait_for_element(self, selector: str, by: str = "css", timeout: int = 30) -> bool:
        """
        Wait for element to appear.

        Args:
            selector: Element selector
            by: Selector type ('css', 'xpath', 'id', 'class')
            timeout: Maximum wait time in seconds

        Returns:
            True if element found, False otherwise
        """
        try:
            by_method = {
                'css': By.CSS_SELECTOR,
                'xpath': By.XPATH,
                'id': By.ID,
                'class': By.CLASS_NAME,
            }.get(by, By.CSS_SELECTOR)

            WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located((by_method, selector))
            )
            logger.debug(f"Element found: {selector}")
            return True

        except Exception as e:
            logger.warning(f"Element not found: {selector} - {e}")
            return False

    def find_elements(self, selector: str, by: str = "css") -> List:
        """
        Find all elements matching selector.

        Args:
            selector: Element selector
            by: Selector type ('css', 'xpath', 'id', 'class')

        Returns:
            List of web elements
        """
        try:
            by_method = {
                'css': By.CSS_SELECTOR,
                'xpath': By.XPATH,
                'id': By.ID,
                'class': By.CLASS_NAME,
            }.get(by, By.CSS_SELECTOR)

            elements = self.driver.find_elements(by_method, selector)
            return elements

        except Exception as e:
            logger.warning(f"Error finding elements: {e}")
            return []

    def screenshot(self, filename: str):
        """Take screenshot of current page."""
        try:
            self.driver.save_screenshot(filename)
            logger.info(f"Screenshot saved: {filename}")
        except Exception as e:
            logger.error(f"Screenshot failed: {e}")

    def close(self):
        """Close the browser."""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("Browser closed")
            except Exception as e:
                logger.warning(f"Error closing browser: {e}")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()

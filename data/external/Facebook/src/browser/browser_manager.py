"""
Browser Manager - Playwright wrapper for persistent browser sessions.
Handles browser lifecycle, profile management, and page creation.
"""
import yaml
import logging
from pathlib import Path
from playwright.sync_api import sync_playwright, BrowserContext, Page

logger = logging.getLogger(__name__)


class BrowserManager:
    """Manages a persistent Chromium browser session via Playwright."""

    def __init__(self, config_path: Path = None, profile_name: str = "default"):
        if config_path is None:
            config_path = Path(__file__).parent.parent.parent / "config" / "settings.yaml"

        with open(config_path, "r", encoding="utf-8") as f:
            self.settings = yaml.safe_load(f)

        self.profile_dir = (
            Path(__file__).parent.parent.parent
            / "browser_profiles"
            / profile_name
        )
        self.profile_dir.mkdir(parents=True, exist_ok=True)

        self.playwright = None
        self.browser_context = None

    def start(self, headless: bool = None) -> BrowserContext:
        """Launch or reuse a persistent Chromium context."""
        if self.playwright is None:
            self.playwright = sync_playwright().start()

        browser_cfg = self.settings.get("browser", {})
        headless_mode = headless if headless is not None else browser_cfg.get("headless", False)
        vw = browser_cfg.get("viewport_width", 1280)
        vh = browser_cfg.get("viewport_height", 900)

        logger.info(f"Starting browser — profile: {self.profile_dir}, headless: {headless_mode}")
        self.browser_context = self.playwright.chromium.launch_persistent_context(
            user_data_dir=str(self.profile_dir),
            headless=headless_mode,
            viewport={"width": vw, "height": vh},
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
            ],
            ignore_default_args=["--enable-automation"],
            locale="id-ID",
            timezone_id="Asia/Jakarta",
        )
        return self.browser_context

    def get_page(self) -> Page:
        """Return the first open tab, or create a new one."""
        if not self.browser_context:
            self.start()
        pages = self.browser_context.pages
        if pages:
            return pages[0]
        return self.browser_context.new_page()

    def new_page(self) -> Page:
        """Always open a fresh tab."""
        if not self.browser_context:
            self.start()
        return self.browser_context.new_page()

    def close(self):
        """Tear down browser context and Playwright."""
        if self.browser_context:
            try:
                self.browser_context.close()
            except Exception:
                pass
            self.browser_context = None
        if self.playwright:
            try:
                self.playwright.stop()
            except Exception:
                pass
            self.playwright = None

    # ── context-manager support ──────────────────────────────
    def __enter__(self):
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

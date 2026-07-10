"""
Challenge / CAPTCHA detector.
Inspects the current page for login walls, CAPTCHAs, or rate-limit blocks.
"""
import logging
from playwright.sync_api import Page

logger = logging.getLogger(__name__)


def detect_challenge(page: Page) -> str | None:
    """Return the challenge type string if one is detected, else None."""
    url = page.url.lower()

    # Login redirect
    if "login" in url and "ads/library" not in url:
        return "login_challenge"

    try:
        html = page.content().lower()

        # CAPTCHA iframes
        if page.locator("iframe[src*='captcha']").count() > 0:
            return "captcha"
        if page.locator("iframe[src*='recaptcha']").count() > 0:
            return "captcha"

        # Explicit blocks
        for signal in [
            "access denied",
            "unusual traffic",
            "security checkpoint",
            "you're temporarily blocked",
            "rate limit",
            "try again later",
            "too many requests",
        ]:
            if signal in html:
                return "access_denied"

        # Facebook-specific: content not available
        if "content isn't available" in html or "this content isn" in html:
            return "content_unavailable"

    except Exception as e:
        logger.warning(f"Challenge detection error: {e}")

    return None


def save_screenshot_on_challenge(page: Page, output_dir, label: str = "challenge"):
    """Convenience helper – saves a screenshot when a challenge is detected."""
    from pathlib import Path
    out = Path(output_dir) / f"screenshot_{label}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(out), full_page=True)
    logger.info(f"Screenshot saved → {out}")
    return out

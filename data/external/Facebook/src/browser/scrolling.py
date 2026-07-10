"""
Scroll-and-discover engine.
Generic infinite-scroll handler that works with any page + item-extractor.
"""
import time
import random
import logging
from playwright.sync_api import Page

logger = logging.getLogger(__name__)


def scroll_and_discover(
    page: Page,
    config: dict,
    extract_items_func,
    scroll_target: str = None,
):
    """
    Scroll the page and accumulate unique items returned by *extract_items_func*.

    Parameters
    ----------
    page : Page
        Playwright page to scroll.
    config : dict
        Must contain scroll_pause_seconds_min/max, no_new_results_stop_cycles,
        maximum_scroll_cycles, maximum_records_per_query.
    extract_items_func : callable(page) -> list[dict]
        Returns a list of dicts, each with at least an 'ad_id' key.
    scroll_target : str | None
        Optional CSS selector of the scrollable container.
        When *None* the whole page is scrolled.

    Returns
    -------
    (all_items, exhaustion_confirmed, cycles)
    """
    min_pause = config.get("scroll_pause_seconds_min", 2)
    max_pause = config.get("scroll_pause_seconds_max", 4)
    stop_cycles = config.get("no_new_results_stop_cycles", 5)
    max_scrolls = config.get("maximum_scroll_cycles", 100)
    max_records = config.get("maximum_records_per_query", 500)

    all_items: dict = {}          # ad_id → record dict
    no_new_count = 0
    exhaustion_confirmed = False
    cycle = 0

    logger.info("Starting scroll-and-discover …")

    for cycle in range(max_scrolls):
        current_items = extract_items_func(page)
        new_count = 0
        for item in current_items:
            aid = item.get("ad_id")
            if aid and aid not in all_items:
                all_items[aid] = item
                new_count += 1

        if new_count == 0:
            no_new_count += 1
        else:
            no_new_count = 0

        logger.info(
            f"Cycle {cycle + 1}: +{new_count} new, {len(all_items)} total"
        )

        if len(all_items) >= max_records:
            logger.info(f"Reached max records ({max_records}). Stopping.")
            break
        if no_new_count >= stop_cycles:
            logger.info(f"No new results for {stop_cycles} cycles. Exhausted.")
            exhaustion_confirmed = True
            break

        # Scroll
        if scroll_target:
            page.evaluate(
                f'document.querySelector("{scroll_target}").scrollTop = '
                f'document.querySelector("{scroll_target}").scrollHeight'
            )
        else:
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")

        # Wait for content to load
        time.sleep(random.uniform(min_pause, max_pause))

        # Also try clicking "See more" or "Load more" buttons if present
        try:
            load_more = page.locator("button:has-text('See More'), button:has-text('See more results'), button:has-text('Lihat lebih'), a:has-text('See More')")
            if load_more.count() > 0:
                load_more.first.click()
                time.sleep(random.uniform(1, 2))
        except Exception:
            pass

    return list(all_items.values()), exhaustion_confirmed, cycle + 1

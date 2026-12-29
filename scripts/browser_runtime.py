"""Launch a clean browser context. No persistent profile or logged-in tabs."""
import os
from contextlib import contextmanager

from playwright.sync_api import sync_playwright


def launch(p):
    channel = os.environ.get("SOLVED_EXILE_BROWSER", "chrome")
    # Avoid a stalled multiplexed connection blocking the entire warm-up.
    args = ["--disable-http2", "--disable-quic"]
    if channel == "chromium":
        return p.chromium.launch(headless=True, args=args)
    if channel not in ("chrome", "msedge"):
        raise ValueError("Use chrome, msedge or chromium")
    return p.chromium.launch(channel=channel, headless=True, args=args)


@contextmanager
def session():
    with sync_playwright() as p:
        browser = launch(p)
        try:
            ctx = browser.new_context(
                locale="en-US", viewport={"width": 1600, "height": 950},
                service_workers="block", extra_http_headers={"DNT": "1"},
                accept_downloads=False,
            )
            try:
                ctx.route_web_socket("**/*", lambda ws: ws.close())
                page = ctx.new_page()
                page.set_default_timeout(33000)
                yield ctx, page
            finally:
                ctx.close()
        finally:
            browser.close()

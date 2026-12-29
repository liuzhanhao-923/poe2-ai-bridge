"""Warm with one synthetic build. Serve public assets from memory after going offline."""
from urllib.parse import urlsplit

from browser_runtime import session
from engine import ORIGIN, activate, check_origin, read_parts, submit


def public_asset(url):
    u = urlsplit(url)
    return (
        u.scheme == "https" and u.netloc == "app.solvedexile.com"
        and not u.query and not u.fragment
        and (u.path.startswith(("/_next/static/catalog/", "/_next/static/tree/"))
             or "/telos-calcs." in u.path)
    )


def compare(builds, skill, details=False):
    with session() as (ctx, page):
        assets = {}

        def warmup_only(route):
            url = urlsplit(route.request.url)
            if (route.request.method == "GET" and url.scheme == "https"
                    and url.netloc == "app.solvedexile.com"):
                route.continue_()
            else:
                route.abort()

        ctx.route("**/*", warmup_only)
        def observe(response):
            if response.status == 200 and public_asset(response.url):
                assets[response.url] = response

        ctx.on("response", observe)
        activate(page)
        panel = submit(page)
        read_parts(page, panel, "Frost Wall")
        ctx.remove_listener("response", observe)
        # Finish every network operation before the first user import. No assets
        # are written to disk, no path from a user-provided build is fetched.
        cached = {}
        for url, response in assets.items():
            try:
                body = response.body()
            except Exception:
                r = ctx.request.get(url, timeout=20000, max_redirects=0)
                if r.status != 200:
                    raise ValueError("Could not cache a public app asset.")
                body = r.body()
            cached[url] = (response.headers.get("content-type", "application/octet-stream"), body)

        def intercept(route):
            req = route.request
            if req.method == "GET" and req.url in cached:
                typ, body = cached[req.url]
                route.fulfill(status=200, content_type=typ, body=body)
            else:
                route.abort()

        ctx.set_offline(True)
        ctx.route("**/*", intercept)
        ctx.unroute("**/*", warmup_only)
        page.set_default_timeout(12000)
        out = []
        for root in builds:
            check_origin(page)
            if page.evaluate("navigator.onLine") or not page.url.startswith(ORIGIN + "/poe2"):
                raise ValueError("Could not verify offline PoE2 workspace.")
            page.get_by_role("banner").first.get_by_role("button", name="Builds").first.click()
            page.get_by_role("button", name="Import", exact=True).click()
            if not page.get_by_role("textbox", name="PoB import code").is_visible():
                page.get_by_role("tab", name="Code or link", exact=True).click()
            panel = submit(page, root)
            out.append(read_parts(page, panel, skill, details=details))
        return {"mode": "official web app, online warmup with synthetic build, offline imports",
                "builds": out}

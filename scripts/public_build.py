"""Opt-in by explicit URL only. No browser session, redirects or third-party proxies."""
import http.client
import json
import re
import time

POBB = re.compile(r"https://pobb\.in/([A-Za-z0-9_-]{1,64})(?:/raw)?/?")
SLUG = r"[A-Za-z0-9_-]{1,100}"
SHARE = re.compile(rf"https://app\.solvedexile\.com/(b/{SLUG}|u/{SLUG}/{SLUG})/?")
FRAGMENT = re.compile(rf"https://app\.solvedexile\.com/poe2/?#b=({SLUG})")
SE_HELP = "Open Share in Solved Exile and use Copy build code or More export options > Download .xml."


def is_url(value):
    return isinstance(value, str) and value.lstrip("\ufeff \r\n\t").lower().startswith(("http:", "https:"))


def target(url):
    if not isinstance(url, str) or len(url) > 512:
        raise ValueError("Invalid public build URL.")
    # Construct the destination anew. Never use a user-provided hostname.
    m = POBB.fullmatch(url)
    if m:
        return "pobb.in", "/" + m[1] + "/raw"
    m = SHARE.fullmatch(url)
    if m:
        return "app.solvedexile.com", "/" + m[1]
    m = FRAGMENT.fullmatch(url)
    if m:
        return "app.solvedexile.com", "/b/" + m[1]
    raise ValueError("Unsupported URL. Use https://pobb.in/ID without query parameters, "
                     "a supported public Solved Exile share or a full PoE2 code/XML.")


def _download(host, path):
    html = host == "app.solvedexile.com"
    limit = 4_000_000 if html else 259_999
    conn = http.client.HTTPSConnection(host, timeout=12)
    end = time.monotonic() + 25
    try:
        conn.request("GET", path, headers={
            "Accept": "text/html" if html else "text/plain",
            "Accept-Encoding": "identity",
            "User-Agent": "PoE2-AI-Bridge/1.1",
        })
        with conn.getresponse() as response:
            if response.status != 200:
                raise ValueError(f"Public build unavailable (HTTP {response.status}). No redirects or login.")
            if response.getheader("Content-Encoding", "identity").lower() != "identity":
                raise ValueError("Unexpected HTTP content encoding.")
            if response.length is not None and response.length > limit:
                raise ValueError("Oversized public build response.")
            data = bytearray()
            while True:
                if time.monotonic() > end:
                    raise ValueError("Public build timed out.")
                block = response.read1(min(65536, limit + 1 - len(data)))
                if not block:
                    break
                data.extend(block)
                if len(data) > limit:
                    raise ValueError("Oversized public build response.")
            return data.decode("utf-8-sig").strip()
    except (OSError, http.client.HTTPException, UnicodeError):
        raise ValueError("Public build request failed. Use a local export instead.") from None
    finally:
        conn.close()


def _embedded_export(html):
    # Do not execute page scripts, follow instructions in HTML, or infer gear
    # from a summary. Accept only a complete export in a page's shared object.
    marker = re.search(r"window\.__SE_SHARED_BUILD__\s*=\s*", html)
    if marker:
        try:
            data, _ = json.JSONDecoder().raw_decode(html, marker.end())
        except (ValueError, RecursionError):
            data = None
        if isinstance(data, dict):
            candidates = {data.get(field).strip() for field in
                          ("buildCode", "pobCode", "code", "xml", "build_code", "pob_code")
                          if isinstance(data.get(field), str) and data[field].strip()}
            if len(candidates) == 1:
                return candidates.pop()
    raise ValueError("No unambiguous embedded export. " + SE_HELP)


def read_public(url):
    host, path = target(url)
    try:
        text = _download(host, path)
    except ValueError as exc:
        if host == "app.solvedexile.com":
            raise ValueError(str(exc) + " " + SE_HELP) from None
        raise
    if host == "app.solvedexile.com":
        text = _embedded_export(text)
    if not (7 < len(text) < 260000) or is_url(text) or text.startswith(("demo-", "{")):
        raise ValueError("Expected one full PoE2 export. " + SE_HELP)
    return text

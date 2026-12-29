"""Read Solved Exile's visible English Calcs panel without using private APIs."""
import re
from urllib.parse import urlsplit

from samples import encode, sample

ORIGIN = "https://app.solvedexile.com"


def check_origin(page):
    url = urlsplit(page.url)
    if url.scheme != "https" or url.netloc != "app.solvedexile.com":
        raise ValueError("Unexpected origin. Stopping before importing any data.")


def activate(page):
    page.goto(ORIGIN + "/", wait_until="domcontentloaded")
    check_origin(page)
    link = page.get_by_role("link", name="Path of Exile 2", exact=True)
    radio = page.get_by_role("radio", name="Path of Exile 2", exact=True)
    link.or_(radio).first.click()
    page.get_by_role("button", name="Paste a build code", exact=True).click()


def settle(page, panel):
    panel.get_by_role("combobox", name="Skill", exact=True).first.wait_for(timeout=16000)
    page.wait_for_timeout(1100)
    page.get_by_role("status", name="Recalculating build").first.wait_for(
        state="hidden", timeout=14000
    )
    panel.get_by_text("Skill Average Hit", exact=True).first.wait_for(timeout=12000)


def submit(page, root=None):
    check_origin(page)
    if root is None:
        root = sample()  # Only the built-in synthetic warm-up may run online.
    elif page.evaluate("navigator.onLine"):
        raise ValueError("Offline guard failed before import.")
    page.get_by_role("textbox", name="PoB import code").fill(encode(root))
    page.get_by_role("button", name="Import as new build", exact=True).click()
    page.wait_for_timeout(700)
    discard = page.get_by_role("button", name="Discard", exact=True)
    if discard.is_visible():
        discard.click()
    page.get_by_role("dialog", name="Builds").wait_for(state="hidden", timeout=15000)
    level = int(root.find("Build").get("level"))
    page.get_by_role("banner").first.get_by_text(
        re.compile(r"Lv\s*" + str(level) + r"\b")
    ).first.wait_for(timeout=15000)
    page.get_by_role("tab", name="Calcs", exact=True).click()
    panel = page.get_by_role("tabpanel", name="Calcs")
    settle(page, panel)
    return panel


def read_parts(page, panel, skill, part="", details=False):
    select = panel.get_by_role("combobox", name="Skill", exact=True).first
    if skill and select.inner_text().strip() != skill:
        select.click()
        option = page.get_by_role("option", name=skill, exact=True)
        option.first.wait_for(state="visible")
        if option.count() != 1:
            raise ValueError("The requested skill is not unique.")
        option.click()
        settle(page, panel)
    chosen = select.inner_text().strip()
    if not chosen or (skill and chosen != skill):
        raise ValueError("Requested skill not selected in Calcs.")
    side = page.get_by_role("complementary", name="Build statistics")
    parts = [part] if part or chosen != "Frost Wall" else ["Frost Wall", "Lightning-Infused"]
    result = {"skill": chosen, "parts": {}}
    for name in parts:
        if name:
            radio = panel.get_by_role("radio", name=name, exact=True)
            if radio.get_attribute("aria-checked") != "true":
                radio.click()
                settle(page, panel)
            if radio.get_attribute("aria-checked") != "true":
                raise ValueError("Could not verify selected skill part.")
        sidebar = side.inner_text()
        parsed = extract(panel.inner_text(), sidebar)
        if not parsed["summary"].get("Skill Average Hit"):
            raise ValueError("Missing average hit.")
        result["parts"][name or "selected"] = parsed if details else parsed["summary"]
    result["warnings"] = [
        line.strip() for line in sidebar.splitlines()
        if any(w in line.lower() for w in ("quest choices", "negative", "not met"))
    ]
    return result


def extract(lines, sidebar):
    # Transient deltas briefly appear before the actual value. Some repeated
    # labels also appear in modifier tables, so require matching units.
    def clean(text):
        return [
            s.strip() for s in text.splitlines()
            if s.strip() and not re.match(r"^(?:[\u25b2\u25bc]|\([+\u2212-]?[\d,.]+%\)$)", s.strip())
        ]

    rows = clean(lines)
    number = r"-?\d[\d,]*(?:\.\d+)?"
    interval = number + r"[\u2013-]" + number
    stats = {}
    units = {
        "Skill Average Hit": number, "Skill DPS": number, "Gem Level": number,
        "Mana Cost": number, "Source Cold": interval,
        "Crit Chance": number + "%", "Chance to Shock": number + "%",
        "Flammability Buildup": number + "%", "Freeze Buildup": number + "%",
        "Radius": number + "m", "Secondary Radius": number + "m",
        "Ignite Duration": number + "s", "Skill Cooldown": number + "s",
        "Energy per Shock": number, "Energy per Ignite": number,
        "Energy per Freeze": number, "Energy Required": number,
        "Freeze Consumptions": number,
    }
    for label, value in zip(rows, rows[1:]):
        if label in units and re.fullmatch(units[label], value):
            stats.setdefault(label, value)
    starts = [j + 1 for j, s in enumerate(rows) if s == "Skill Hit Damage"]
    if starts:
        values = ([rows[j] for j in starts if j < len(rows)] if len(starts) > 1
                  else rows[starts[0]:starts[0] + 6])
        if len(values) == 6 and all(re.fullmatch(interval, v) for v in values):
            types = ["total", "physical", "lightning", "cold", "fire", "chaos"]
            stats["hit_by_type"] = dict(zip(types, values))
    info = clean(sidebar)
    res = {}
    for label, value in zip(info, info[1:]):
        if label in ("Life", "Mana", "Spirit", "Mana regen", "Energy shield"):
            if re.fullmatch(number, value):
                res.setdefault(label, value)
    stats["resources"] = res
    return {"summary": stats, "calcs": lines[:4200], "truncated": len(lines) > 4200}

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
    page.goto(ORIGIN + "/poe2", wait_until="commit", timeout=90000)
    check_origin(page)
    page.get_by_role("button", name="Paste a build code", exact=True).click(timeout=150000)


def settle(page, panel):
    panel.get_by_role("combobox", name="Skill", exact=True).first.wait_for(timeout=16000)
    page.wait_for_timeout(1100)
    page.get_by_role("status", name="Recalculating build").first.wait_for(
        state="hidden", timeout=14000
    )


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


def skill_label(text):
    # Weapon set and equipment source appear on separate lines in full builds.
    return next((line.strip() for line in text.splitlines() if line.strip()), "")


def read_parts(page, panel, skill, part="", details=False):
    select = panel.get_by_role("combobox", name="Skill", exact=True).first
    if skill and skill_label(select.inner_text()) != skill:
        select.click()
        options = page.get_by_role("option", name=re.compile("^" + re.escape(skill) + r"(?:\s|$)"))
        options.first.wait_for(state="visible")
        matches = [i for i, text in enumerate(options.all_inner_texts()) if skill_label(text) == skill]
        if len(matches) != 1:
            raise ValueError("No unique matching skill in Calcs.")
        options.nth(matches[0]).click()
        settle(page, panel)
    chosen = skill_label(select.inner_text())
    if not chosen or (skill and chosen != skill):
        raise ValueError("Requested skill not selected in Calcs.")
    side = page.get_by_role("complementary", name="Build statistics")
    phases = {"Frost Wall": ["Frost Wall", "Lightning-Infused"],
              "Ice Nova": ["Ice Nova", "Cold-Infused"]}
    parts = [part] if part else phases.get(chosen, [""])
    result = {"skill": chosen, "parts": {}}
    for name in parts:
        if name:
            radio = panel.get_by_role("radio", name=name, exact=True)
            if radio.get_attribute("aria-checked") != "true":
                radio.click()
                settle(page, panel)
            if radio.get_attribute("aria-checked") != "true":
                raise ValueError("Could not verify selected skill part.")
        # The first group on import may be a trigger/buff with no hit value.
        # Wait for hit data only after selecting the requested skill and part.
        panel.get_by_text("Skill Average Hit", exact=True).first.wait_for(timeout=12000)
        if skill_label(select.inner_text()) != chosen:
            raise ValueError("Calcs changed the selected skill during evaluation.")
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
    number = r"[−-]?\d[\d,]*(?:\.\d+)?"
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
        "Mana per second": number, "Time to Freeze": number + "s",
        "Attack/cast rate": number + "/s", "Ignite DPS": number,
        "Recharge Rate": number, "Recharge Delay": number + "s",
        "Recharge Time": number + "s", "Effective Hit Pool": number,
        "Hits before death": number, "Time before death": number + "s",
        **{kind + " Resist": number + r"%(?:\s*\([+−-]?[\d,.]+%\))?"
           for kind in ("Fire", "Cold", "Lightning", "Chaos")},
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
    # Keep the five columns tied to the actual table header, not to the
    # sidebar's different ordering. Fail closed on partial tables.
    columns = ["Physical", "Lightning", "Cold", "Fire", "Chaos"]
    for label in ("Maximum Hit Taken", "Effective DoT Pool"):
        for j, row in enumerate(rows):
            if row != label:
                continue
            values = rows[j+1:j+6]
            if len(values) != 5 or not all(re.fullmatch(number, v) for v in values):
                continue
            for k in range(j-5, max(-1, j-32), -1):
                header = rows[k:k+5]
                if sorted(header) == sorted(columns):
                    stats[label] = dict(zip(map(str.lower, header), values))
                    break
    info = clean(sidebar)
    res = {}
    for label, value in zip(info, info[1:]):
        if label in ("Life", "Mana", "Spirit", "Mana regen", "Energy shield"):
            if re.fullmatch(number, value):
                res.setdefault(label, value)
    stats["resources"] = res
    return {"summary": stats, "calcs": lines, "truncated": False}

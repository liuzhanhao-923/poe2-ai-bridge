"""Offline structural summary of a PoE2 in-game planner .build export."""
import json
import re


def _text(value, cap):
    if not isinstance(value, str) or len(value) > cap:
        raise ValueError("Invalid or oversized planner text field")
    try:
        value.encode("utf-8")
    except UnicodeError:
        raise ValueError("Invalid planner text encoding") from None
    return value.strip()


def _identifier(row, key):
    value = _text(row.get(key), 512)
    if not value or not value.isprintable():
        raise ValueError("Missing or invalid planner identifier")
    return value


def _description(row):
    value = _text(row.get("additional_text", ""), 16384)
    # Strip the game's formatting, without interpreting arbitrary markup.
    value = re.sub(r"<(?:rgb\([0-9, ]{1,32}\)|b)>\{", "", value).replace("}", "")
    ignored = ("account:", "account name:", "unique id:", "note:", "notes:", "source:")
    return "\n".join(line.strip() for line in value.splitlines()
                     if line.strip() and not line.strip().lower().startswith(ignored))


def _number(row, key):
    value = row.get(key)
    if value is not None and (type(value) is not int or value < 0):
        raise ValueError("Invalid planner slot or weapon set")
    return value


def read_planner(text: str) -> dict:
    """Read only exported fields. Never infer missing gems, stats, or combat state."""
    if not isinstance(text, str) or not 0 < len(text) < 260000:
        raise ValueError("Empty or oversized planner export")
    try:
        data = json.loads(text.strip().lstrip("\ufeff"))
    except (ValueError, RecursionError):
        raise ValueError("Invalid planner JSON") from None
    if not isinstance(data, dict):
        raise ValueError("Expected a PoE2 planner object")
    for key, limit in (("passives", 512), ("skills", 256), ("inventory_slots", 256)):
        rows = data.get(key)
        if (not isinstance(rows, list) or len(rows) > limit
                or not all(isinstance(row, dict) for row in rows)):
            raise ValueError("Missing, invalid or oversized planner list: " + key)
    return {
        "format": "PoE2 .build",
        "can_compare": False,
        "scope": "Structure only. For Calcs use Share > Copy build code or Download .xml.",
        "ascendancy": _text(data.get("ascendancy", ""), 128),
        "passives": [{"id": _identifier(p, "id"), "weapon_set": _number(p, "weapon_set")}
                     for p in data["passives"]],
        "skills": [{"id": _identifier(s, "id"), "additional_text": _description(s)}
                   for s in data["skills"]],
        "inventory_slots": [
            {"inventory_id": _identifier(i, "inventory_id"), "slot_x": _number(i, "slot_x"),
             "additional_text": _description(i)} for i in data["inventory_slots"]
        ],
    }

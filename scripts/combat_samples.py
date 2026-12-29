"""Synthetic panel checks. No character files, accounts or public links required."""
import argparse
import json
from xml.etree import ElementTree as ET

from samples import sample


SKILLS = {
    "spell": "Frost Wall",
    "bow": "Lightning Arrow",
    "melee": "Boneshatter",
    "dual": "Boneshatter",
    "dot": "Contagion",
}


def combat_sample(kind):
    """Return an independent artificial XML root for one combat example."""
    name = SKILLS[kind]
    root = sample()
    if kind == "spell":
        return root
    variant = name.replace(" ", "")
    gem = root.find("Skills/SkillSet/Skill/Gem")
    gem.attrib.update(nameSpec=name, level="17" if kind == "dot" else "3", variantId=variant,
                      skillId=variant + "Player",
                      gemId="Metadata/Items/Gems/SkillGem" + variant)
    if kind == "dot":
        return root
    items = root.find("Items")
    slots = items.find("ItemSet")
    # Low-level weapons keep the tests independent of endgame gear requirements.
    # Distinct base damage makes it possible to distinguish the two hands.
    items.find("Item[@id='1']").text += "+35 to Dexterity\n"
    weapons = ["Crude Bow" if kind == "bow" else "Wooden Club"]
    if kind == "dual":
        weapons.append("Smithing Hammer")
    for index, base in enumerate(weapons, 1):
        item_id = str(5 + index)
        item = ET.Element("Item", id=item_id)
        item.text = f"\nRarity: NORMAL\n{base}\nItem Level: 10\nImplicits: 0\n"
        items.insert(0, item)
        ET.SubElement(slots, "Slot", name=f"Weapon {index}", itemId=item_id)
    return root


def check_result(kind, result):
    """Verify real panel labels and phases without pinning patch-specific damage."""
    build, = result["builds"]
    parts = build["parts"]
    expected = {
        "spell": {"Frost Wall", "Lightning-Infused"},
        "bow": {"Projectile", "Beam"},
        "melee": {"Initial Strike", "Shockwave"},
        "dual": {"Initial Strike", "Shockwave"},
    }
    if build["skill"] != SKILLS[kind] or not parts:
        raise ValueError(f"{kind}: missing or incorrect skill")
    if kind in expected and set(parts) != expected[kind]:
        raise ValueError(f"{kind}: unexpected phases {list(parts)}")
    required = {
        "spell": ["Skill Average Hit", "hit_by_type"],
        "dot": ["Skill DoT DPS"],
    }.get(kind, ["MH Average Hit", "Average Damage", "MH Chance to Hit", "mh_hit_by_type"])
    if kind == "dual":
        required += ["OH Average Hit", "OH Chance to Hit", "oh_hit_by_type"]
    for phase, values in parts.items():
        data = values.get("summary", values)
        missing = [field for field in required if not data.get(field)]
        if missing:
            raise ValueError(f"{kind}/{phase}: missing {missing}")
        if kind == "dual" and data["mh_hit_by_type"] == data["oh_hit_by_type"]:
            raise ValueError(f"{phase}: expected distinct weapon damage")
        if kind == "dot" and float(data["Skill DoT DPS"].replace(",", "")) <= 0:
            raise ValueError("Contagion: expected positive DoT DPS")


if __name__ == "__main__":
    from isolated import compare

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=SKILLS)
    parser.add_argument("--details", action="store_true")
    parser.add_argument("--check", action="store_true", help="Fail on missing expected stats or phases")
    args = parser.parse_args()
    result = compare([combat_sample(args.kind)], SKILLS[args.kind], details=args.details)
    if args.check:
        check_result(args.kind, result)
    print(json.dumps(result, indent=2))

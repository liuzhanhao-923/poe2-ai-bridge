import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from planner import read_planner


def example():
    return {
        "name": "private-demo",
        "ascendancy": "Sorceress1",
        "passives": [{"id": "witch595", "weapon_set": 0}],
        "skills": [{"id": "Metadata/Items/Gems/SkillGemFrostWall",
                    "additional_text": "Level 17", "note": "private-demo"}],
        "inventory_slots": [{"inventory_id": "Ring1", "slot_x": 0,
                             "additional_text": "<rgb(255, 255, 119)>{<b>{Sage Circle\nPrismatic Ring}}"
                             "\n\n<rgb(136, 136, 255)>{+80 to maximum Mana}\nNote: private-demo"}],
    }


class PlannerTest(unittest.TestCase):
    def test_bom_and_fields(self):
        source = example()
        result = read_planner("\ufeff" + json.dumps(source))
        self.assertEqual(result["ascendancy"], "Sorceress1")
        self.assertEqual(result["passives"], source["passives"])
        self.assertEqual(result["skills"][0]["additional_text"], "Level 17")
        self.assertEqual(result["inventory_slots"][0], {
            "inventory_id": "Ring1", "slot_x": 0,
            "additional_text": "Sage Circle\nPrismatic Ring\n+80 to maximum Mana"})
        self.assertNotIn("private-demo", json.dumps(result))
        self.assertFalse(result["can_compare"])

    def test_missing_values_not_fabricated(self):
        source = example()
        del source["passives"][0]["weapon_set"]
        source["skills"] = []
        result = read_planner(json.dumps(source))
        self.assertIsNone(result["passives"][0]["weapon_set"])
        self.assertEqual(result["skills"], [])

    def test_wrong_structure(self):
        for text in ("", "null", "[]", "{}", "{" * 1000, "[" * 5000 + "]" * 5000,
                     "https://example.invalid", "<PathOfBuilding2/>"):
            with self.subTest(text=text[:20]), self.assertRaises(ValueError):
                read_planner(text)
        for bad in (["node"], [{"id": ""}], [{"id": "id", "weapon_set": True}],
                    [{"id": "id", "weapon_set": -1}], [{"id": "id"}] * 513):
            with self.assertRaises(ValueError):
                read_planner(json.dumps(dict(example(), passives=bad)))

    def test_size_limits(self):
        with self.assertRaises(ValueError):
            read_planner(json.dumps(example()) + " " * 260000)
        source = example()
        source["inventory_slots"][0]["additional_text"] = "A" * 16385
        with self.assertRaises(ValueError):
            read_planner(json.dumps(source))


if __name__ == "__main__":
    unittest.main()

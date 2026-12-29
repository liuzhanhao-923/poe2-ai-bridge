"""Synthetic panel and skill groups. No external services."""
import sys
import unittest
from pathlib import Path
from xml.etree.ElementTree import SubElement

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from server import prepare, groups, sample
from engine import extract


class CalcsTests(unittest.TestCase):
    def test_dual(self):
        data = ("MH Average Hit\n1.7\nOH Average Hit\n4.7\nAverage Damage\n2.6\n"
                "MH Chance to Hit\n82%\nOH Att. per second\n0.87\nAttacks per second\n0.87\n"
                "OH Hit Damage\n3–6\n1–2\n0–0\n2–4\n0–0\n0–0\n")
        s = extract(data, "")["summary"]
        self.assertEqual(s["MH Average Hit"],"1.7")
        self.assertEqual(s["OH Average Hit"],"4.7")
        self.assertEqual(s["Average Damage"],"2.6")
        self.assertEqual(s["MH Chance to Hit"],"82%")
        self.assertEqual(s["OH Att. per second"],"0.87")
        self.assertEqual(s["oh_hit_by_type"]["cold"],"2–4")
        self.assertNotIn("Skill Average Hit",s)

    def test_pure_dot(self):
        s = extract("Skill DoT DPS\n60.1\nSkill Duration\n5.016s","")["summary"]
        self.assertEqual(s["Skill DoT DPS"],"60.1")
        self.assertNotIn("Skill Average Hit",s)

    def test_linked_spell(self):
        root = sample()
        group = groups(root)[0]
        SubElement(group, "Gem", nameSpec="Comet")
        self.assertEqual(prepare(root, "Comet").find("Build").get("mainSocketGroup"), "1")
        SubElement(group, "Gem", nameSpec="Comet")
        with self.assertRaises(ValueError):
            prepare(root, "Comet")

    def test_full_panel(self):
        header = "Physical\nLightning\nCold\nFire\nChaos\n"
        data = ("Mana per second\n122.2\nTime to Freeze\n▼ 1\n(-50%)\n1s\n"
                + "data\n"*1400 + "Cold Resist\n75% (+10%)\nEffective Hit Pool\n1,234\n"
                + header + "Maximum Hit Taken\n1\n2\n3\n4\n5\n"
                + header + "Effective DoT Pool\n6\n7\n8\n9\n10")
        result = extract(data, "")
        self.assertEqual(result["calcs"], data)
        self.assertFalse(result["truncated"])
        s = result["summary"]
        self.assertEqual(s["Mana per second"], "122.2")
        self.assertEqual(s["Time to Freeze"], "1s")
        self.assertEqual(s["Cold Resist"], "75% (+10%)")
        self.assertEqual(s["Effective Hit Pool"], "1,234")
        self.assertEqual(s["Maximum Hit Taken"]["lightning"], "2")
        self.assertEqual(s["Effective DoT Pool"]["chaos"], "10")
        self.assertNotIn("Effective DoT Pool", extract(data[:-2], "")["summary"])

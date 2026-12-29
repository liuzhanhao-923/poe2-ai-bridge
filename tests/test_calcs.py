"""Synthetic panel and skill groups. No external services."""
import sys
import unittest
from pathlib import Path
from xml.etree.ElementTree import SubElement

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from server import prepare, groups, sample
from engine import extract


class CalcsTests(unittest.TestCase):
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

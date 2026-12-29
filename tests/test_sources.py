"""Offline only. No real build identifiers, credentials or network."""
import asyncio
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import public_build as public
import server
from samples import sample, encode
from engine import skill_label


class Response(io.BytesIO):
    status = 200
    length = None

    def getheader(self, name, default):
        return default


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.url = "https://pobb.in/Test_123-a"
        self.code = encode(sample())
        self.xml = ET.tostring(sample(), encoding="unicode")

    @patch("public_build.http.client.HTTPSConnection")
    def test_fetch(self, connect):
        for tail in ("", "/", "/raw"):
            connect.return_value.getresponse.return_value = Response(self.code.encode())
            self.assertEqual(server.inspect_pob2(self.url+tail), server.inspect_pob2("demo-rare"))
            connect.assert_called_with("pobb.in", timeout=12)
            method, path = connect.return_value.request.call_args.args
            self.assertEqual((method, path), ("GET", "/Test_123-a/raw"))
            self.assertEqual(set(connect.return_value.request.call_args.kwargs["headers"]),
                             {"Accept", "Accept-Encoding", "User-Agent"})

    @patch("public_build.http.client.HTTPSConnection")
    def test_offline(self, connect):
        self.assertEqual(server.build_audit(self.code, self.xml)["changes"], {})
        self.assertEqual(server.inspect_pob2(self.code)["build"]["level"], "70")
        connect.assert_not_called()

    @patch("public_build.http.client.HTTPSConnection")
    def test_reject_unlisted(self, connect):
        for url in ("http://pobb.in/Test", "https://pobb.in.e.invalid/ID",
                    "https://pobb.in@invalid.test/ID", "https://pobb.in/../secret",
                    "https://pobb.in/Test?token=x", "https://pobb.in/id%2Fbad",
                    "https://pobb.in/ID\r\nHost: x", "https://pobb.in:443/ID",
                    "https://app.solvedexile.com/account/settings",
                    "https://poe.ninja/poe2/builds/demo/character/x/y"):
            with self.assertRaises(ValueError):
                server.inspect_pob2(url)
        connect.assert_not_called()

    @patch("public_build.http.client.HTTPSConnection")
    def test_no_follow_or_oversize(self, connect):
        for status, data in [(302,self.code), (401,self.code), (429,self.code),
                             (200,"x"*260000), (200,self.url), (200,"demo-rare"),
                             (200,"<PathOfBuilding><Build/></PathOfBuilding>")]:
            res = Response(data.encode())
            res.status = status
            connect.return_value.getresponse.return_value = res
            connect.reset_mock()
            with self.assertRaises(ValueError):
                server.inspect_pob2(self.url)
            self.assertEqual(connect.call_count,1)
            connect.return_value.close.assert_called_once()

    @patch("public_build._download")
    def test_synthetic_shared_page(self, fetch):
        prefix = "<script>window.__SE_SHARED_BUILD__ = "
        for suffix, path in (("/b/abc","/b/abc"), ("/poe2#b=abc","/b/abc"),
                             ("/u/example/abc","/u/example/abc")):
            fetch.return_value = prefix + json.dumps({"code": self.code}) + ";</script>"
            self.assertEqual(server.build_audit("https://app.solvedexile.com"+suffix, self.xml)["changes"],{})
            fetch.assert_called_with("app.solvedexile.com",path)
        for data in ({"summary":{"code":self.code}}, {"code":self.url}, {"pobCode":self.code,"xml":self.xml}):
            fetch.return_value = prefix + json.dumps(data)
            with self.assertRaises(ValueError):
                server.inspect_pob2("https://app.solvedexile.com/b/abc")

    @patch("isolated.compare")
    @patch("public_build._download")
    def test_once_and_fail_closed(self, fetch, compare):
        fetch.return_value=self.code
        compare.return_value={"ok": True}
        with patch.object(server,"last",0):
            result=asyncio.run(server.local_compare(self.url, swap_ring="Ring 1"))
        self.assertEqual(result,{"ok":True})
        self.assertEqual(fetch.call_count,1)
        self.assertEqual(len(compare.call_args.args[0]),2)
        compare.reset_mock()
        fetch.side_effect=ValueError("unavailable")
        with patch.object(server,"last",0):
            self.assertIn("error",asyncio.run(server.local_compare(self.url)))
        compare.assert_not_called()

    def test_planner_not_for_calcs(self):
        text=json.dumps({"ascendancy":"Sorceress1","passives":[],"skills":[],"inventory_slots":[]})
        self.assertFalse(server.inspect_pob2(text)["can_compare"])
        with self.assertRaisesRegex(ValueError, "inspect-only"):
            server.build_audit(text)

    def test_skill_labels(self):
        self.assertEqual(skill_label("Ice Nova\nI\nGroup 3"), "Ice Nova")
        self.assertEqual(skill_label("Unleash\nI\nEquipped item"), "Unleash")
        self.assertNotEqual(skill_label("Ice Nova of Frostbolts\nI"), "Ice Nova")

    @patch("public_build.http.client.HTTPSConnection")
    def test_reject_malformed_and_embedded_urls(self, connect):
        for text in ("<PathOfBuilding2>", "AAAAAAAAAAAA", "not an export!"):
            with self.assertRaises(ValueError):
                server.unpack(text)
        xml = self.xml.replace("</PathOfBuilding2>", "<Notes>"+self.url+"</Notes></PathOfBuilding2>")
        self.assertEqual(server.inspect_pob2(xml)["build"]["level"], "70")
        connect.assert_not_called()

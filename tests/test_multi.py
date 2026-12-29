"""Offline tests for ordered batches, single-input limits and CLI compatibility."""
import asyncio
import contextlib
import io
import json
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import server
from samples import sample, encode


class MultiTests(unittest.TestCase):
    def compare(self, *args, **kwargs):
        with patch.object(server, "last", -10):
            return asyncio.run(server.local_compare(*args, **kwargs))

    @patch("isolated.compare")
    @patch("public_build._download")
    def test_batch(self, fetch, run):
        url = "https://pobb.in/Test_123-a"
        fetch.return_value = encode(sample())
        run.return_value = {"ok": True}
        self.assertEqual(self.compare(url, "Frost Wall", "demo-cotb", "", True,
                                     extra_codes=["demo-rare", url]), {"ok": True})
        fetch.assert_called_once()
        run.assert_called_once()
        roots, skill, details = run.call_args.args
        self.assertEqual((skill,details), ("Frost Wall", True))
        self.assertEqual(len({id(r) for r in roots}), 4)
        strings = [encode(r) for r in roots]
        self.assertEqual(strings[0], strings[2])
        self.assertEqual(strings[0], strings[3])
        self.assertNotEqual(strings[0], strings[1])

    @patch("isolated.compare")
    @patch("public_build._download")
    def test_limits_and_errors(self, fetch, run):
        for kwargs in ({"extra_codes":["demo-rare"]*8},
                       {"extra_codes":["demo-rare"]*7,"second_code":"demo-cotb"},
                       {"extra_codes":["demo-rare"],"swap_ring":"Ring 1"}):
            with self.assertRaises(ValueError):
                self.compare("https://pobb.in/Test_123-a", **kwargs)
        result = self.compare("demo-rare", extra_codes=["demo-cotb","bad"])
        self.assertIn("Build 3:",result["message"])
        run.assert_not_called()
        fetch.assert_not_called()
        run.return_value = {}
        self.compare("demo-rare", extra_codes=["demo-cotb"]*7)
        self.assertEqual(len(run.call_args.args[0]), 8)

    @patch("isolated.compare")
    def test_cli(self, run):
        run.return_value = {"ok":True}
        for n in (1,3):
            args = ["cli.py","compare","demo-rare"]+["--second","demo-cotb"]*n
            with patch.object(sys,"argv",args),patch.object(server,"last",-10),contextlib.redirect_stdout(io.StringIO()) as output:
                runpy.run_path(str(SCRIPTS/"cli.py"),run_name="__main__")
            self.assertTrue(json.loads(output.getvalue())["ok"])
            self.assertEqual(len(run.call_args.args[0]), n+1)

#!/usr/bin/env python3
"""Signature gate tests. Run with: python3 -m unittest discover -s tests"""
import importlib.util
import os
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("advisor_daemon", os.path.join(HERE, "daemon.py"))
daemon = importlib.util.module_from_spec(spec)
sys.modules["advisor_daemon"] = daemon
spec.loader.exec_module(daemon)


class SignatureTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.campaign = self.tmp.name
        os.makedirs(os.path.join(self.campaign, "state"), exist_ok=True)

    def tearDown(self):
        self.tmp.cleanup()

    def _write(self, name, text):
        path = os.path.join(self.campaign, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return path

    def test_stable_when_nothing_changes(self):
        self._write("state/brain_brief.json", '{"a": 1}')
        first = daemon.signature(self.campaign)
        second = daemon.signature(self.campaign)
        self.assertEqual(first, second)

    def test_changes_when_a_watched_file_changes(self):
        path = self._write("state/brain_brief.json", '{"a": 1}')
        first = daemon.signature(self.campaign)
        time.sleep(0.01)
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(" ")
        self.assertNotEqual(first, daemon.signature(self.campaign))

    def test_extra_watch_file_participates(self):
        self._write("state/brain_brief.json", "{}")
        extra = self._write("state/extra.json", "one")
        base = daemon.signature(self.campaign)
        with_extra = daemon.signature(self.campaign, ["state/extra.json"])
        self.assertNotEqual(base, with_extra)
        with open(extra, "a", encoding="utf-8") as fh:
            fh.write("two")
        self.assertNotEqual(with_extra, daemon.signature(self.campaign, ["state/extra.json"]))


if __name__ == "__main__":
    unittest.main()

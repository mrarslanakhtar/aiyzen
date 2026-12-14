import importlib.util, os, unittest
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("turn_review", os.path.join(HERE, "turn_review.py"))
tr = importlib.util.module_from_spec(spec); spec.loader.exec_module(tr)


class TurnReviewTests(unittest.TestCase):
    def test_parse_events(self):
        s = '{"type":"text","part":{"text":"blocker: x"}}\n{"type":"step_finish"}\n'
        self.assertEqual(tr.parse_json_events(s), "blocker: x")

    def test_fingerprint_ignores_severity(self):
        self.assertEqual(tr.fingerprint("nit: same thing"), tr.fingerprint("blocker: same thing"))

    def test_redact(self):
        s = tr.redact("Authorization: Bearer abc123 Cookie: sid=zzz")
        self.assertIn("<redacted>", s)
        self.assertNotIn("abc123", s)

    def test_msg_text_variants(self):
        self.assertEqual(tr.msg_text({"text": "a"}), "a")
        self.assertEqual(tr.msg_text({"content": [{"text": "a"}, {"text": "b"}]}), "a b")


if __name__ == "__main__":
    unittest.main()

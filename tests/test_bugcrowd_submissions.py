"""Unit tests for the Bugcrowd Hacker API reader.

The network is never called. Token resolution, pagination, activity parsing,
bundle ref reading and the verdict map are deterministic and tested here.
"""
import importlib.util
import json
import os
import sys
import types

import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")
SCRIPT = os.path.join(ROOT, "skills", "report-lifecycle", "scripts", "bugcrowd_submissions.py")


def load():
    spec = importlib.util.spec_from_file_location("bugcrowd_submissions", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture()
def bc(monkeypatch):
    mod = load()
    monkeypatch.setattr(mod, "RC_FILES", ())
    for k in ("HACKER_API_TOKEN", "BUGCROWD_API_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    return mod


def test_normalize_token_prefixes_raw_uuid(bc):
    assert bc.normalize_token("abc-123") == "Token abc-123"
    assert bc.normalize_token("Token abc-123") == "Token abc-123"
    assert bc.normalize_token("token abc-123") == "Token abc-123"
    assert bc.normalize_token(' "Token abc-123" ') == "Token abc-123"
    assert bc.normalize_token("") == ""


def test_token_from_env(bc, monkeypatch):
    monkeypatch.setenv("BUGCROWD_API_TOKEN", "raw-uuid")
    assert bc.token() == "Token raw-uuid"


def test_token_from_rc_file(bc, monkeypatch, tmp_path):
    rc = tmp_path / "bashrc"
    rc.write_text('export BUGCROWD_API_TOKEN="Token rc-uuid"\n')
    monkeypatch.setattr(bc, "RC_FILES", (str(rc),))
    assert bc.token() == "Token rc-uuid"


def test_token_missing_exits(bc, monkeypatch, tmp_path):
    monkeypatch.setattr(bc, "RC_FILES", (str(tmp_path / "none"),))
    with pytest.raises(SystemExit):
        bc.token()


def test_paged_follows_has_more(bc, monkeypatch):
    calls = []

    def fake_api(path, tok):
        calls.append(path)
        if "offset=0" in path:
            return {"data": [{"id": "a"}], "pagination": {"offset": 0, "has_more": True}}
        return {"data": [{"id": "b"}], "pagination": {"offset": 20, "has_more": False}}

    monkeypatch.setattr(bc, "api", fake_api)
    monkeypatch.setattr(bc.time, "sleep", lambda *_: None)
    rows = bc.paged("/v1/submissions", "Token x", 5)
    assert [r["id"] for r in rows] == ["a", "b"]
    assert len(calls) == 2


def test_summarize_parses_activities(bc):
    d = {
        "data": {
            "id": "sub-1",
            "attributes": {"title": "t", "state": "new", "severity": "p1_critical",
                           "needs_your_action": True, "vrt_id": "vrt"},
            "relationships": {"activities": {"data": [{"id": "act-1"}]}},
        },
        "included": [{"id": "act-1", "attributes": {"key": "submission.created",
                                                     "created_at": "2026-01-01",
                                                     "actor_type": "self"}}],
    }
    s = bc.summarize(d)
    assert s["id"] == "sub-1"
    assert s["needs_your_action"] is True
    assert s["activities"] == [{"id": "act-1", "key": "submission.created",
                                "created_at": "2026-01-01", "actor_type": "self"}]


def test_bundle_ref_reads_lifecycle(bc, tmp_path):
    (tmp_path / "LIFECYCLE.json").write_text(json.dumps({"ref": "sub-9"}))
    assert bc.bundle_ref(str(tmp_path)) == "sub-9"


def test_bundle_ref_missing_returns_none(bc, tmp_path):
    assert bc.bundle_ref(str(tmp_path)) is None


def test_verdict_map_states(bc):
    assert bc.VERDICT_MAP["accepted"] == "accepted"
    assert bc.VERDICT_MAP["resolved"] == "accepted"
    assert bc.VERDICT_MAP["duplicate"] == "duplicate"
    assert bc.VERDICT_MAP["informational"] == "na"
    assert bc.VERDICT_MAP["not_applicable"] == "na"
    assert bc.VERDICT_MAP["won't_fix"] == "closed"
    assert "new" not in bc.VERDICT_MAP


def test_export_writes_jsonl_and_summary(bc, monkeypatch, tmp_path):
    monkeypatch.setattr(bc, "paged", lambda *a, **k: [
        {"id": "1", "state": "new", "severity": "p1_critical"},
        {"id": "2", "state": "resolved", "severity": "p2_high"},
    ])
    out = tmp_path / "subs.jsonl"
    a = types.SimpleNamespace(out=str(out), details=False, json=False)
    assert bc.cmd_export(a, "Token x") == 0
    rows = [json.loads(l) for l in out.read_text().splitlines()]
    assert len(rows) == 2
    summary = json.loads((tmp_path / "subs.summary.json").read_text())
    assert summary["count"] == 2
    assert summary["states"] == {"new": 1, "resolved": 1}

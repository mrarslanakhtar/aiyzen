"""Unit tests for the impact-first value engine: finding_value, quality_gate, thinking."""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import finding_value as fv  # noqa: E402
import quality_gate as qg  # noqa: E402
import thinking as th  # noqa: E402


def _finding(klass="rce", **kw):
    base = {"id": "f1", "class": klass, "severity": "critical", "status": "confirmed",
            "evidence": "findings/f1.md", "identity": "anon", "level": "L3", "novelty": "new"}
    base.update(kw)
    return base


# --- finding_value ---------------------------------------------------------

def test_value_rce_beats_redirect():
    rce, _, _ = fv.value_of(_finding(), [], {})
    redir, _, _ = fv.value_of(_finding(id="r", klass="open_redirect", severity="low"), [], {})
    assert rce > redir
    assert rce == 30.0


def test_chain_multiplier_raises_value():
    chains = [{"id": "c1", "status": "confirmed", "nodes": ["xss-1", "rce-1"]}]
    plain, _, _ = fv.value_of(_finding(id="xss-1", klass="xss", severity="medium"), [], {})
    chained, _, bd = fv.value_of(_finding(id="xss-1", klass="xss", severity="medium"), chains, {})
    assert chained > plain
    assert bd["chain"] == 1.5


def test_inferred_evidence_lowers_value():
    l3, _, _ = fv.value_of(_finding(level="L3"), [], {})
    l1, _, _ = fv.value_of(_finding(level="L1"), [], {})
    assert l1 < l3


def test_admin_reachability_lower_than_anon():
    anon, _, _ = fv.value_of(_finding(identity="anon"), [], {})
    admin, _, _ = fv.value_of(_finding(identity="admin"), [], {})
    assert admin < anon


def test_payout_weight_multiplies():
    base, _, _ = fv.value_of(_finding(), [], {})
    weighted, _, _ = fv.value_of(_finding(), [], {"payout_weights": {"rce": 2.0}})
    assert weighted == base * 2


# --- quality_gate ---------------------------------------------------------

def _target(findings, chains=None, contract=None):
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "state"))
    with open(os.path.join(d, "state", "findings.jsonl"), "w") as fh:
        for f in findings:
            fh.write(json.dumps(f) + "\n")
    with open(os.path.join(d, "state", "chains.jsonl"), "w") as fh:
        for c in (chains or []):
            fh.write(json.dumps(c) + "\n")
    with open(os.path.join(d, "state", "scope.json"), "w") as fh:
        json.dump({"impact_contract": contract or {}}, fh)
    return d


def test_gate_pass_with_critical():
    d = _target([_finding()])
    res = qg.evaluate(d)
    assert res["status"] == "pass"
    assert res["headline"]["id"] == "f1"


def test_gate_fail_no_reportable():
    d = _target([_finding(id="r", klass="open_redirect", severity="low")])
    res = qg.evaluate(d)
    assert res["status"] == "fail"
    assert any(x["code"] == "no-reportable" for x in res["defects"])


def test_gate_fail_not_demonstrated():
    d = _target([_finding(level="L1")])
    res = qg.evaluate(d)
    assert any(x["code"] == "not-demonstrated" for x in res["defects"])


def test_gate_fail_too_many_mediums():
    findings = [
        _finding(),
        _finding(id="m1", klass="xss", severity="medium"),
        _finding(id="m2", klass="xss", severity="medium"),
    ]
    d = _target(findings)
    res = qg.evaluate(d)
    assert any(x["code"] == "too-many-mediums" for x in res["defects"])


# --- thinking -------------------------------------------------------------

def test_thinking_gap_shrinks_to_zero():
    d = _target([_finding(id="m1", klass="xss", severity="medium")])
    status, _bar = th.lens_status(d)
    assert status and status[0]["id"] == "m1"
    assert not status[0]["thought_out"]
    assert set(status[0]["lenses_pending"]) == {"iterate", "escalate", "chain"}
    for lens in th.LENSES:
        with open(os.path.join(d, "state", "thinking.jsonl"), "a") as fh:
            fh.write(json.dumps({"id": "m1", "lens": lens, "test": "t", "result": "r"}) + "\n")
    status, _bar = th.lens_status(d)
    assert status == [] or status[0]["thought_out"]
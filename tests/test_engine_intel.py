"""Tests for the engine-intelligence scripts: intent_plan, variant_scan, knowledge, bench."""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import intent_plan  # noqa: E402
import variant_scan  # noqa: E402
import knowledge  # noqa: E402
import bench  # noqa: E402
import asset_graph  # noqa: E402


def _dir(files):
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "state"))
    for name, rows in files.items():
        with open(os.path.join(d, "state", name), "w") as fh:
            if isinstance(rows, list):
                for r in rows:
                    fh.write(json.dumps(r) + "\n")
            else:
                fh.write(json.dumps(rows))
    return d


# --- intent_plan ----------------------------------------------------------

def test_intent_tree_from_shots_and_weak():
    d = _dir({
        "kill_shots.jsonl": [{"key": "k", "lead": "payment double spend", "skill": "hunt-business-logic", "status": "open"}],
        "findings.jsonl": [{"id": "xss-1", "class": "xss", "severity": "medium", "status": "confirmed"}],
        "values.jsonl": [{"id": "xss-1", "value": 8, "class": "xss_stored"}],
        "scope.json": {"impact_contract": {"min_value": 15, "impact_target": ["fund_loss"]}},
    })
    intents = intent_plan.build(d)
    assert any("payment" in i["lead"] for i in intents)
    assert any(i["skill"] == "escalation-thinking" for i in intents)


# --- variant_scan ---------------------------------------------------------

def test_variant_scan_finds_source_to_sink():
    root = tempfile.mkdtemp()
    with open(os.path.join(root, "app.py"), "w") as fh:
        fh.write("def f(request):\n    x = request.args.get('q')\n    return eval(x)\n")
    rows = variant_scan.scan(root, [".py"])
    assert rows and rows[0]["kind"] == "code_exec"


# --- knowledge ------------------------------------------------------------

def test_knowledge_scan_and_lookup():
    base = tempfile.mkdtemp()
    t = os.path.join(base, "acme")
    os.makedirs(os.path.join(t, "state"))
    with open(os.path.join(t, "state", "findings.jsonl"), "w") as fh:
        fh.write(json.dumps({"class": "idor", "endpoint": "/api/user/123", "status": "confirmed"}) + "\n")
    corpus = knowledge.scan(base)
    assert knowledge.lookup(corpus, "idor", "/api/user/999")
    assert knowledge.render(base).startswith("PRIOR KNOWLEDGE")


# --- bench ----------------------------------------------------------------

def test_bench_scores_recall():
    d = _dir({
        "findings.jsonl": [{"id": "f1", "class": "idor", "endpoint": "/api/user/1", "status": "confirmed",
                            "severity": "high", "identity": "anon", "evidence": "e", "level": "L3"}],
        "chains.jsonl": [],
        "scope.json": {"impact_contract": {}},
    })
    truth = tempfile.mkdtemp()
    truth_path = os.path.join(truth, "truth.json")
    with open(truth_path, "w") as fh:
        json.dump([{"endpoint": "/api/user/1", "class": "idor"},
                   {"endpoint": "/api/order/2", "class": "idor"}], fh)
    res = bench.score(d, truth_path)
    assert res["truth"] == 2
    assert res["recall"] == 0.5
    assert res["value"] > 0


# --- asset_graph ----------------------------------------------------------

def test_asset_graph_nodes_and_anchors():
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "state"))
    os.makedirs(os.path.join(d, "urls"))
    with open(os.path.join(d, "state", "live.txt"), "w") as fh:
        fh.write("api.acme.com\nwww.acme.com\n")
    with open(os.path.join(d, "urls", "clean.txt"), "w") as fh:
        fh.write("https://api.acme.com/v1/users/1\n")
    with open(os.path.join(d, "state", "findings.jsonl"), "w") as fh:
        fh.write(json.dumps({"id": "f1", "class": "idor", "host": "api.acme.com",
                             "endpoint": "/v1/users/1", "status": "confirmed"}) + "\n")
    nodes, anchors = asset_graph.build(d)
    types = {n["type"] for n in nodes}
    assert "root_domain" in types and "subdomain" in types and "endpoint" in types
    assert any(a["finding"] == "f1" for a in anchors)
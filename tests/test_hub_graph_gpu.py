"""Every AIYZEN engine graph view must be rendered by WebGL on the GPU.

The engine-wide invariant: no Cytoscape/vis-network/Canvas-2D graph renderer is
allowed in any generated hub view. These tests render a synthetic lead graph and
assert the WebGL (Three.js / 3d-force-graph) renderer is present and CPU graph
renderers are absent.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"

GRAPH = {
    "nodes": [
        {"id": "t:demo", "kind": "target", "label": "demo"},
        {"id": "lead:L1", "kind": "lead", "label": "l1", "priority": 80, "cluster": 1},
        {"id": "lead:L2", "kind": "lead", "label": "l2", "priority": 50, "cluster": 2},
        {"id": "owner:idor", "kind": "owner", "label": "idor"},
        {"id": "asset:a.example.com", "kind": "asset", "label": "a.example.com"},
    ],
    "edges": [
        {"from": "lead:L1", "to": "owner:idor", "rel": "owned_by"},
        {"from": "lead:L1", "to": "asset:a.example.com", "rel": "on_asset"},
        {"from": "lead:L1", "to": "t:demo", "rel": "in_target"},
        {"from": "lead:L2", "to": "owner:idor", "rel": "owned_by"},
        {"from": "lead:L2", "to": "t:demo", "rel": "in_target"},
    ],
}

FORBIDDEN = ("cytoscape", "vis-network.min.js", 'getcontext("2d")', "getcontext('2d')")


def assert_webgl_gpu(html: str, name: str = "graph") -> None:
    low = html.lower()
    assert "3d-force-graph" in low, f"{name}: WebGL renderer missing"
    assert "webgl" in low, f"{name}: WebGL marker missing"
    for bad in FORBIDDEN:
        assert bad not in low, f"{name}: forbidden CPU graph renderer {bad!r}"


def test_hub_graph_app_views_are_webgl_gpu(tmp_path):
    state = tmp_path / "demo" / "state"
    state.mkdir(parents=True)
    (state / "lead_graph.json").write_text(json.dumps(GRAPH), encoding="utf-8")
    r = subprocess.run(
        [sys.executable, str(SCRIPTS / "hub_graph_app.py"), "--target", "demo", "--base", str(tmp_path)],
        capture_output=True, text=True, timeout=60,
    )
    assert r.returncode == 0, r.stdout + r.stderr
    for name in ("index.html", "lead_hub.html", "lead_hub_3d.html", "lead_hub_neo4j.html"):
        assert_webgl_gpu((state / name).read_text(encoding="utf-8"), name)


def test_hub_leads_graph_html_is_webgl_gpu(tmp_path):
    state = tmp_path / "demo" / "state"
    state.mkdir(parents=True)
    r = subprocess.run(
        [sys.executable, str(SCRIPTS / "hub_leads.py"), "--target", "demo",
         "--base", str(tmp_path), "--force", "--graph"],
        capture_output=True, text=True, timeout=60,
    )
    assert r.returncode == 0, r.stdout + r.stderr
    html = (state / "lead_graph.html").read_text(encoding="utf-8")
    assert_webgl_gpu(html, "lead_graph.html")

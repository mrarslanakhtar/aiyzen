"""Routing regression tests.

The skills are only useful if the routing survives edits. These tests fail the
build when a router loses a core dispatch, names a skill that does not exist,
or stops producing a planner artifact.
"""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"

CORE = ["escalation-on-landing", "verification-gate", "chain-hunt", "total-kill"]


def routers():
    out = {}
    for p in sorted(SKILLS.glob("*/SKILL.md")):
        text = p.read_text(encoding="utf-8")
        m = re.search(r"## ROUTING AND BOUNDARY\n(.*?)(?=\n## |\Z)", text, re.S)
        if not m:
            continue
        rows = []
        for line in m.group(1).splitlines():
            if not line.startswith("|"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 2:
                continue
            targets = re.findall(r"`([a-z0-9][a-z0-9-]+)`", cells[-1])
            for target in targets:
                rows.append((cells[0], target))
        out[p.parent.name] = {"text": text, "rows": rows}
    return out


PARTS = {}
_parts_md = (ROOT / "PARTS.md").read_text(encoding="utf-8")
for _sec in ["01 - RECON", "02 - TEST", "03 - ESCALATION", "04 - VERIFICATION",
             "05 - REPORT", "06 - TRIAGER-AUDIT", "07 - NOTES"]:
    _m = re.search(rf"### {re.escape(_sec)}\n(.*?)\n\n", _parts_md, re.S)
    if _m:
        for _n in re.findall(r"`([a-z0-9-]+)`", _m.group(1)):
            PARTS.setdefault(_n, []).append(_sec)


def part_of(name):
    return (PARTS.get(name) or ["unknown"])[0]


R = routers()


def test_routers_exist():
    assert len(R) > 100, f"only {len(R)} skills carry a router"


def test_core_dispatch_present():
    """Testing skills must offer escalation, proof and chaining.
    Other parts must offer at least one core dispatch."""
    bad = {}
    for name, d in R.items():
        targets = {t for _, t in d["rows"]}
        part = part_of(name)
        if part == "02 - TEST":
            required = ["escalation-on-landing", "verification-gate", "chain-hunt"]
            lost = [c for c in required if c not in targets and c != name]
        else:
            lost = [] if (targets & set(CORE)) else ["any core dispatch"]
        if lost:
            bad[name] = lost
    assert not bad, f"routers missing required dispatch: {bad}"


def test_references_resolve():
    names = {p.parent.name for p in SKILLS.glob("*/SKILL.md")}
    dangling = {}
    for name, d in R.items():
        bad = [t for _, t in d["rows"] if t not in names]
        if bad:
            dangling[name] = bad
    assert not dangling, f"dangling routing targets: {dangling}"


def test_planner_artifact():
    missing = [n for n, d in R.items() if "Planner output" not in d["text"]]
    assert not missing, f"router without planner artifact: {missing}"


def test_total_kill_class_matrix():
    text = (SKILLS / "total-kill" / "SKILL.md").read_text(encoding="utf-8")
    m = re.search(r"### GAP DIAGNOSIS\n(.*?)(?=\n## |\Z)", text, re.S)
    assert m, "total-kill lost its gap diagnosis section"
    rows = [r for r in m.group(1).splitlines() if r.startswith("|") and "`" in r]
    assert len(rows) >= 30, f"class matrix shrank to {len(rows)} rows"


@pytest.mark.parametrize("skill,expected", [
    ("hunt-idor", "escalation-on-landing"),
    ("hunt-sqli", "verification-gate"),
    ("hunt-xss", "chain-hunt"),
    ("hunt-ssrf", "total-kill"),
    ("hunt-auth-bypass", "escalation-on-landing"),
    ("hunt-cache-poison", "verification-gate"),
    ("hunt-graphql", "chain-hunt"),
    ("asset-harvest", "escalation-on-landing"),
    ("report-director", "verification-gate"),
    ("triage-audit", "escalation-on-landing"),
])
def test_scenario_routes(skill, expected):
    assert skill in R, f"{skill} has no router"
    targets = {t for _, t in R[skill]["rows"]}
    assert expected in targets, f"{skill} cannot route to {expected}"


def test_escalation_family_composes():
    for s in ["escalation-on-landing", "chain-hunt", "total-kill", "exploit-completion",
              "hunt-variant", "verification-gate", "impact-first", "what-did-imiss"]:
        assert s in R, f"{s} has no router"
        targets = {t for _, t in R[s]["rows"]}
        assert targets, f"{s} router is empty"

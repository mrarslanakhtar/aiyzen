"""Every hunting skill must say where its context comes from."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXEMPT = {"route-skills"}  # the dispatch map itself carries no class inputs


def skills():
    for p in sorted((ROOT / "skills").glob("*/SKILL.md")):
        yield p.parent.name, p.read_text(encoding="utf-8")


def test_every_skill_names_its_inputs():
    missing = [n for n, t in skills()
               if n not in EXEMPT
               and "superseded_by:" not in t
               and not re.search(r"## (INPUTS|FEEDERS|CONTEXT)\b", t, re.I)]
    assert not missing, f"skills without an inputs section: {missing}"

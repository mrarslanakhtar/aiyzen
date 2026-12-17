"""Every skill belongs to one of the seven lifecycle parts and one category."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARTS = {"recon", "test", "escalation", "verification", "report", "triager-audit", "notes"}


def skills():
    return sorted(p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md"))


def frontmatter(p):
    text = p.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    out = {}
    for line in (m.group(1) if m else "").splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def test_every_skill_has_valid_part_and_is_listed():
    listed = (ROOT / "PARTS.md").read_text(encoding="utf-8")
    for n in skills():
        fm = frontmatter(ROOT / "skills" / n / "SKILL.md")
        assert fm.get("part") in PARTS, (n, fm.get("part"))
        assert f"`{n}`" in listed, n


def test_categories_cover_every_skill_once():
    cats = json.loads((ROOT / "categories.json").read_text(encoding="utf-8"))["categories"]
    names = [s for c in cats for s in c["skills"]]
    assert sorted(names) == skills()
    assert len(names) == len(set(names))
    for c in cats:
        assert c["count"] == len(c["skills"])
        assert c["entry"] in c["skills"]


def test_generated_surfaces_exist():
    for rel in ("docs/CATEGORIES.md", "docs/routing-index.md", "docs/routing-index.min.md",
                "docs/SKILL-CATEGORIES.md", "docs/imported-artex.md"):
        assert (ROOT / rel).is_file(), rel

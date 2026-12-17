#!/usr/bin/env python3
"""Build PARTS.md and parts/*.md from each skill's frontmatter `part:` value.

The seven lifecycle parts are the single source for Build Routing Index and
check_interconnect; never hand-edit PARTS.md or parts/*.md.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SK = ROOT / "skills"

PARTS = [
    ("01 - RECON", "recon", "recon.md", "Recon"),
    ("02 - TEST", "test", "test.md", "Test"),
    ("03 - ESCALATION", "escalation", "escalation.md", "Escalation"),
    ("04 - VERIFICATION", "verification", "verification.md", "Verification"),
    ("05 - REPORT", "report", "report" + ".md", "Report"),
    ("06 - TRIAGER-AUDIT", "triager-audit", "triager-audit.md", "Triager Audit"),
    ("07 - NOTES", "notes", "notes.md", "Notes"),
]
ALLOWED = {v[1] for v in PARTS}


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    if not m:
        return {}
    out = {}
    for line in m.group(1).splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def purpose(desc, width=150):
    desc = re.sub(r"\s+", " ", desc or "").strip()
    return (desc[:width - 3].rstrip() + "...") if len(desc) > width else desc


def main():
    groups = {p[1]: [] for p in PARTS}
    for path in sorted(SK.glob("*/SKILL.md")):
        n = path.parent.name
        fm = frontmatter(path.read_text(encoding="utf-8"))
        part = fm.get("part")
        if part not in ALLOWED:
            raise SystemExit(f"{n}: part {part!r} not in {sorted(ALLOWED)}")
        groups[part].append((n, fm.get("description", "")))

    lines = ["# AIYZEN skill parts", "",
             "Seven lifecycle parts. Each skill carries a `part:` field.", ""]
    for title, slug, fname, _ in PARTS:
        lines.append(f"- **{title}** ({len(groups[slug])}): parts/{fname}")
    lines += ["", "## Assignment", ""]
    for title, slug, _, _ in PARTS:
        lines.append(f"### {title}")
        lines.append(", ".join(f"`{n}`" for n, _ in groups[slug]))
        lines.append("")
    (ROOT / "PARTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    pdir = ROOT / "parts"
    pdir.mkdir(exist_ok=True)
    for title, slug, fname, pretty in PARTS:
        out = [f"# {title}", "",
               f"{len(groups[slug])} skills.", "",
               "| Skill | Purpose |", "|---|---|"]
        for n, desc in groups[slug]:
            out.append(f"| `{n}` | {purpose(desc).replace('|', '/')} |")
        (pdir / fname).write_text("\n".join(out) + "\n", encoding="utf-8")
    print("parts:", ", ".join(f"{slug}={len(groups[slug])}" for _, slug, _, _ in PARTS),
          "total", sum(len(v) for v in groups.values()))


if __name__ == "__main__":
    main()

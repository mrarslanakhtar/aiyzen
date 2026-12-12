#!/usr/bin/env python3
"""Build a top-level routing index from the skills.

The Skill meta-tool only shows skill bodies once a skill is loaded, so routing
tables inside each skill are invisible at the moment of choice. This index puts
the routing where the harness and planner can read it in one load.
"""
import re, pathlib, collections

REPO = pathlib.Path(__file__).resolve().parents[1]
SK = REPO / "skills"
OUT_DOC = REPO / "docs/routing-index.md"
OUT_ROOT = SK / "ROUTING.md"

parts_md = (REPO / "PARTS.md").read_text(encoding="utf-8")
PARTS = []
for sec in ["01 - RECON", "02 - TEST", "03 - ESCALATION", "04 - VERIFICATION",
            "05 - REPORT", "06 - TRIAGER-AUDIT", "07 - NOTES"]:
    m = re.search(rf"### {re.escape(sec)}\n(.*?)\n\n", parts_md, re.S)
    PARTS.append((sec, sorted(set(re.findall(r"`([a-z0-9-]+)`", m.group(1))))))

def router(text):
    m = re.search(r"## ROUTING AND BOUNDARY\n(.*?)(?=\n## |\Z)", text, re.S)
    if not m:
        return []
    rows = []
    for line in m.group(1).splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2:
            continue
        for t in re.findall(r"`([a-z0-9][a-z0-9-]+)`", cells[-1]):
            rows.append((cells[0], t))
    return rows

skills = {}
for p in sorted(SK.glob("*/SKILL.md")):
    t = p.read_text(encoding="utf-8")
    skills[p.parent.name] = {"routes": router(t), "text": t}

# aggregate intent -> skills from the routers
intent = collections.defaultdict(set)
for n, d in skills.items():
    for why, tgt in d["routes"]:
        if tgt in skills:
            intent[why].add(tgt)

lines = ["# Routing index", "",
         "Generated from every skill's `ROUTING AND BOUNDARY` table. Read this once instead of loading skills to find the right one.", "",
         "## Parts", ""]
for sec, names in PARTS:
    lines.append(f"- **{sec}** — {', '.join('`'+n+'`' for n in names if n in skills)}")
lines += ["", "## Intent to skill", "", "| If you need | Load |", "|---|---|"]
for why in sorted(intent):
    if len(why) < 6:
        continue
    targets = ", ".join(f"`{t}`" for t in sorted(intent[why]))
    lines.append(f"| {why} | {targets} |")

lines += ["", "## Skill to routes", ""]
for n in sorted(skills):
    rs = sorted({t for _, t in skills[n]["routes"] if t in skills})
    if rs:
        lines.append(f"- **{n}** -> " + ", ".join(f"`{t}`" for t in rs))

text = "\n".join(lines) + "\n"
OUT_DOC.write_text(text, encoding="utf-8")
OUT_ROOT.write_text(text, encoding="utf-8")
print("index lines:", len(lines), "->", OUT_DOC)

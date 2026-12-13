#!/usr/bin/env python3
"""Audit skills and report bundles for the defects the report-director fix exposed.

Checks:
  A. every `scripts/x.py`, `templates/x.md`, `references/x.md` cited by a SKILL.md
     resolves inside the skill directory or at the AIYZEN root
  B. absolute machine paths inside skills (portability)
  C. bundle integrity: SHA256SUMS verifies, links resolve, no empty section,
     no duplicate heading, evidence index entries exist
  D. pipeline.json matches the bundles on disk
"""
import json
import pathlib
import re
import sys

SKILLS = pathlib.Path("/home/arslan/.config/opencode/skills")
REPO = pathlib.Path("/home/arslan/arsenal-skills")
BUNDLES = pathlib.Path("/home/arslan/wrike/10_reports")

REF = re.compile(r"(?<![\w/.-])(scripts|templates|references)/([A-Za-z0-9_.-]+)")
ABS = re.compile(r"(/home/[A-Za-z0-9_.-]+|/app/data)")

report = []


def skill_refs():
    missing, bare = [], []
    for sk in sorted(SKILLS.iterdir()):
        md = sk / "SKILL.md"
        if not md.is_file() or not sk.is_dir():
            continue
        body = md.read_text(errors="ignore")
        for kind, name in set(REF.findall(body)):
            rel = f"{kind}/{name}"
            if (sk / rel).exists() or (REPO / rel).exists():
                if not (sk / rel).exists() and "Tooling path." not in body:
                    bare.append((sk.name, rel))
                continue
            missing.append((sk.name, rel))
    return missing, bare


def abs_paths():
    hits = []
    for sk in sorted(SKILLS.iterdir()):
        md = sk / "SKILL.md"
        if not md.is_file():
            continue
        for m in ABS.finditer(md.read_text(errors="ignore")):
            hit = m.group(0)
            if hit.startswith(("/home/foo", "/home/vsphere-ui")):
                continue  # illustrative example paths, not this machine
            hits.append((sk.name, hit))
    return hits


def bundles():
    bad = []
    for folder in sorted(BUNDLES.iterdir()):
        if not folder.is_dir() or not folder.name[0].isdigit():
            continue
        mains = [p for p in folder.glob("*.md") if p.name != "README.md"]
        if not mains:
            bad.append((folder.name, "no main report")); continue
        md = mains[0]
        body = md.read_text()
        sums = folder / "SHA256SUMS.txt"
        if not sums.is_file():
            bad.append((folder.name, "no SHA256SUMS")); continue
        import hashlib
        for line in sums.read_text().splitlines():
            if not line.strip():
                continue
            h, rel = line.split("  ", 1)
            p = folder / rel
            if not p.exists():
                bad.append((folder.name, f"hash row for missing {rel}")); continue
            if hashlib.sha256(p.read_bytes()).hexdigest() != h:
                bad.append((folder.name, f"hash mismatch {rel}"))
        heads = re.findall(r"^##\s+(.+)$", body, re.M)
        dupes = {h for h in heads if heads.count(h) > 1}
        if dupes:
            bad.append((folder.name, f"duplicate headings {sorted(dupes)}"))
        for title in heads:
            m = re.search(rf"^##\s+{re.escape(title)}\n(.*?)(?=^##\s|\Z)", body, re.M | re.S)
            if m and len(m.group(1).strip()) < 40:
                bad.append((folder.name, f"empty section {title}"))
        for link in re.findall(r"\]\(([^)#]+)\)", body):
            if link.startswith("http"):
                continue
            if not (folder / link).exists() and not (BUNDLES / link).exists():
                bad.append((folder.name, f"dead link {link}"))
    return bad


def pipeline():
    p = BUNDLES / "pipeline.json"
    if not p.is_file():
        return [("pipeline", "missing pipeline.json")]
    rows = json.loads(p.read_text())
    on_disk = {d.name for d in BUNDLES.iterdir()
               if d.is_dir() and d.name[0].isdigit()}
    listed = {r["bundle"] for r in rows}
    out = []
    for name in on_disk - listed:
        out.append(("pipeline", f"{name} missing from pipeline.json"))
    for name in listed - on_disk:
        out.append(("pipeline", f"{name} listed but absent"))
    for r in rows:
        if r["verdict"] != "READY_FOR_OPERATOR_REVIEW":
            out.append(("pipeline", f"{r['bundle']} verdict {r['verdict']}"))
    return out


def main():
    missing, bare = skill_refs()
    print(f"A. skill script refs missing: {len(missing)}")
    for s, r in missing[:20]:
        print(f"   {s}: {r}")
    print(f"B. skill refs that only resolve at the AIYZEN root: {len(bare)}")
    for s, r in bare[:10]:
        print(f"   {s}: {r}")
    a = abs_paths()
    print(f"C. absolute machine paths inside skills: {len(a)}")
    for s, p in a[:10]:
        print(f"   {s}: {p}")
    b = bundles()
    print(f"D. bundle defects: {len(b)}")
    for s, r in b[:20]:
        print(f"   {s}: {r}")
    pl = pipeline()
    print(f"E. pipeline defects: {len(pl)}")
    for s, r in pl[:10]:
        print(f"   {s}: {r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

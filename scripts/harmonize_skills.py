#!/usr/bin/env python3
"""One command to integrate/verify every skill across the whole engine.

A skill is not integrated until ALL derived surfaces match its SKILL.md:
frontmatter (name, description, part), PARTS.md + parts/*.md, categories.json +
docs/CATEGORIES.md + category commands, routing index + route-skills, the full
skill catalogue, mandatory handoff, per-skill OpenCode commands and README counts.

    python3 scripts/harmonize_skills.py --apply [--retire-stale]
    python3 scripts/harmonize_skills.py --check

--apply regenerates every derived surface from the skills (source of truth).
--check does the same in a throwaway copy and fails on any drift with the exact
file and fix; CI and the pre-push hook run --check so a new or imported skill can
never be committed half-wired again.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SK = ROOT / "skills"
PARTS = [
    ("01 - RECON", "recon"),
    ("02 - TEST", "test"),
    ("03 - ESCALATION", "escalation"),
    ("04 - VERIFICATION", "verification"),
    ("05 - REPORT", "report"),
    ("06 - TRIAGER-AUDIT", "triager-audit"),
    ("07 - NOTES", "notes"),
]
ALLOWED_PARTS = {p for _, p in PARTS}
GENERATED_SKILLS = {"route-skills"}
GENERATED_FILES = [
    "PARTS.md",
    "categories.json",
    "docs/CATEGORIES.md",
    "docs/routing-index.md",
    "docs/routing-index.min.md",
    "docs/SKILL-CATEGORIES.md",
    "skills/route-skills/SKILL.md",
]


def cmds_dir():
    return Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))) / "opencode" / "commands"


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    out = {}
    if not m:
        return out
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def skill_names(root=ROOT):
    return sorted(p.parent.name for p in (root / "skills").glob("*/SKILL.md"))


def run(cmd, cwd=None, env=None):
    return subprocess.run(cmd, cwd=cwd, env=env, text=True, capture_output=True)


def update_readme(root, cats):
    total = sum(c["count"] for c in cats)
    p = root / "README.md"
    s = p.read_text(encoding="utf-8")
    s = re.sub(r"ships \*\*\d+ skills\*\*", f"ships **{total} skills**", s)
    for c in cats:
        s = re.sub(rf"\(`{re.escape(c['id'])}`\) \| \d+ \|", f"(`{c['id']}`) | {c['count']} |", s)
    s = re.sub(r"\| \*\*Total\*\* \| \*\*\d+\*\* \|", f"| **Total** | **{total}** |", s)
    p.write_text(s, encoding="utf-8")


def is_generated_command(text):
    return ("Operating procedure: **~/.config/opencode/skills/" in text
            or text.startswith('---\ndescription: "Launch the ')
            or text.startswith("---\ndescription: \"Launch the ")
            or ("# /" in text and "Category membership is in `docs/CATEGORIES.md`" in text))


def generated_command_names():
    cats = json.loads((ROOT / "categories.json").read_text(encoding="utf-8"))["categories"]
    names = {c["id"] for c in cats} | {"categories"}
    return set(skill_names()) | names


def retire_stale_commands():
    cdir = cmds_dir()
    if not cdir.is_dir():
        return []
    keep = generated_command_names()
    retired = cdir.parent / f"commands-retired-{datetime.date.today():%Y%m%d}"
    moved = []
    for p in sorted(cdir.glob("*.md")):
        if p.stem in keep:
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        if not is_generated_command(text):
            continue
        retired.mkdir(exist_ok=True)
        shutil.move(str(p), str(retired / p.name))
        moved.append(p.stem)
    return moved


def validate_frontmatter():
    issues = []
    names = skill_names()
    for n in names:
        p = SK / n / "SKILL.md"
        text = p.read_text(encoding="utf-8")
        fm = frontmatter(text)
        if fm.get("name") != n:
            issues.append(f"frontmatter name mismatch in skills/{n}/SKILL.md (got {fm.get('name')!r})")
        if not fm.get("description"):
            issues.append(f"missing description in skills/{n}/SKILL.md")
        elif len(fm["description"]) > 1024:
            issues.append(f"description >1024 chars in skills/{n}/SKILL.md")
        if fm.get("part") not in ALLOWED_PARTS:
            issues.append(f"skills/{n}/SKILL.md: part {fm.get('part')!r} invalid (use one of {sorted(ALLOWED_PARTS)})")
        if n not in GENERATED_SKILLS:
            if "## HANDOFF (mandatory)" not in text:
                issues.append(f"skills/{n}/SKILL.md: missing ## HANDOFF (mandatory)")
            if "SUBQ COUNCIL" not in text:
                issues.append(f"skills/{n}/SKILL.md: HANDOFF missing SUBQ COUNCIL line")
    return issues


def check_readme():
    issues = []
    cats = json.loads((ROOT / "categories.json").read_text(encoding="utf-8"))["categories"]
    total = sum(c["count"] for c in cats)
    s = (ROOT / "README.md").read_text(encoding="utf-8")
    if f"ships **{total} skills**" not in s:
        issues.append(f"README.md: missing `ships **{total} skills**`")
    if f"| **Total** | **{total}** |" not in s:
        issues.append(f"README.md: missing `| **Total** | **{total}** |`")
    for c in cats:
        if f"(`{c['id']}`) | {c['count']} |" not in s:
            issues.append(f"README.md: category {c['id']} count should be {c['count']}")
    return issues


def check_stale_counts():
    issues = []
    total = len(skill_names())
    pat = re.compile(r"(?<![\w-])(\d{2,})-skill\b")
    files = list((ROOT / "docs").glob("*.md")) + [ROOT / "README.md"] + list(SK.glob("*/SKILL.md"))
    for p in files:
        for i, line in enumerate(p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            for m in pat.finditer(line):
                if int(m.group(1)) != total:
                    issues.append(f"{p.relative_to(ROOT)}:{i}: stale '{m.group(0)}' (catalogue has {total} skills)")
    return issues


def check_commands(generated_dir, workspace):
    issues = []
    real = cmds_dir()
    if not real.is_dir():
        return issues, "skipped (no command dir in this environment)"
    gen_files = {p.name: p for p in generated_dir.glob("*.md")}
    gen_names = {p.stem for p in gen_files.values()}
    names = skill_names()
    for n in names:
        if n not in gen_names:
            issues.append(f"command generator produced no command for skill {n}")
    for name, gp in sorted(gen_files.items()):
        rp = real / name
        if not rp.is_file():
            issues.append(f"missing command ~/.config/opencode/commands/{name} (run --apply)")
        elif rp.read_text(encoding="utf-8", errors="ignore") != gp.read_text(encoding="utf-8", errors="ignore"):
            issues.append(f"stale command ~/.config/opencode/commands/{name} (run --apply)")
    for p in sorted(real.glob("*.md")):
        if p.stem not in gen_names:
            text = p.read_text(encoding="utf-8", errors="ignore")
            if is_generated_command(text):
                issues.append(f"stale generated command ~/.config/opencode/commands/{p.name} (move/retire it)")
    return issues, f"checked {len(gen_files)} commands"


def copy_for_check(tmp):
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", "*.bak", "*.bak*")
    for d in ("skills", "scripts", "docs", "parts"):
        shutil.copytree(ROOT / d, tmp / d, ignore=ignore)
    for f in ("PARTS.md", "categories.json", "README.md"):
        shutil.copy2(ROOT / f, tmp / f)


def run_builders(root, env, apply_mode=False):
    logs = []
    for script in ("build_parts.py", "build_categories.py", "build_routing_index.py",
                   "build_skill_categories_doc.py"):
        r = run([sys.executable, str(root / "scripts" / script)], cwd=root, env=env)
        logs.append((script, r.returncode, r.stdout.strip(), r.stderr.strip()))
        if r.returncode != 0:
            return logs, f"{script} failed: {r.stderr.strip() or r.stdout.strip()}"
    r = run([sys.executable, str(root / "scripts" / "normalize_handoff.py"), "--apply"], cwd=root, env=env)
    logs.append(("normalize_handoff.py --apply", r.returncode, r.stdout.strip(), r.stderr.strip()))
    if r.returncode != 0:
        return logs, f"normalize_handoff.py failed: {r.stderr.strip() or r.stdout.strip()}"
    r = run(["bash", str(root / "scripts" / "opencode-commands.sh")], cwd=root, env=env)
    logs.append(("opencode-commands.sh", r.returncode, r.stdout.strip()[-120:], r.stderr.strip()))
    if r.returncode != 0:
        return logs, f"opencode-commands.sh failed: {r.stderr.strip() or r.stdout.strip()}"
    # README counts follow categories.json
    cats = json.loads((root / "categories.json").read_text(encoding="utf-8"))["categories"]
    update_readme(root, cats)
    return logs, None


def check():
    issues = []
    issues += validate_frontmatter()
    issues += check_readme()
    issues += check_stale_counts()

    with tempfile.TemporaryDirectory(prefix="aiyzen-harmonize-") as td:
        tmp = Path(td)
        ws = tmp / "ws"
        copy_for_check(ws)
        env = os.environ.copy()
        env["XDG_CONFIG_HOME"] = str(tmp / "xdg")
        env["HOME"] = str(tmp / "home")
        logs, err = run_builders(ws, env)
        if err:
            issues.append(err)
        else:
            # compare every generated file against the real repo
            roots = [ws / "skills" / "route-skills" / "SKILL.md"]
            for p in sorted((ws / "parts").glob("*.md")):
                roots.append(p)
            for p in sorted((ws / "skills").glob("*/SKILL.md")):
                # only handoff-normalized content can change; compare all
                roots.append(p)
            seen = set()
            for gp in GENERATED_FILES + [str(p.relative_to(ws)) for p in roots]:
                rel = gp if isinstance(gp, str) else gp
                if rel in seen:
                    continue
                seen.add(rel)
                tp = ws / rel
                rp = ROOT / rel
                if not rp.is_file():
                    issues.append(f"missing generated file {rel} (run --apply)")
                elif tp.read_text(encoding="utf-8", errors="ignore") != rp.read_text(encoding="utf-8", errors="ignore"):
                    issues.append(f"generated drift: {rel} (run --apply)")
            gen_cmd_dir = tmp / "xdg" / "opencode" / "commands"
            cmd_issues, note = check_commands(gen_cmd_dir, ws)
            issues += cmd_issues
            # sub-checks
            r = run([sys.executable, str(ROOT / "scripts" / "check_interconnect.py")], cwd=ROOT)
            if r.returncode != 0:
                issues.append("check_interconnect failed: " + (r.stdout.strip().splitlines()[0] if r.stdout.strip() else r.stderr.strip()))
    if issues:
        # de-duplicate preserving order
        seen = set()
        uniq = [x for x in issues if not (x in seen or seen.add(x))]
        print(f"HARMONIZE CHECK FAILED ({len(uniq)} issue(s)):")
        for x in uniq[:80]:
            print("  -", x)
        print("FIX: python3 scripts/harmonize_skills.py --apply   (then re-run --check and the gates)")
        return 1
    names = skill_names()
    cats = json.loads((ROOT / "categories.json").read_text(encoding="utf-8"))["categories"]
    print(f"HARMONIZE CHECK OK: skills={len(names)} categories={len(cats)} "
          f"parts={len(PARTS)} commands={len(generated_command_names())} "
          f"docs=in-sync handoffs=in-sync")
    return 0


def apply(retire_stale=False):
    issues = validate_frontmatter()
    if issues:
        print(f"HARMONIZE APPLY BLOCKED ({len(issues)} frontmatter issue(s)):")
        for x in issues:
            print("  -", x)
        return 1
    env = os.environ.copy()
    # apply in the real repo (real XDG/HOME, so commands go to the harness dir)
    logs, err = run_builders(ROOT, env, apply_mode=True)
    for script, rc, out, er in logs:
        if rc != 0:
            print(f"FAIL {script}: {er or out}")
    if err:
        return 1
    if retire_stale:
        moved = retire_stale_commands()
        if moved:
            print("retired stale commands:", ", ".join(moved))
    print(f"HARMONIZE APPLIED: skills={len(skill_names())} -> generated surfaces and commands refreshed")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Integrate and verify every skill across all AIYZEN surfaces.")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--check", action="store_true", help="verify all derived surfaces in a throwaway copy (default)")
    g.add_argument("--apply", action="store_true", help="regenerate all derived surfaces and commands")
    ap.add_argument("--retire-stale", action="store_true", help="with --apply, move stale generated commands to a retired dir")
    a = ap.parse_args()
    if a.apply:
        return apply(retire_stale=a.retire_stale)
    return check()


if __name__ == "__main__":
    sys.exit(main())

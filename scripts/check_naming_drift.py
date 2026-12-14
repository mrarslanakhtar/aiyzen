#!/usr/bin/env python3
"""Catch naming drift before it reaches a report or a vault.

Rules:
  report primary file  <slug>_p<sev>.md   (never report.md, submission.md,
                                          description.md, REPORT.md)
  vault                <directory_name>_obsidian_vault, isolated
  shared vault         never one vault for several projects

Exit 1 when a line uses an old name outside an explicit "never/forbidden/legacy"
sentence. This is a prose linter for skills and scripts, not a report checker.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
REPORT = re.compile(r"(?<![\w-])(report\.md|submission\.md|SUBMISSION\.md|description\.md|REPORT\.md)(?![\w-])")
SHARED = ("merge older ones into the shared vault",)
LEGACY_VAULT = re.compile(r"\b(?!aiyzen-)[a-z0-9][a-z0-9_-]*-vault\b")
ALLOW = ("never", "forbidden", "forbid", "not a file", "legacy", "defect",
         "rename", "refuse", "old default", "template", "do not", "no report",
         "not `", "instead", "forbid")


def allowed(path, line):
    low = line.lower()
    if any(w in low for w in ALLOW):
        return True
    if "FORBIDDEN" in line or "forbidden" in low:
        return True
    # the vault skill must be able to name the forbidden parent as an example
    if path.parent.name == "obsidian-memory" and "Documents/Obsidian/Main" in line:
        return True
    if "SHARED" in line:
        return True
    # state artifact path (state/tests/<skill>/report.md) is not a report deliverable
    if "state/tests/" in line or '"tests"' in line or "tests/" in line:
        return True
    return False


def files():
    for p in (ROOT / "skills").glob("*/SKILL.md"):
        yield p
    for p in (ROOT / "skills").glob("*/references/*.md"):
        yield p
    for p in (ROOT / "skills").glob("*/templates/*.md"):
        yield p
    for p in (ROOT / "scripts").glob("*.py"):
        if p.name not in ("check_naming_drift.py", "check_description.py") and not p.is_symlink():
            yield p


def main():
    hits = []
    for p in files():
        text = p.read_text(encoding="utf-8", errors="replace")
        for i, line in enumerate(text.splitlines(), 1):
            if REPORT.search(line) and not allowed(p, line):
                hits.append(f"{p.relative_to(ROOT)}:{i}: old report name: {line.strip()[:120]}")
            if any(s in line for s in SHARED) and not allowed(p, line):
                hits.append(f"{p.relative_to(ROOT)}:{i}: shared vault: {line.strip()[:120]}")
            if ("<engagement>/vault" in line or "Documents/Obsidian/Main" in line) and not allowed(p, line):
                hits.append(f"{p.relative_to(ROOT)}:{i}: old vault form: {line.strip()[:120]}")
            if LEGACY_VAULT.search(line) and not allowed(p, line):
                hits.append(f"{p.relative_to(ROOT)}:{i}: legacy vault name: {line.strip()[:120]}")
    if hits:
        print(f"naming drift: {len(hits)}")
        for h in hits:
            print(" ", h)
        return 1
    print("naming drift: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())

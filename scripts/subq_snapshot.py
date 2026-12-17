#!/usr/bin/env python3
"""subq_snapshot.py - build the canonical situation snapshot the SubQ council reads.

One deterministic text artifact from the whole campaign: the state files (leads, findings,
escalations, chains, graphs), the vault (Brain notes, Work Hub, Targets, Leads, Findings,
Chains, Escalation, Root Causes, Sessions), and the full 188-skill catalogue from
categories.json. The same text and the same sha256 (`snapshot_id`) are what both SubQ
models see: the long-context Savant reads it whole, and the Snap decision receives the
candidate shortlist built from it, linked by the same snapshot_id.

    python3 subq_snapshot.py [--project DIR] [--vault DIR] [--state-dir DIR] [--json]
"""
import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_CHARS = int(os.environ.get("SUBQ_SNAPSHOT_MAX_CHARS", "6000000"))
PER_FILE = int(os.environ.get("SUBQ_SNAPSHOT_PER_FILE", "500000"))
MAX_STATE_FILE = 2 * 1024 * 1024
MAX_VAULT_FILE = 2 * 1024 * 1024

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build",
             ".pytest_cache", ".mypy_cache", ".ruff_cache", ".idea", ".stale", "subq"}

# Secret redaction before the snapshot is stored/hashed/sent to the SubQ API. Conservative:
# obvious secrets only (private keys, JWTs, known token prefixes, auth/cookie headers, long
# Bearer/Basic credentials). Evidence (hashes, MD5s, emails, status bodies) stays intact.
_SECRET_PATTERNS = [
    ("private_key", re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----", re.S)),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{6,}\b")),
    ("token_prefix", re.compile(r"\b(?:sk-(?:proj-)?[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{20,}|AKIA[0-9A-Z]{16})\b")),
]
_HEADER_RE = re.compile(r"(?im)^(\s*(?:authorization|cookie|set-cookie|x-api-key|x-auth-token)\s*:\s*)[^\r\n]+$")
_BEARER_RE = re.compile(r"(?i)\b(Bearer)\s+[A-Za-z0-9._~+/=-]{20,}")
_BASIC_RE = re.compile(r"(?i)\b(Basic)\s+[A-Za-z0-9+/]{16,}={0,2}(?![A-Za-z0-9+/=])")


def redact_secrets(text):
    """Mask obvious secrets; returns (redacted_text, count). Deterministic."""
    n = 0
    for _label, rx in _SECRET_PATTERNS:
        text, k = rx.subn("[REDACTED]", text)
        n += k
    text, k = _HEADER_RE.subn(lambda m: m.group(1) + "[REDACTED]", text)
    n += k
    text, k = _BEARER_RE.subn(lambda m: m.group(1) + " [REDACTED]", text)
    n += k
    text, k = _BASIC_RE.subn(lambda m: m.group(1) + " [REDACTED]", text)
    n += k
    return text, n


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _inside(base, path):
    """True when path (symlinks resolved) sits inside base. Project isolation gate."""
    if not path:
        return False
    b = os.path.realpath(base)
    p = os.path.realpath(path)
    return p == b or p.startswith(b + os.sep)


def _campaign_cfg(project):
    for sd in ("state", "07_state"):
        for name in ("aiyzen.json", "campaign.json"):
            p = os.path.join(project, sd, name)
            if os.path.isfile(p):
                try:
                    return json.loads(open(p, encoding="utf-8").read())
                except Exception:
                    continue
    return {}


def find_dirs(project, state_dir=None, vault_dir=None):
    """Resolve the state dir and the vault of ONE project; never another project's paths."""
    project = os.path.realpath(os.path.abspath(os.path.expanduser(project)))
    target = os.path.basename(project.rstrip("/"))
    cfg = _campaign_cfg(project)

    if state_dir:
        state_dir = os.path.realpath(os.path.abspath(os.path.expanduser(state_dir)))
        if not _inside(project, state_dir):
            state_dir = None
    if not state_dir:
        for n in ("state", "07_state"):
            p = os.path.join(project, n)
            if os.path.isdir(p) and _inside(project, p):
                state_dir = p
                break

    if vault_dir:
        vault_dir = os.path.realpath(os.path.abspath(os.path.expanduser(vault_dir)))
        if not _inside(project, vault_dir):
            vault_dir = None
    if not vault_dir:
        cands = []
        cv = cfg.get("vault")
        if isinstance(cv, str) and cv:
            cands.append(cv if os.path.isabs(cv) else os.path.join(project, cv))
        cands += [
            os.path.join(project, "03_vaults", f"{target}_obsidian_vault"),
            os.path.join(project, f"{target}_obsidian_vault"),
            os.path.join(project, "08_vault"),
            os.path.join(project, "03_vaults"),
            os.path.join(project, "vault"),
        ]
        for c in cands:
            if os.path.isdir(c) and _inside(project, c):
                vault_dir = c
                break
    if not vault_dir:
        # only project-local dirs: a sibling/global vault is never defaulted into this campaign
        for root, dirs, _names in os.walk(project):
            dirs[:] = sorted(d for d in dirs if not os.path.islink(os.path.join(root, d))
                             and d not in SKIP_DIRS)
            for d in dirs:
                if d.endswith("_obsidian_vault"):
                    p = os.path.join(root, d)
                    if _inside(project, p):
                        vault_dir = p
                        break
            if vault_dir:
                break
    if not vault_dir:
        for n in sorted(os.listdir(project)):
            p = os.path.join(project, n)
            if os.path.isdir(p) and not os.path.islink(p) and "vault" in n.lower() and _inside(project, p):
                vault_dir = p
                break
    return state_dir, vault_dir


def _read_text(path, limit):
    try:
        if os.path.getsize(path) > limit:
            return None
        b = open(path, "rb").read()
    except OSError:
        return None
    if b"\0" in b:
        return None
    return b.decode("utf-8", "replace")


def _walk(base, exts=None):
    out = []
    for root, dirs, names in os.walk(base):
        # never cross into a symlinked directory (project isolation: no other project's files)
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith(".git")
                         and not os.path.islink(os.path.join(root, d)))
        for n in sorted(names):
            p = os.path.join(root, n)
            if os.path.islink(p) and not _inside(base, p):
                continue  # a file symlink pointing out of this project is never read
            rel = os.path.relpath(p, base)
            if exts and not n.lower().endswith(exts):
                continue
            if ".bak" in n or n.endswith("~"):
                continue
            out.append((rel, p))
    return out


def _vault_priority(rel):
    low = rel.lower()
    order = ["brain/", "work hub", "targets/", "leads/", "findings/", "chains/",
             "escalation/", "root causes/", "hypotheses/", "evidence/", "reports/",
             "sessions/", "skills/", "assets/", "identities/", "scope/"]
    for i, key in enumerate(order):
        if low.startswith(key) or ("/" + key) in ("/" + low):
            return i
    return len(order)


def skill_catalogue():
    """One compact line per skill from categories.json + SKILL.md frontmatter."""
    cat_path = os.path.join(ROOT, "categories.json")
    if not os.path.isfile(cat_path):
        return "", 0
    try:
        cats = json.loads(open(cat_path, encoding="utf-8").read()).get("categories", [])
    except Exception:
        return "", 0
    lines = ["# SKILL CATALOGUE (categories.json + skill descriptions)"]
    n = 0
    for c in cats:
        lines.append(f"\n## {c.get('id')} - {c.get('label')} (entry: {c.get('entry')})")
        for name in c.get("skills", []):
            desc = ""
            sk = os.path.join(ROOT, "skills", name, "SKILL.md")
            try:
                txt = open(sk, encoding="utf-8").read()
                if txt.startswith("---"):
                    fm = txt.split("---", 2)[1]
                    for ln in fm.splitlines():
                        if ln.startswith("description:"):
                            desc = ln.split(":", 1)[1].strip().strip('"').strip("'")
                            break
            except OSError:
                pass
            desc = " ".join(desc.split())[:160]
            lines.append(f"- {name}: {desc}")
            n += 1
    return "\n".join(lines), n


def build(project, vault_dir=None, state_dir=None, max_chars=None):
    project = os.path.realpath(os.path.abspath(os.path.expanduser(project)))
    state_dir, vault_dir = find_dirs(project, state_dir, vault_dir)
    max_chars = max_chars or MAX_CHARS
    budget = max_chars

    skills_text, skills_n = skill_catalogue()
    parts = []
    # NOTE: no volatile timestamp in the text: snapshot_id must change only when the
    # campaign state (files) changes, so an unchanged tick is a hash-equal no-op.
    head = [f"# AIYZEN SUBQ COUNCIL SNAPSHOT",
            f"project: {os.path.basename(project)}",
            f"project_path: {project}",
            f"state_dir: {os.path.relpath(state_dir, project) if state_dir else 'none'}",
            f"vault_dir: {os.path.relpath(vault_dir, project) if vault_dir else 'none'}",
            f"skills: {skills_n}",
            "scope: this snapshot holds ONE project only (state + vault of the "
            "project above); the skill catalogue is the shared read-only AIYZEN catalogue"]
    parts.append("\n".join(head))
    budget -= len(parts[0])

    files_count = 0
    state_files = []
    if state_dir and os.path.isdir(state_dir):
        for rel, path in _walk(state_dir):
            txt = _read_text(path, MAX_STATE_FILE)
            if txt is None:
                continue
            state_files.append((rel, txt))
        sec = ["\n# STATE (" + os.path.relpath(state_dir, project) + ")"]
        for rel, txt in state_files:
            if budget <= 0:
                sec.append("... state truncated by snapshot budget ...")
                break
            chunk = f"\n--- FILE {os.path.relpath(os.path.join(state_dir, rel), project)} ---\n{txt[:PER_FILE]}\n"
            sec.append(chunk)
            budget -= len(chunk)
            files_count += 1
        parts.append("".join(sec))

    vault_files = 0
    if vault_dir and os.path.isdir(vault_dir):
        rels = _walk(vault_dir, exts=(".md", ".json", ".txt", ".tsv", ".jsonl"))
        rels.sort(key=lambda rp: (_vault_priority(rp[0]), rp[0]))
        sec = ["\n# VAULT (" + os.path.relpath(vault_dir, project) + ")"]
        for rel, path in rels:
            # never snapshot the council's own output (the Brain note it rewrites each round):
            # otherwise the hash would change every tick and the no-op gate would never hold.
            if os.path.basename(path) == "SubQ Council.md" and \
                    os.path.basename(os.path.dirname(path)) == "Brain":
                continue
            txt = _read_text(path, MAX_VAULT_FILE)
            if txt is None:
                continue
            if budget <= 0:
                sec.append("... vault truncated by snapshot budget ...")
                break
            chunk = f"\n--- FILE {os.path.relpath(path, project)} ---\n{txt[:PER_FILE]}\n"
            sec.append(chunk)
            budget -= len(chunk)
            files_count += 1
            vault_files += 1
        parts.append("".join(sec))

    if skills_text and len(skills_text) <= max(budget, 200000):
        parts.append("\n" + skills_text)
        budget -= len(skills_text)

    text = "\n".join(parts) + "\n"
    text, redactions = redact_secrets(text)
    snap_id = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return {
        "snapshot_id": snap_id,
        "project": project,
        "generated_at": now_iso(),
        "state_dir": state_dir,
        "vault_dir": vault_dir,
        "chars": len(text),
        "redactions": redactions,
        "files": files_count,
        "vault_files": vault_files,
        "skills": skills_n,
        "text": text,
    }


def write_snapshot(state_dir, snap):
    subq = os.path.join(state_dir, "subq")
    os.makedirs(subq, exist_ok=True)
    txt_path = os.path.join(subq, "snapshot.txt")
    with open(txt_path, "w", encoding="utf-8") as fh:
        fh.write(snap["text"])
    meta = {k: snap[k] for k in ("snapshot_id", "project", "generated_at", "state_dir",
                                 "vault_dir", "chars", "files", "vault_files", "skills",
                                 "redactions")}
    with open(os.path.join(subq, "snapshot.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)
    return txt_path, meta


def main():
    ap = argparse.ArgumentParser(description="Build the canonical SubQ council snapshot")
    ap.add_argument("--project", default=os.getcwd())
    ap.add_argument("--vault")
    ap.add_argument("--state-dir")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--write", action="store_true", help="write snapshot.txt/json under <state>/subq/")
    a = ap.parse_args()
    snap = build(a.project, a.vault, a.state_dir)
    out = {"snapshot_id": snap["snapshot_id"], "project": snap["project"],
           "chars": snap["chars"], "files": snap["files"],
           "vault_files": snap["vault_files"], "skills": snap["skills"],
           "redactions": snap.get("redactions", 0),
           "state_dir": snap["state_dir"], "vault_dir": snap["vault_dir"]}
    if a.write and snap["state_dir"]:
        path, _ = write_snapshot(snap["state_dir"], snap)
        out["snapshot_file"] = path
    print(json.dumps(out) if a.json else
          f"subq snapshot {snap['snapshot_id'][:12]} | {snap['chars']:,} chars | "
          f"{snap['files']} files | {snap['skills']} skills | {snap['project']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

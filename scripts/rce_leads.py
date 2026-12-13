#!/usr/bin/env python3
"""Collect file-write candidates from the corpus and the Obsidian hub.

A file-write candidate is any endpoint that names a file, path, extension,
directory, log file, export, import, upload, template, cache or archive. The
candidate is a lead even when the write looks inert (for example a .txt log),
because the consumer of that path is the real target.

Usage:
  python3 scripts/rce_leads.py --dir ~/recon/TARGET
  python3 scripts/rce_leads.py --dir ~/recon/TARGET --vault ~/TARGET-vault
  python3 scripts/rce_leads.py --dir ~/recon/TARGET --write

Writes state/rce/leads.jsonl. No network calls.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

URL_FILES = (
    "urls/clean.txt", "urls/all.txt", "mine/urls.txt", "mine/params.txt",
    "historical/urls.clean.txt", "historical/artex/urls.clean.txt",
    "state/historical/merged-leads.jsonl", "state/historical/leads.jsonl",
    "state/historical/artex-leads.jsonl", "historical/merged/urls.clean.txt",
    "historical/legacy.tsv", "historical/sources.tsv",
)
WRITE_RE = re.compile(
    r"upload|attach|import|export|logfile|log_file|filename|file_name|filepath|file_path|"
    r"path=|dir=|folder|extension|template|cache|compile|backup|restore|download|"
    r"write|save|convert|render|pdf|zip|archive|avatar|image|media|document|report|snapshot",
    re.I,
)
CLASS_RULES = (
    (r"upload|attach|import", "hunt-file-upload", "file upload"),
    (r"path=|filepath|file_path|filename|file_name|logfile|log_file|dir=|folder|extension", "hunt-rce", "path or extension control"),
    (r"template|render|pdf|snapshot|convert", "hunt-ssti", "template or renderer"),
    (r"export|backup|archive|zip", "hunt-rce", "archive or export write"),
    (r"cache|compile", "hunt-rce", "cache or compile write"),
)


def urls_from_file(path):
    out = []
    if not os.path.isfile(path):
        return out
    for line in open(path, encoding="utf-8", errors="replace"):
        line = line.strip()
        if not line:
            continue
        if line.startswith("{"):
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            for k in ("endpoint", "url", "request", "next_test"):
                v = d.get(k)
                if isinstance(v, str):
                    out += re.findall(r"https?://[^\s'\"<>)]+", v)
        else:
            out += re.findall(r"https?://[^\s'\"<>)]+", line)
    return out


def urls_from_vault(vault):
    out = []
    root = Path(vault)
    if not root.is_dir():
        return out
    for p in root.rglob("*.md"):
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        out += re.findall(r"https?://[^\s'\"<>)\]]+", text)
    return out


def classify(url):
    for pat, skill, label in CLASS_RULES:
        if re.search(pat, url, re.I):
            return skill, label
    return "hunt-rce", "write surface"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--vault", default="")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()

    d = os.path.abspath(os.path.expanduser(a.dir))
    if not os.path.isdir(d):
        print(f"target dir not found: {d}", file=sys.stderr)
        return 2

    seen, rows = set(), []
    sources = [(rel, urls_from_file(os.path.join(d, rel))) for rel in URL_FILES]
    if a.vault:
        sources.append((f"vault:{a.vault}", urls_from_vault(a.vault)))

    for source, urls in sources:
        for u in urls:
            if not WRITE_RE.search(u):
                continue
            skill, label = classify(u)
            key = (u, skill)
            if key in seen:
                continue
            seen.add(key)
            rows.append({
                "id": f"R{len(rows) + 1:04d}",
                "source": source,
                "endpoint": u,
                "signal": label,
                "class": "file-write",
                "next_skill": skill,
                "next_test": "identify the consumer of this path, then control the extension, path and content",
                "success": "the written file is executed, parsed as a template, or read by a more privileged consumer",
                "priority": 0 if skill == "hunt-rce" else 1,
            })

    print(f"file-write leads: {len(rows)}")
    for r in rows[:20]:
        print(f"  {r['id']} {r['next_skill']:18} {r['endpoint'][:100]}")
    if a.write:
        out = os.path.join(d, "state/rce/leads.jsonl")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with open(out, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
        print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

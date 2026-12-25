#!/usr/bin/env python3
"""Lint an ARTEX task's goal list against the artex-task-builder goal standard.

Flags the shapes that slipped in practice:
  - bookkeeping: "close or escalate every urgent X lead", "triage the N leads",
    "sample the next N", "rebuild the ... ledger" without an evidenced outcome
  - host-only: names a host but no concrete route/path/param
  - multi-outcome: two or more alternatives joined by "or"
  - no-control: no control wording
  - no-oracle: no "success =" clause
  - missing/unknown skill marker (vulnclass)
  - duplicate texts

The [URGENT] prefix (reward-anchor goals) is accepted before the verb.

Usage:
  python3 lint_goals.py --task 9 [--url http://127.0.0.1:8787] \
      [--token-file ~/.artex/token] [--skills-root <dir>]... [--json out.json]
Exit code 1 when any violation is found, 0 when clean.
"""
import argparse
import collections
import json
import os
import re
import urllib.request

VERB = re.compile(r"(?i)^(prove|deliver|triage|chain|close|rebuild|inventory|map|rank|drive|build|turn|convert|hunt|enumerate|trace|replay|break|extract|test|normalize)\b")
URGENT_PREFIX = re.compile(r"^\[URGENT\]\s*")
BOOK = re.compile(r"(?i)close or escalate every urgent|sample the next|verdict row|per tested surface|typed row per|triage the \d|rebuild the \w+ ledger(?!.*success)|monitor the")
ROUTE = re.compile(r"(/[\w.\-/*{}\[\]:]+|wss?://\S+/\S+|\?[a-z_]+=|\.json|\.apk|\.ipa|/mcp\b|:[0-9]{2,5}\b"
                   r"|\beth_[a-zA-Z]+|\b(query|mutation|subscription)\s+\w+|\b(GET|POST|PUT|PATCH|DELETE|OPTIONS|HEAD)\b)")
CTRL = re.compile(r"(?i)control")
ORACLE = re.compile(r"(?i)success\s*=")
ALT = re.compile(r"(?i)\bor\b")


def load_skills(roots):
    s = set()
    for r in roots:
        if os.path.isdir(r):
            s.update(d for d in os.listdir(r) if os.path.isdir(os.path.join(r, d)))
    return s


def fetch(url, task, token):
    req = urllib.request.Request(f"{url}/api/tasks/{task}/goals",
                                 headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=120) as r:
        d = json.load(r)
    return d.get("goals") or d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--url", default="http://127.0.0.1:8787")
    ap.add_argument("--token-file", default=os.path.expanduser("~/.artex/token"))
    ap.add_argument("--skills-root", action="append", default=None)
    ap.add_argument("--json", default=None)
    args = ap.parse_args()
    roots = args.skills_root or [
        os.path.expanduser("~/arsenal-skills/skills"),
        os.path.expanduser("~/.config/opencode/skills"),
        os.path.expanduser("~/huntai/.claude/skills"),
    ]
    skills = load_skills(roots)
    token = open(os.path.expanduser(args.token_file)).read().strip()
    goals = fetch(args.url, args.task, token)

    dup = collections.Counter(g.get("text", "").strip() for g in goals)
    violations = []
    for g in goals:
        t = (g.get("text") or "").strip()
        vc = g.get("vulnclass")
        flags = []
        if not VERB.match(URGENT_PREFIX.sub("", t, count=1)):
            flags.append("no-verb")
        if BOOK.search(t):
            flags.append("bookkeeping")
        if not ROUTE.search(t):
            flags.append("host-only")
        if not CTRL.search(t):
            flags.append("no-control")
        if not ORACLE.search(t):
            flags.append("no-oracle")
        if len(ALT.findall(t)) >= 2 and not CTRL.search(t):
            flags.append("multi-outcome")
        if not vc:
            flags.append("missing-skill")
        elif skills and vc not in skills:
            flags.append("unknown-skill:" + str(vc))
        if dup[t] > 1:
            flags.append("duplicate")
        if flags:
            violations.append({"id": g.get("id"), "vulnclass": vc, "flags": flags,
                               "text": t[:160]})
    print(f"goals={len(goals)} violations={len(violations)}")
    for v in violations:
        print(f"  {v['id']} [{','.join(v['flags'])}] {v['text'][:110]}")
    if args.json:
        json.dump({"goals": len(goals), "violations": violations}, open(args.json, "w"), indent=2)
    raise SystemExit(1 if violations else 0)


if __name__ == "__main__":
    main()

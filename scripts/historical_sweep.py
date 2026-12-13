#!/usr/bin/env python3
"""Historical sweep planner and prerequisite gate.

The skill exists so a campaign never sweeps only the main domain: every alias,
parent, subsidiary, acquisition and brand root must be in the relation graph
before archived endpoints are collected.

Commands:
  check-tools [--strict]
  gate     --dir <target>
  domains  --dir <target>
  plan     --dir <target> [--out <file>]
  leads    --dir <target> [--write]

No network calls. Plan prints commands; it never executes them.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "skills", "historical-sweep", "tools.json")
REL_PATHS = ("osint/relations.jsonl", "osint/relations.tsv", "recon/relations.jsonl",
             "recon/relations.tsv")
PREREQ = [
    ("osint/relations.jsonl", "osint-footprint", "the org relation graph"),
    ("hosts.txt", "asset-harvest", "the host inventory"),
    ("recon/ledger.tsv", "recon-ledger", "source parity"),
    ("state/disposition.tsv", "host-coverage", "per-host disposition"),
    ("urls/clean.txt", "url-js-harvest", "the live URL baseline"),
    ("state/scope.json", "scope-policy", "the scope contract"),
]
LEAD_RULES = [
    (r"graphql|/gql", "hunt-graphql", "GraphQL"), 
    (r"upload|attach|import|export|file", "hunt-file-upload", "file handling"),
    (r"redirect|return|next|callback|webhook|url=", "hunt-ssrf", "URL fetch"),
    (r"login|oauth|saml|sso|token|jwt|auth", "hunt-auth-bypass", "authentication"),
    (r"admin|internal|debug|actuator|manage|console", "hunt-api-misconfig", "admin surface"),
    (r"/(api|rest|v\d|wt-api|legacy|rpc)/", "hunt-idor", "object access"),
    (r"id=|uid=|user|account|org|tenant|order|invoice|row", "hunt-idor", "object access"),
]


def read_rows(path):
    rows = []
    if path.endswith(".tsv"):
        for line in open(path, encoding="utf-8", errors="replace"):
            cells = line.rstrip("\n").split("\t")
            if len(cells) >= 2:
                rows.append({"domain": cells[0], "related_domain": cells[1],
                             "relation": cells[2] if len(cells) > 2 else "unknown",
                             "source": cells[3] if len(cells) > 3 else "tsv"})
        return rows
    for line in open(path, encoding="utf-8", errors="replace"):
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return rows


def relation_file(d):
    for rel in REL_PATHS:
        p = os.path.join(d, rel)
        if os.path.isfile(p) and os.path.getsize(p) > 0:
            return p
    return None


def domains(d):
    p = relation_file(d)
    if not p:
        return []
    out = []
    for r in read_rows(p):
        for k in ("domain", "root_domain", "related_domain", "related", "target"):
            v = (r.get(k) or "").strip().lower()
            if not v or v in out:
                continue
            v = re.sub(r"^https?://", "", v).split("/")[0].strip(".")
            if v and v not in out:
                out.append(v)
    return out


def gate(d):
    problems = []
    for rel, owner, what in PREREQ:
        p = os.path.join(d, rel)
        if not os.path.isfile(p) or os.path.getsize(p) == 0:
            if rel.startswith("recon/ledger") and os.path.isfile(os.path.join(d, "state/sources.tsv")):
                continue
            problems.append(f"missing {rel} ({what}); run {owner}")
    rp = relation_file(d)
    if not rp:
        problems.append("missing relation graph (osint/relations.jsonl); run osint-footprint before the sweep")
    else:
        rows = read_rows(rp)
        if not rows:
            problems.append(f"{rp} has no relation rows")
        else:
            rel = [r for r in rows if str(r.get("relation", "")).lower() not in ("main", "self")]
            if not rel:
                problems.append("relation graph has only the main domain; aliases, parent, subsidiary and acquisition roots are required (osint-footprint)")
    return problems


def check_tools(strict=False):
    data = json.load(open(TOOLS, encoding="utf-8"))["tools"]
    missing, lines = [], []
    for t in data:
        name, kind, check = t["name"], t["kind"], t.get("check", "")
        ok = False
        if kind == "binary":
            ok = shutil.which(name) is not None
        elif kind == "gui":
            ok = shutil.which(name) is not None
        elif kind in ("python", "api"):
            ok = subprocess.run(["bash", "-lc", check], capture_output=True).returncode == 0
        elif kind == "mcp":
            ok = subprocess.run(["bash", "-lc", check], capture_output=True, timeout=5).returncode == 0
        lines.append(f"{'ok' if ok else 'MISSING':8} {name:16} {kind:7} {t['role']}")
        if not ok and t.get("required"):
            missing.append((name, t.get("install", "")))
    print("\n".join(lines))
    if missing:
        print("\nrequired tools missing:")
        for n, i in missing:
            print(f"  {n}: {i}")
    return 1 if (strict and missing) else 0


def plan(d):
    ds = domains(d)
    out = []
    for dom in ds:
        safe = re.sub(r"[^a-z0-9._-]", "_", dom)
        out.append(f"# {dom}")
        out.append(f"subfinder -d {dom} -all -silent >> historical/subs.txt")
        out.append(f"waymore -i {dom} -mode B -oU historical/raw/{safe}.urls.txt -oR historical/responses/{safe}/")
        out.append(f"waybackurls {dom} >> historical/raw/{safe}.wayback.txt")
        out.append(f"gau {dom} --threads 2 >> historical/raw/{safe}.gau.txt")
        out.append(f"httpx -l historical/subs.txt -silent -rl 2 -c 2 -o historical/live.txt")
        out.append(f"katana -list historical/live.txt -jc -silent -rl 2 -c 2 -d 2 -o historical/live_urls.txt")
        out.append("")
    out += [
        "cat historical/raw/*.urls.txt historical/raw/*.wayback.txt historical/raw/*.gau.txt historical/live_urls.txt 2>/dev/null | anew historical/urls.raw.txt",
        "xnLinkFinder -i historical/responses/ -o historical/links.txt",
        "while read -r u; do jsfetch \"$u\" -f html; done < historical/live_urls.txt > historical/js_rendered.html",
        "cat historical/links.txt historical/js_links.txt 2>/dev/null | anew historical/urls.clean.txt",
    ]
    return ds, out


def leads(d):
    src = os.path.join(d, "historical/urls.clean.txt")
    if not os.path.isfile(src):
        src = os.path.join(d, "historical/links.txt")
    if not os.path.isfile(src):
        return []
    seen, rows = set(), []
    for line in open(src, encoding="utf-8", errors="replace"):
        u = line.strip()
        if not u or u in seen:
            continue
        seen.add(u)
        low = u.lower()
        for pat, skill, cls in LEAD_RULES:
            if re.search(pat, low):
                rows.append({"endpoint": u, "class": cls, "next_skill": skill,
                             "next_test": f"replay {u} anonymously and with two identities; diff the body",
                             "success": "a different object, a mutation, or a fetch the caller should not reach",
                             "priority": 0 if skill == "hunt-idor" else 1})
                break
    return rows


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("check-tools"); p.add_argument("--strict", action="store_true")
    for name in ("gate", "domains", "plan", "leads"):
        p = sub.add_parser(name); p.add_argument("--dir", required=True)
        if name == "plan":
            p.add_argument("--out", default="")
        if name == "leads":
            p.add_argument("--write", action="store_true")
    a = ap.parse_args()

    if a.cmd == "check-tools":
        return check_tools(a.strict)

    d = os.path.abspath(os.path.expanduser(a.dir))
    if not os.path.isdir(d):
        print(f"target dir not found: {d}", file=sys.stderr); return 2

    if a.cmd == "gate":
        problems = gate(d)
        if problems:
            print("historical sweep refused:")
            for p in problems:
                print(" -", p)
            return 1
        print("historical sweep gate: pass")
        print("domains:", ", ".join(domains(d)))
        return 0

    if a.cmd == "domains":
        ds = domains(d)
        print("\n".join(ds))
        return 0 if ds else 1

    if a.cmd == "plan":
        ds, lines = plan(d)
        if not ds:
            print("no related domains in the relation graph", file=sys.stderr); return 1
        text = "\n".join(lines) + "\n"
        if a.out:
            os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
            open(a.out, "w", encoding="utf-8").write(text)
            print(f"plan written to {a.out} for {len(ds)} domains")
        else:
            print(text)
        return 0

    if a.cmd == "leads":
        rows = leads(d)
        if a.write:
            out = os.path.join(d, "state/historical/leads.jsonl")
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, "w", encoding="utf-8") as fh:
                for i, r in enumerate(rows, 1):
                    r["id"] = f"H{i:04d}"
                    fh.write(json.dumps(r) + "\n")
            print(f"wrote {len(rows)} leads to {out}")
        else:
            for r in rows[:20]:
                print(f"{r['endpoint']} -> {r['next_skill']}")
            print(f"total={len(rows)}")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""lead_categorizer.py - background lead classifier. Every lead gets a category
+ verdict on disk + a vault marker so testing targets them first.

    python3 lead_categorizer.py --target kraken            # one pass
    python3 lead_categorizer.py --target kraken --watch 300  # loop every 300s
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

HOME = os.path.expanduser("~")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
RULES = [
    ("sqli", r"select|union|order by|sleep\(|benchmark|sql|quote\(|1=1|or 1"),
    ("xss", r"<script|javascript:|onerror|onload|%3cscript|alert\("),
    ("ssrf", r"url=|uri=|next=|redirect=|target=|dest=|fetch=|image=|webhook|callback|proxy|169\.254|metadata"),
    ("idor", r"/\d+/?$|id=|uuid=|account|user|order|invoice|object|/v\d+/[a-z]+/\d"),
    ("auth", r"auth|login|signin|session|token|oauth|sso|2fa|mfa|otp|password|reset|jwt"),
    ("file", r"upload|download|file=|path=|export|import|attachment|document|avatar"),
    ("cloud", r"s3|bucket|gcs|blob|cloudfront|storage|cdn|firebase|supabase"),
    ("mobile", r"app\.|api/internal|deeplink|/v[0-9]+/|iapi|mobile"),
    ("ai", r"llm|gpt|chat|model|prompt|embedding|rag|vector|mcp|completion|claude|openai"),
    ("secrets", r"\.env|\.config|config\.json|\.db|\.sqlite|\.git|secret|key|token|credential|backup|dump"),
    ("injection", r"search|query|filter=|sort=|q=|input|cmd|exec|template|render|xml|json"),
    ("api", r"/api/|/graphql|/rest|/v[0-9]+/|/ws|/rpc"),
]
COMPILED = [(c, re.compile(p, re.I)) for c, p in RULES] if (re := __import__("re")) else []
DIRECTION = {
 "idor": "gate x-korigin then No session before object; test cross-user with 2 identities; funding account_id pre-auth oracle",
 "sqli": "unauth no signal (enum-validation FPs); re-test only with a session; api/futures params",
 "ssrf": "_next/image allowlisted; test metadata via any fetch tool; gopher/redis on internal",
 "redirect": "id.kraken client-side strict; test OAuth redirect_uri at handler (consent hop)",
 "auth": "needs 1 test account (iapi/pro/funding); DCR consent chain HIGH pending",
 "api": "spec-vs-live diff; 35 security:false pro ops; dual-router funding",
 "file": "upload/export sinks; check authz + path traversal + SVG/XXE",
 "cloud": "dangling S3 rgvuepblhddvxhzg9; origin leaks RFC1918/Tailscale; buckets",
 "secrets": "closed-negative .env/.config/.db; verify only, no re-burn",
 "ai": "DCR->consent HIGH; unauth MCP catalogue; operator gate for consent",
 "mobile": "iapi host gate; proof actions only 4; deeplink cold-start; apps CF-gated",
 "injection": "per-class queues; unauth no signal; re-test with session/headers",
 "xss": "reflection check; CSP; DOM sinks",
 "other": "triage by stack: login->auth, param->injection, upload->file, bucket->cloud, hostname->takeover; then route",
}


def classify(v):
    for c, rx in COMPILED:
        if rx.search(v):
            return c
    return "other"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target")
    ap.add_argument("--base", default=os.path.join(HOME, "recon"))
    ap.add_argument("--watch", type=int, default=0)
    ap.add_argument("--auto", action="store_true", help="every ~/recon campaign")
    a = ap.parse_args()
    if not a.auto and not a.target:
        ap.error("--target required unless --auto")
    if a.auto:
        base=os.path.join(HOME,"recon")
        for name in sorted(os.listdir(base)) if os.path.isdir(base) else []:
            d=os.path.join(base,name)
            if os.path.isdir(d) and os.path.isfile(os.path.join(d,"state","leads.jsonl")):
                run(__import__("types").SimpleNamespace(target=name, base=base))
        return 0
    while True:
        run(a)
        if not a.watch:
            break
        time.sleep(a.watch)
    return 0


def run(a):
    d = os.path.join(os.path.expanduser(a.base), a.target)
    leads_p = os.path.join(d, "state", "leads.jsonl")
    if not os.path.isfile(leads_p):
        print("no leads.jsonl"); return
    seen = set()
    outp = os.path.join(d, "state", "lead_categories.jsonl")
    if os.path.isfile(outp):
        for line in open(outp):
            try: seen.add(json.loads(line)["id"])
            except Exception: pass
    fh = open(outp, "a")
    groups = {}
    n = 0
    for line in open(leads_p, encoding="utf-8", errors="replace"):
        try: l = json.loads(line)
        except Exception: continue
        if l.get("id") in seen: continue
        cat = classify(str(l.get("value", "")) + " " + str(l.get("kind", "")))
        row = {"id": l.get("id"), "value": l.get("value"), "kind": l.get("kind"),
               "category": cat, "owner": l.get("owner"), "priority": l.get("priority", 0),
               "marker": f"cat/{cat}", "direction": DIRECTION.get(cat, DIRECTION["other"]),
               "ts": datetime.now(timezone.utc).isoformat()}
        fh.write(json.dumps(row) + "\n"); seen.add(l.get("id")); n += 1
        with open(os.path.join(d, "state", "lead_directions.jsonl"), "a") as ldf:
            ldf.write(json.dumps({"id": row["id"], "category": cat, "direction": row["direction"]}) + "\n")
        groups.setdefault(cat, []).append(row)
    fh.close()
    # vault marker note (grouped, pointer to disk)
    _real = os.path.realpath(d)
    _proj = os.path.dirname(_real)
    _canon = os.path.join(_proj, "03_vaults", f"{a.target}_obsidian_vault")
    V = _canon if os.path.isdir(_canon) else os.path.join(d, "03_vaults", f"{a.target}_obsidian_vault")
    if os.path.isdir(V):
        tdir = os.path.join(V, "Targets", a.target)
        os.makedirs(tdir, exist_ok=True)
        # render from the FULL state file (never empty on a no-op rerun)
        full = {}
        _cf = os.path.join(d, "state", "lead_categories.jsonl")
        if os.path.isfile(_cf):
            for _ln in open(_cf, encoding="utf-8", errors="replace"):
                try:
                    _r = json.loads(_ln)
                except Exception:
                    continue
                full.setdefault(_r.get("category", "other"), []).append(_r)
        lines = ["---", f"target: {a.target}", "type: index", "tags: [leads, categories, testing]", "---", "",
                 f"# {a.target} lead categories (testing order)", "",
                 f"Source: `state/lead_categories.jsonl` · total {sum(len(v) for v in full.values())} · new this pass: {n}", ""]
        for cat in sorted(full, key=lambda c: -len(full[c])):
            lines.append(f"## {cat} ({len(full[cat])})")
            lines.append(f"_Direction: {DIRECTION.get(cat, DIRECTION['other'])}_")
            for r in sorted(full[cat], key=lambda x: -(x.get("priority", 0) or 0))[:80]:
                lines.append(f"- [P{r.get('priority', 0)}] `{str(r.get('value',''))[:80]}` -> {r.get('owner','')}  <!-- cat/{cat} -->")
            lines.append("")
        open(os.path.join(tdir, "Leads Categories.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"lead_categorizer: +{n} categorized; groups={ {k: len(v) for k,v in groups.items()} }")


if __name__ == "__main__":
    sys.exit(main())

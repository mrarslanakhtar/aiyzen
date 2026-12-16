#!/usr/bin/env python3
"""lead_categorizer.py - background lead classifier. Every lead gets a category
+ verdict on disk + a vault marker so testing targets them first.

    python3 lead_categorizer.py --target acme            # one pass
    python3 lead_categorizer.py --target acme --watch 300  # loop every 300s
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
import re as _re
# urgency = what a tester should open FIRST regardless of category
URGENT_RULES = [
    (_re.compile(r"oauth|authorize|consent|client_id|redirect_uri", _re.I), 40, "oauth/dcr chain"),
    (_re.compile(r"admin|internal|/api/internal|actuator|debug|swagger|openapi", _re.I), 30, "privileged/internal surface"),
    (_re.compile(r"graphql|/mcp|rpc|ws://|wss://", _re.I), 25, "rich API surface"),
    (_re.compile(r"upload|export|download|attachment|import", _re.I), 20, "file sink"),
    (_re.compile(r"token|jwt|session|refresh|otp|mfa|password|reset", _re.I), 20, "identity primitive"),
    (_re.compile(r"s3|bucket|firebase|supabase|storage|backup|dump|\.env|\.git", _re.I), 20, "storage/secret surface"),
    (_re.compile(r"redirect|callback|webhook|url=|uri=|next=", _re.I), 15, "redirect/ssrf primitive"),
    (_re.compile(r"pay|fund|withdraw|transfer|deposit|balance|wallet|order|invoice", _re.I), 15, "money path"),
    (_re.compile(r"uat|staging|dev\.|sandbox|test\.", _re.I), 10, "lower-trust environment"),
]


def urgency(v, kind=""):
    text = f"{v} {kind}"
    score, why = 0, []
    for rx, pts, label in URGENT_RULES:
        if rx.search(text):
            score += pts
            why.append(label)
    return score, "; ".join(why)
DIRECTION = {
 "idor": "gate x-korigin then No session before object; test cross-user with 2 identities; funding account_id pre-auth oracle",
 "sqli": "unauth no signal (enum-validation FPs); re-test only with a session; api params",
 "ssrf": "_next/image allowlisted; test metadata via any fetch tool; gopher/redis on internal",
 "redirect": "client-side strictness varies; test OAuth redirect_uri at the handler (consent hop)",
 "auth": "needs 1 test account; DCR consent chain is a HIGH candidate",
 "api": "spec-vs-live diff; 35 security:false pro ops; dual-router funding",
 "file": "upload/export sinks; check authz + path traversal + SVG/XXE",
 "cloud": "dangling S3/buckets; origin leaks RFC1918; verify each hit",
 "secrets": "closed-negative .env/.config/.db; verify only, no re-burn",
 "ai": "DCR->consent HIGH; unauth MCP catalogue; operator gate for consent",
 "mobile": "api host gate; proof actions; deeplink cold-start; apps behind CDN",
 "injection": "per-class queues; unauth no signal; re-test with session/headers",
 "xss": "reflection check; CSP; DOM sinks",
 "other": "triage by stack: login->auth, param->injection, upload->file, bucket->cloud, hostname->takeover; then route",
}


def classify(v):
    for c, rx in COMPILED:
        if rx.search(v):
            return c
    return "other"


def _prio(x):
    """priority may be an int or a numeric string - never crash on it."""
    try:
        return int(float(x.get("priority") or 0))
    except (TypeError, ValueError):
        return 0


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
        us, uw = urgency(str(l.get("value", "")), str(l.get("kind", "")))
        row = {"id": l.get("id"), "value": l.get("value"), "kind": l.get("kind"),
               "category": cat, "owner": l.get("owner"), "priority": l.get("priority", 0),
               "urgency": us, "urgent": us >= 60, "urgent_why": uw,
               "marker": f"cat/{cat}", "direction": DIRECTION.get(cat, DIRECTION["other"]),
               "ts": datetime.now(timezone.utc).isoformat()}
        fh.write(json.dumps(row) + "\n"); seen.add(l.get("id")); n += 1
        with open(os.path.join(d, "state", "lead_directions.jsonl"), "a") as ldf:
            ldf.write(json.dumps({"id": row["id"], "category": cat, "direction": row["direction"]}) + "\n")
        groups.setdefault(cat, []).append(row)
    fh.close()
    # backfill urgency into the state file once (atomic rewrite)
    _cf0 = os.path.join(d, "state", "lead_categories.jsonl")
    if os.path.isfile(_cf0):
        need = False
        with open(_cf0, encoding="utf-8", errors="replace") as _f:
            for _i, _ln in enumerate(_f):
                if _i > 50:
                    break
                if '"urgency"' not in _ln:
                    need = True
                    break
        if need:
            _tmpf = _cf0 + ".tmp"
            done = 0
            with open(_cf0, encoding="utf-8", errors="replace") as _src, open(_tmpf, "w", encoding="utf-8") as _dst:
                for _ln in _src:
                    try:
                        _r = json.loads(_ln)
                    except Exception:
                        continue
                    us, uw = urgency(str(_r.get("value", "")), str(_r.get("kind", "")))
                    _r["urgency"], _r["urgent"], _r["urgent_why"] = us, us >= 60, uw
                    _dst.write(json.dumps(_r) + "\n")
                    done += 1
            os.replace(_tmpf, _cf0)
            print(f"urgency backfilled: {done} rows")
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
        allrows = [r for v in full.values() for r in v]
        for r in allrows:
            if "urgency" not in r:
                us, uw = urgency(str(r.get("value", "")), str(r.get("kind", "")))
                r["urgency"], r["urgent"], r["urgent_why"] = us, us >= 60, uw
        _seen_u = {}
        for r in allrows:
            if not r.get("urgent"):
                continue
            k = _re.sub(r"\s*\[[^\]]*\]", "", str(r.get("value", ""))).strip().lower()
            k = _re.sub(r":\d+$", "", k).split("/")[0]
            if k not in _seen_u or (r.get("urgency") or 0) > (_seen_u[k].get("urgency") or 0):
                _seen_u[k] = r
        urg = sorted(_seen_u.values(), key=lambda x: (-(x.get("urgency") or 0), -(x.get("priority") or 0)))
        lines = ["---", f"target: {a.target}", "type: index", "tags: [leads, categories, testing, urgent]", "---", "",
                 f"# {a.target} lead categories (testing order)", "",
                 f"Source: `state/lead_categories.jsonl` · total {len(allrows)} · urgent {len(urg)} · new this pass: {n}", ""]
        if urg:
            lines.append(f"## URGENT FIRST ({len(urg)})")
            lines.append("_Open these before the class buckets._")
            for r in urg[:100]:
                lines.append(f"- **U{r.get('urgency')}** [P{r.get('priority',0)}] `{str(r.get('value',''))[:90]}` -> {r.get('owner','')}  <!-- cat/{r.get('category','other')} --> `{r.get('urgent_why','')}`")
            lines.append("")
        for cat in sorted(full, key=lambda c: -len(full[c])):
            lines.append(f"## {cat} ({len(full[cat])})")
            lines.append(f"_Direction: {DIRECTION.get(cat, DIRECTION['other'])}_")
            for r in sorted(full[cat], key=lambda x: (-(1 if x.get("urgent") else 0), -(x.get("urgency") or 0), -_prio(x)))[:80]:
                tag = f"U{r.get('urgency')} " if r.get("urgent") else ""
                lines.append(f"- {tag}[P{r.get('priority', 0)}] `{str(r.get('value',''))[:80]}` -> {r.get('owner','')}  <!-- cat/{cat} -->")
            lines.append("")
        open(os.path.join(tdir, "Leads Categories.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"lead_categorizer: +{n} categorized; groups={ {k: len(v) for k,v in groups.items()} }")


if __name__ == "__main__":
    sys.exit(main())

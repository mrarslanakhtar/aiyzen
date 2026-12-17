#!/usr/bin/env python3
"""Read the operator's Bugcrowd Hacker API: submissions, state, activity.

The token is never printed. It is resolved from the environment first
(`HACKER_API_TOKEN`, then `BUGCROWD_API_TOKEN`) and otherwise from the shell rc
files (`~/.bashrc`, `~/.bash_profile`, `~/.profile`). The header value must read
`Token <uuid>`; a raw token is normalized to that shape.

Read only. This script never files, comments, votes or changes anything on
Bugcrowd. The operator files and the operator decides; the harness records.

Usage:
    bugcrowd_submissions.py engagements [--all] [--pages N] [--json]
    bugcrowd_submissions.py list [--engagement ID] [--state S] [--severity S]
                                 [--needs-action] [--pages N] [--json]
    bugcrowd_submissions.py show <submission-id> [--json]
    bugcrowd_submissions.py export --out FILE [--details] [--json]
    bugcrowd_submissions.py snapshot <submission-id> [--state-file PATH]
    bugcrowd_submissions.py check <bundle-dir|submission-id> [--json]
    bugcrowd_submissions.py verdict <submission-id>

Environment:
    HACKER_API_TOKEN or BUGCROWD_API_TOKEN   `Token <uuid>` or a raw uuid
    BUGCROWD_API_URL                         default https://hacker-api.bugcrowd.com
                                             EU: https://hacker-api.eu.bugcrowd.net
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

DEFAULT_BASE = "https://hacker-api.bugcrowd.com"
RC_FILES = ("~/.bashrc", "~/.bash_profile", "~/.profile")
PAGE = 20
GAP = 0.4  # stay well under the published rate limit


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def normalize_token(value):
    value = (value or "").strip().strip('"').strip("'")
    if not value:
        return ""
    if re.match(r"(?i)^token\s+", value):
        return "Token " + re.sub(r"(?i)^token\s+", "", value)
    if " " not in value:
        return "Token " + value
    return value


def _load_aiyzen_env():
    root = os.environ.get("AIYZEN_HOME") or os.path.expanduser("~/.aiyzen")
    path = os.path.join(root, "env")
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                if line.startswith("export "):
                    line = line[len("export "):].strip()
                k, v = line.split("=", 1)
                k = k.strip(); v = v.strip().strip('"').strip("'")
                if k and k.replace("_", "").isalnum() and k not in os.environ:
                    os.environ[k] = v
    except OSError:
        pass


def token():
    _load_aiyzen_env()
    for env in ("HACKER_API_TOKEN", "BUGCROWD_API_TOKEN"):
        v = normalize_token(os.environ.get(env, ""))
        if v:
            return v
    for rc in RC_FILES:
        path = os.path.expanduser(rc)
        try:
            text = open(path, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        for var in ("HACKER_API_TOKEN", "BUGCROWD_API_TOKEN"):
            m = re.search(rf"^\s*(?:export\s+)?{var}\s*=\s*(.+)$", text, re.M)
            if m:
                v = normalize_token(m.group(1))
                if v:
                    return v
    sys.exit("no token: set HACKER_API_TOKEN or BUGCROWD_API_TOKEN, or export it in ~/.bashrc")


def base():
    return (os.environ.get("BUGCROWD_API_URL") or DEFAULT_BASE).rstrip("/")


def api(path, token_value):
    url = base() + path
    req = urllib.request.Request(url, headers={
        "Accept": "application/json",
        "Authorization": token_value,
        "User-Agent": "aiyzen-report-lifecycle/1.0",
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:300]
        sys.exit(f"HTTP {e.code} for {path}: {body}")
    except urllib.error.URLError as e:
        sys.exit(f"network error for {path}: {e.reason}")


def paged(path, token_value, pages):
    rows, offset, seen = [], 0, 0
    while seen < pages:
        sep = "&" if "?" in path else "?"
        d = api(f"{path}{sep}offset={offset}&limit={PAGE}", token_value)
        page = d.get("data") or []
        rows.extend(page)
        seen += 1
        pg = d.get("pagination") or {}
        if not pg.get("has_more"):
            break
        offset = int(pg.get("offset", offset)) + PAGE
        time.sleep(GAP)
    return rows


def attr(row):
    return row.get("attributes") or row


def cmd_engagements(a, tok):
    pages = 1000 if a.all else a.pages
    rows = paged("/v1/engagements", tok, pages)
    out = [{"id": r.get("id"), "name": attr(r).get("name"),
            "code": attr(r).get("code"), "state": attr(r).get("state"),
            "type": attr(r).get("engagement_type")} for r in rows]
    if a.json:
        print(json.dumps({"generated": now(), "count": len(out), "data": out}, indent=1))
        return 0
    print(f"{'state':<14} {'code':<28} id / name")
    for r in out:
        print(f"{str(r['state']):<14} {str(r['code']):<28} {r['id']}  {r['name']}")
    print(f"\n{len(out)} engagement(s)")
    return 0


def cmd_list(a, tok):
    rows = paged("/v1/submissions", tok, a.pages)
    if a.engagement:
        rows = [r for r in rows if r.get("engagement_id") == a.engagement]
    if a.state:
        rows = [r for r in rows if str(r.get("state", "")).lower() == a.state.lower()]
    if a.severity:
        rows = [r for r in rows if str(r.get("severity", "")).lower() == a.severity.lower()]
    if a.needs_action:
        rows = [r for r in rows if r.get("needs_action")]
    if a.json:
        print(json.dumps({"generated": now(), "count": len(rows), "data": rows}, indent=1))
        return 0
    print(f"{'state':<15} {'severity':<14} {'action':<7} {'engagement':<38} id")
    for r in rows:
        print(f"{str(r.get('state','')):<15} {str(r.get('severity')):<14} "
              f"{str(bool(r.get('needs_action'))):<7} {str(r.get('engagement_id','')):<38} {r.get('id')}")
        print(f"    {str(r.get('title',''))[:120]}")
        print(f"    last activity: {r.get('last_activity_at','?')}")
    print(f"\n{len(rows)} submission(s)")
    return 0


def fetch_one(sid, tok):
    return api(f"/v1/submissions/{urllib.parse.quote(sid)}?include=activities", tok)


def activities(d):
    data = d.get("data") or {}
    rel = ((data.get("relationships") or {}).get("activities") or {})
    acts = rel.get("data") or []
    inc = {i.get("id"): i for i in (d.get("included") or [])}
    out = []
    for act in acts:
        aa = (inc.get(act.get("id"), {}) or {}).get("attributes") or act.get("attributes") or {}
        out.append({"id": act.get("id"), "key": aa.get("key"),
                    "created_at": aa.get("created_at"), "actor_type": aa.get("actor_type")})
    return out


def summarize(d):
    data = d.get("data") or {}
    at = attr(data)
    return {
        "id": data.get("id"),
        "engagement_id": at.get("engagement_id"),
        "target_id": at.get("target_id"),
        "title": at.get("title"),
        "severity": at.get("severity"),
        "vrt_id": at.get("vrt_id"),
        "state": at.get("state"),
        "needs_your_action": at.get("needs_your_action", at.get("needs_action")),
        "submitted_at": at.get("submitted_at"),
        "updated_at": at.get("updated_at"),
        "last_activity_at": at.get("last_activity_at"),
        "activities": activities(d),
    }


def cmd_show(a, tok):
    d = fetch_one(a.id, tok)
    s = summarize(d)
    if a.json:
        print(json.dumps(s, indent=1))
        return 0
    for k in ("id", "engagement_id", "title", "severity", "vrt_id", "state",
              "needs_your_action", "submitted_at", "updated_at", "last_activity_at"):
        print(f"{k + ':':<20}{s.get(k)}")
    print(f"activities:         {len(s['activities'])}")
    for x in s["activities"]:
        print(f"  - {x['key']} at {x['created_at']} by {x['actor_type']}")
    return 0


def cmd_export(a, tok):
    rows = paged("/v1/submissions", tok, 1000)
    out = []
    for r in rows:
        rec = dict(r)
        if a.details:
            try:
                rec = summarize(fetch_one(r.get("id"), tok))
            except SystemExit:
                rec["detail_error"] = True
            time.sleep(GAP)
        out.append(rec)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as fh:
        for rec in out:
            fh.write(json.dumps(rec) + "\n")
    summary = {"generated": now(), "count": len(out), "details": bool(a.details),
               "states": {}, "severities": {}}
    for rec in out:
        st = str(rec.get("state", "?"))
        sv = str(rec.get("severity", "?"))
        summary["states"][st] = summary["states"].get(st, 0) + 1
        summary["severities"][sv] = summary["severities"].get(sv, 0) + 1
    sp = re.sub(r"\.jsonl$", "", a.out) + ".summary.json"
    with open(sp, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=1)
    print(f"wrote {a.out} ({len(out)} submissions)")
    print(f"wrote {sp}")
    if a.json:
        print(json.dumps(summary, indent=1))
    return 0


def cmd_snapshot(a, tok):
    s = summarize(fetch_one(a.id, tok))
    rec = {k: s.get(k) for k in ("id", "engagement_id", "title", "severity", "vrt_id",
                                 "state", "needs_your_action", "submitted_at", "updated_at")}
    rec["checked_at"] = now()
    rec["source"] = f"{base()}/v1/submissions/{a.id}"
    path = os.path.expanduser(a.state_file)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")
    print(json.dumps(rec, indent=1))
    print(f"appended to {path}")
    return 0


def bundle_ref(path):
    p = os.path.join(path, "LIFECYCLE.json")
    if not os.path.isfile(p):
        return None
    return json.load(open(p, encoding="utf-8")).get("ref")


def cmd_check(a, tok):
    target = a.target
    ref = target
    if os.path.isdir(target):
        ref = bundle_ref(target)
        if not ref:
            sys.exit(f"no ref in {target}/LIFECYCLE.json")
    s = summarize(fetch_one(ref, tok))
    out = {k: s.get(k) for k in ("id", "state", "severity", "vrt_id",
                                 "needs_your_action", "submitted_at", "updated_at")}
    out["ref"] = ref
    out["checked_at"] = now()
    out["activities"] = len(s.get("activities") or [])
    if a.json:
        print(json.dumps(out, indent=1))
    else:
        for k, v in out.items():
            print(f"{k}: {v}")
    return 0


VERDICT_MAP = {
    "accepted": "accepted",
    "resolved": "accepted",
    "duplicate": "duplicate",
    "informational": "na",
    "not_applicable": "na",
    "na": "na",
    "won't_fix": "closed",
    "wont_fix": "closed",
    "closed": "closed",
}


def cmd_verdict(a, tok):
    s = summarize(fetch_one(a.id, tok))
    state = str(s.get("state") or "").lower()
    verdict = VERDICT_MAP.get(state)
    print(f"state: {state}")
    print(f"needs_your_action: {s.get('needs_your_action')}")
    print(f"mapped verdict: {verdict or 'no decision yet (new/triaged/open)'}")
    if verdict:
        print("operator command (run only after the operator confirms):")
        print(f"  python3 scripts/report_lifecycle.py --reports-root 10_reports decided "
              f"--bundle <bundle> --verdict {verdict}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("engagements", help="list engagements visible to the token")
    p.add_argument("--all", action="store_true")
    p.add_argument("--pages", type=int, default=3)
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_engagements)

    p = sub.add_parser("list", help="list submissions, paginated")
    p.add_argument("--engagement", default="")
    p.add_argument("--state", default="")
    p.add_argument("--severity", default="")
    p.add_argument("--needs-action", action="store_true", dest="needs_action")
    p.add_argument("--pages", type=int, default=10)
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_list)

    p = sub.add_parser("show", help="submission detail with activity history")
    p.add_argument("id")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_show)

    p = sub.add_parser("export", help="export every submission to JSONL")
    p.add_argument("--out", required=True)
    p.add_argument("--details", action="store_true", help="include activity history")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_export)

    p = sub.add_parser("snapshot", help="append a status row to state")
    p.add_argument("id")
    p.add_argument("--state-file", default="06_state/submissions.jsonl")
    p.set_defaults(fn=cmd_snapshot)

    p = sub.add_parser("check", help="verify a bundle or submission id")
    p.add_argument("target")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_check)

    p = sub.add_parser("verdict", help="map platform state to a lifecycle verdict")
    p.add_argument("id")
    p.set_defaults(fn=cmd_verdict)

    a = ap.parse_args()
    tok = token()
    sys.exit(a.fn(a, tok))


if __name__ == "__main__":
    main()

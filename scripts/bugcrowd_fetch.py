#!/usr/bin/env python3
"""bugcrowd_fetch.py - fetch Bugcrowd engagement scope + brief via the Hacker API.

Uses the Bugcrowd Hacker API (https://hacker-api.bugcrowd.com/v1) and the
HACKER/BUGCROWD API token. The token value itself starts with the word "Token"
(format: "Token xxx:yyy"); it is sent verbatim as the Authorization header.

It finds an engagement by code, name substring or id, fetches its scope and
brief, and writes:
  - a scope.json compatible with scope_check.py (in_scope / out_of_scope /
    excluded_classes / seeds / rules), and
  - a scope.md that records the full structure: target types, categories,
    reward ranges, the brief (policy) and disclosure.

The token is read from BUGCROWD_API_TOKEN (or HACKER_API_TOKEN). It is never
printed.

Usage:
  python3 scripts/bugcrowd_fetch.py --code optus-mbb-og --out scope.json --md scope.md
  python3 scripts/bugcrowd_fetch.py --name Optus --out scope.json --md scope.md
  python3 scripts/bugcrowd_fetch.py --id <engagement-uuid> --out scope.json
  python3 scripts/bugcrowd_fetch.py --list            # list your engagements
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request

API = "https://hacker-api.bugcrowd.com/v1"


def load_aiyzen_env():
    """Load KEY=VALUE pairs from ~/.aiyzen/env into os.environ (without overriding)."""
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
                key, val = line.split("=", 1)
                key = key.strip()
                val = val.strip().strip('"').strip("'")
                if key and key.replace("_", "").isalnum() and key not in os.environ:
                    os.environ[key] = val
    except OSError:
        pass


def get_token():
    load_aiyzen_env()
    tok = (os.environ.get("BUGCROWD_API_TOKEN") or os.environ.get("HACKER_API_TOKEN") or "").strip()
    if not tok:
        raise SystemExit("BUGCROWD_API_TOKEN (or HACKER_API_TOKEN) is not set. "
                         "Create one at https://bugcrowd.com/settings/api_credentials")
    return tok


def api_get(url, tok, timeout=30):
    req = urllib.request.Request(url, headers={"Accept": "application/json", "Authorization": tok})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:300]
        raise SystemExit(f"Hacker API error {e.code} for {url}: {body}")
    except urllib.error.URLError as e:
        raise SystemExit(f"Hacker API unreachable: {e.reason}")


def list_engagements(tok):
    data = api_get(f"{API}/engagements", tok)
    items = data.get("data", data) if isinstance(data, dict) else data
    return items or []


def find_engagement(tok, code=None, name=None, eng_id=None):
    if eng_id:
        return [{"id": eng_id, "attributes": {"code": "", "name": ""}}], True
    items = list_engagements(tok)
    matches = []
    for e in items:
        a = e.get("attributes", {}) or {}
        c = (a.get("code") or "").strip()
        n = (a.get("name") or "").strip()
        if code and c.lower() == code.lower():
            matches.append(e)
        elif name and name.lower() in n.lower():
            matches.append(e)
    return matches, False


def clean(v):
    return re.sub(r"\s+", " ", str(v or "")).strip()


def is_http_target(v):
    """True when a scope value is an HTTP-enforceable target (host/URL/IP/CIDR/wildcard)."""
    v = clean(v)
    if not v:
        return False
    if v.startswith(("http://", "https://")):
        return True
    if v.startswith("*"):
        return True
    if re.fullmatch(r"[0-9a-fA-F:.]+/\d{1,3}", v):  # CIDR
        return True
    if re.fullmatch(r"[0-9a-fA-F:]+", v) and "." in v:  # bare IP
        return True
    # hostname: no spaces, contains a dot
    if " " not in v and "." in v:
        return True
    return False


def reward_str(rr):
    if not rr:
        return ""
    parts = []
    for p in ("p1", "p2", "p3", "p4"):
        d = rr.get(p) or {}
        if d.get("min_cents") is not None:
            lo = d["min_cents"] / 100
            hi = d.get("max_cents", d["min_cents"]) / 100
            parts.append(f"{p.upper()} ${lo:,.0f}-${hi:,.0f}")
    return ", ".join(parts)


def build_scope_json(scope, brief, name):
    in_scope, out_scope = [], []
    for t in scope.get("in_scope", []):
        v = clean(t.get("value"))
        if v and v not in in_scope:
            in_scope.append(v)
    for t in scope.get("out_of_scope", []):
        v = clean(t.get("value"))
        if v and v not in out_scope:
            out_scope.append(v)
    seeds = [v for v in in_scope if v.startswith(("http://", "https://")) and "*" not in v]
    excluded = [clean(x) for x in (scope.get("vrt_exclusions") or []) if clean(x)]
    return {
        "name": name,
        "in_scope": in_scope,
        "out_of_scope": out_scope,
        "seeds": seeds,
        "excluded_classes": excluded,
        "rules": {},
        "_source": {
            "api": "bugcrowd-hacker-api",
            "engagement_id": scope.get("engagement_id"),
            "vrt_version": scope.get("vrt_version"),
            "scope_last_updated_at": scope.get("last_updated_at"),
            "brief_published_at": brief.get("published_at"),
        },
    }


def build_scope_md(scope, brief, name):
    lines = [f"# Scope - {name}", ""]
    lines.append(f"Source: Bugcrowd Hacker API (engagement {scope.get('engagement_id')})")
    lines.append(f"Scope last updated: {scope.get('last_updated_at')}  |  VRT {scope.get('vrt_version')}")
    lines.append("")
    lines.append("## In scope")
    by_type = {}
    for t in scope.get("in_scope", []):
        by_type.setdefault(t.get("type", "other"), []).append(t)
    for typ in sorted(by_type):
        lines.append(f"### {typ}")
        for t in by_type[typ]:
            v = clean(t.get("value"))
            desc = clean(t.get("description"))
            cats = ", ".join(t.get("categories") or [])
            rr = reward_str(t.get("reward_range"))
            line = f"- {v}"
            if desc and desc != v:
                line += f" — {desc}"
            if cats:
                line += f" [{cats}]"
            if rr:
                line += f" ({rr})"
            lines.append(line)
    lines.append("")
    lines.append("## Out of scope")
    for t in scope.get("out_of_scope", []):
        v = clean(t.get("value"))
        reason = clean(t.get("reason"))
        lines.append(f"- {v}" + (f" — {reason}" if reason else ""))
    exc = scope.get("vrt_exclusions") or []
    if exc:
        lines.append("")
        lines.append("## Excluded bug classes (VRT)")
        for x in exc:
            lines.append(f"- {clean(x)}")
    lines.append("")
    lines.append("## Brief (policy)")
    if brief.get("description"):
        lines.append(brief["description"].strip())
    if brief.get("disclosure"):
        lines.append("")
        lines.append("### Disclosure")
        d = brief["disclosure"]
        lines.append(d if isinstance(d, str) else json.dumps(d, indent=1))
    if brief.get("reward_range"):
        lines.append("")
        lines.append(f"### Rewards: {reward_str(brief['reward_range'])}")
    if brief.get("safe_harbor_status"):
        lines.append("")
        lines.append(f"Safe harbor: {brief['safe_harbor_status']}")
    res = brief.get("resources") or []
    if res:
        lines.append("")
        lines.append("### Resources")
        for r in res:
            lines.append(f"- {clean(r) if isinstance(r, str) else json.dumps(r)}")
    lines.append("")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description="fetch Bugcrowd scope + brief via the Hacker API")
    ap.add_argument("--code", help="engagement code (exact, e.g. optus-mbb-og)")
    ap.add_argument("--name", help="engagement name substring (e.g. Optus)")
    ap.add_argument("--id", help="engagement uuid (exact)")
    ap.add_argument("--out", help="write scope.json here")
    ap.add_argument("--md", help="write scope.md here")
    ap.add_argument("--list", action="store_true", help="list your engagements and exit")
    args = ap.parse_args()

    tok = get_token()

    if args.list:
        items = list_engagements(tok)
        for e in items:
            a = e.get("attributes", {}) or {}
            print(f"{(a.get('code') or ''):24} {a.get('name')} [{a.get('state')}] {a.get('engagement_type')}")
        print(f"\n{len(items)} engagements")
        return 0

    if not (args.code or args.name or args.id):
        raise SystemExit("provide --code, --name or --id (or --list)")

    matches, _ = find_engagement(tok, code=args.code, name=args.name, eng_id=args.id)
    if not matches:
        raise SystemExit("no engagement matched; try --list")
    if len(matches) > 1 and not args.id:
        print("multiple engagements matched; be specific with --code:")
        for e in matches:
            a = e.get("attributes", {}) or {}
            print(f"  code={a.get('code'):24} name={a.get('name')} id={e['id']}")
        return 2

    eng = matches[0]
    eng_id = eng["id"]
    a = eng.get("attributes", {}) or {}
    name = a.get("name") or a.get("code") or eng_id

    scope = api_get(f"{API}/engagements/{eng_id}/scope", tok)
    try:
        brief = api_get(f"{API}/engagements/{eng_id}/brief", tok)
    except SystemExit:
        brief = {}

    sj = build_scope_json(scope, brief, name)
    smd = build_scope_md(scope, brief, name)

    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(sj, fh, indent=2, sort_keys=True)
            fh.write("\n")
        print(f"wrote {args.out}: {len(sj['in_scope'])} in_scope, {len(sj['out_of_scope'])} out_of_scope, "
              f"{len(sj['seeds'])} seeds, {len(sj['excluded_classes'])} excluded_classes")
    if args.md:
        os.makedirs(os.path.dirname(os.path.abspath(args.md)), exist_ok=True)
        with open(args.md, "w", encoding="utf-8") as fh:
            fh.write(smd)
        print(f"wrote {args.md}")

    # surface non-HTTP targets so the operator knows which need URLs added
    non_http = [clean(t.get("value")) for t in scope.get("in_scope", [])
                if not is_http_target(t.get("value")) and clean(t.get("value"))]
    if non_http:
        print("\nnote: these in-scope targets are not HTTP-enforceable (apps/labels); "
              "add their URLs to in_scope manually if needed:")
        for v in non_http:
            print(f"  - {v}")

    print(f"\nengagement: {name} ({a.get('code')})  state={a.get('state')}  type={a.get('engagement_type')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
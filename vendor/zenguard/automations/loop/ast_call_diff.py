#!/usr/bin/env python3
"""ast_call_diff.py - AST-level call-site diff, historical vs live (backlog C16).

Parses both JS corpora with acorn (AST, not regex), extracts every HTTP call
site (fetch/axios/$http/got/ky/XHR), and diffs the signatures: a URL only the
historical code calls is a zombie; a URL in both with different headers or body
keys is a payload drift (mass-assignment and auth-guard leads).

    python3 ast_call_diff.py --campaign ~/work/example-campaign

Output:
  state/ast_diff.tsv             kind(zombie|header_drift|body_drift|method_drift), method, url, detail
  state/ast_diff_candidates.json {counts, rows by kind}
Requires node + acorn in ~/tools/ast/node_modules (NODE_PATH is set here).
"""
import argparse
import collections
import json
import os
import subprocess
import sys

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
HERE = os.path.dirname(os.path.abspath(__file__))


def extract(directory):
    env = dict(os.environ, NODE_PATH=os.path.expanduser("~/tools/ast/node_modules"))
    r = subprocess.run(["node", os.path.join(HERE, "extract_calls.js"), directory],
                       capture_output=True, text=True, env=env, timeout=3600)
    rows, errors = [], 0
    for line in r.stdout.splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if "parse_error" in d:
            errors += 1
            continue
        rows.append(d)
    return rows, errors


def norm_url(u):
    import urllib.parse
    p = urllib.parse.urlsplit(u if "://" in u else "https://x" + (u if u.startswith("/") else "/" + u))
    return (p.path or "/").rstrip("/") or "/"


def sig(d):
    return (d.get("method") or "GET", norm_url(d.get("url") or ""),
            tuple(d.get("headers") or []), tuple(d.get("bodyKeys") or []))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    live, le = extract(os.path.join(camp, "state", "js-diff", "live"))
    hist, he = extract(os.path.join(camp, "state", "js-diff", "hist"))
    if not live and not hist:
        sys.exit("no call sites: run js_diff.py first")
    ls = {sig(d) for d in live}
    hs = {sig(d) for d in hist}
    rows = []
    for m, u, h, b in sorted(hs - ls):
        rows.append(("zombie", m, u, f"headers={list(h)} body={list(b)}"))
    by_url_hist = collections.defaultdict(list)
    by_url_live = collections.defaultdict(list)
    for d in hist:
        by_url_hist[(d.get("method") or "GET", norm_url(d.get("url") or ""))].append(d)
    for d in live:
        by_url_live[(d.get("method") or "GET", norm_url(d.get("url") or ""))].append(d)
    for k in sorted(set(by_url_hist) & set(by_url_live)):
        hh = set().union(*[set(x.get("headers") or []) for x in by_url_hist[k]])
        lh = set().union(*[set(x.get("headers") or []) for x in by_url_live[k]])
        hb = set().union(*[set(x.get("bodyKeys") or []) for x in by_url_hist[k]])
        lb = set().union(*[set(x.get("bodyKeys") or []) for x in by_url_live[k]])
        if hh - lh:
            rows.append(("header_drift", k[0], k[1], f"dropped headers: {sorted(hh - lh)}"))
        if hb - lb:
            rows.append(("body_drift", k[0], k[1], f"dropped body keys: {sorted(hb - lb)}"))
    st = os.path.join(camp, "state")
    with open(os.path.join(st, "ast_diff.tsv"), "w") as fh:
        fh.write("kind\tmethod\turl\tdetail\n")
        for r in rows:
            fh.write("\t".join(r) + "\n")
    counts = collections.Counter(r[0] for r in rows)
    json.dump({"counts": dict(counts), "live_calls": len(live), "hist_calls": len(hist),
               "parse_errors": {"live": le, "hist": he},
               "rows": [dict(kind=r[0], method=r[1], url=r[2], detail=r[3]) for r in rows]},
              open(os.path.join(st, "ast_diff_candidates.json"), "w"), indent=2)
    print(f"live {len(live)} / hist {len(hist)} call sites (parse errors live {le}, hist {he}) -> {dict(counts)}")
    for r in rows[:10]:
        print(f"  {r[0]:12s} {r[1]:6s} {r[2]:45s} {r[3][:70]}")


if __name__ == "__main__":
    main()

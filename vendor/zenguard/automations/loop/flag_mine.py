#!/usr/bin/env python3
"""flag_mine.py - zero-network feature-flag and gated-route mining (backlog C11).

The corpus already on disk carries the app's own switches: feature-flag SDK
strings, `isEnabled(...)`, experiment names, router tables and the role checks
around them. This tool reads it offline (no request at all) and writes the
candidates.

    python3 flag_mine.py --campaign ~/work/example-campaign

Output:
  state/flag_mine.tsv     file  kind(flag|sdk|route|guard)  value  context
  state/gated_routes.txt  routes that sit next to a role/permission guard
"""
import argparse
import glob
import os
import re

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
FLAG = re.compile(r"(?i)\b(feature[_.-]?flags?|isEnabled|enabledFeatures?|experiments?|beta[_.-]?\w*|gated?[_.-]?\w*)\b")
SDK = re.compile(r"(?i)(launchdarkly|statsig|split\.io|optimizely|unleash|flagsmith|growthbook|posthog|configcat|amplitude-experiment)")
ROUTE = re.compile(r"""(?:path|route|href|to)\s*[:=]\s*["'`](/[A-Za-z0-9_\-./:${}]{2,80})["'`]|createBrowserRouter|<Route[^>]*path=["']([^"']+)["']""")
GUARD = re.compile(r"(?i)(isAdmin|is_admin|role\s*===?|hasPerm|permissions?\[|isOwner|isStaff|isSuperuser|requiresAuth|isAuthenticated)")
# only the argument of a real flag call, never any quoted UI value
FLAGNAME = re.compile(r"""(?:isEnabled|isFeatureEnabled|hasFeature|featureFlag|flag)\s*\(\s*["'`]([A-Za-z0-9_.:-]{3,60})["'`]""")
FLAGOBJ = re.compile(r"""(?:featureFlags?|experiments|flags|enabledFeatures?)\s*[.\[]\s*["']?([A-Za-z0-9_.:-]{3,60})""")
MAX = 450


def scan_file(fp):
    rows, gated = [], []
    try:
        if os.path.getsize(fp) > 8_000_000:
            return rows, gated
        text = open(fp, errors="replace").read()
    except OSError:
        return rows, gated
    lines = text.splitlines()
    for i, line in enumerate(lines):
        ctx = re.sub(r"\s+", " ", line)[:MAX // 3]
        if FLAG.search(line):
            rows.append((fp, "flag", (FLAG.search(line).group(1))[:60], ctx))
            for m in FLAGNAME.finditer(line):
                rows.append((fp, "flag_name", m.group(1), ctx))
            for m in FLAGOBJ.finditer(line):
                rows.append((fp, "flag_name", m.group(1), ctx))
        if SDK.search(line):
            rows.append((fp, "sdk", SDK.search(line).group(1).lower(), ctx))
        for m in ROUTE.finditer(line):
            route = m.group(1) or m.group(2) or ""
            if not route:
                continue
            rows.append((fp, "route", route, ctx))
            window = "\n".join(lines[max(0, i - 5): i + 6])
            if GUARD.search(window):
                gated.append((route, GUARD.search(window).group(1), fp))
    return rows, gated


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    roots = [os.path.join(camp, "state", "js-diff", "live"),
             os.path.join(camp, "state", "js-diff", "hist")]
    files = []
    for r in roots:
        files += glob.glob(os.path.join(r, "*.js")) + glob.glob(os.path.join(r, "*.html"))
    if not files:  # fall back to any saved corpus
        files = glob.glob(os.path.join(camp, "state", "tests", "**", "raw", "**", "*.js"), recursive=True)
    rows, gated = [], []
    for fp in files:
        r, g = scan_file(fp)
        rows += r
        gated += g
    seen, uniq = set(), []
    for r in rows:
        if r[:3] in seen:
            continue
        seen.add(r[:3])
        uniq.append(r)
    os.makedirs(os.path.join(camp, "state"), exist_ok=True)
    with open(os.path.join(camp, "state", "flag_mine.tsv"), "w") as fh:
        fh.write("file\tkind\tvalue\tcontext\n")
        for r in uniq:
            fh.write("\t".join(x.replace("\t", " ") for x in map(str, r)) + "\n")
    with open(os.path.join(camp, "state", "gated_routes.txt"), "w") as fh:
        for route, guard, fp in sorted(set(gated)):
            fh.write(f"{route}\t{guard}\t{os.path.basename(fp)}\n")
    kinds = {}
    for r in uniq:
        kinds[r[1]] = kinds.get(r[1], 0) + 1
    print(f"{len(files)} bundles offline, {len(uniq)} rows: {kinds}")
    print(f"{len(set(gated))} gated route(s) -> state/gated_routes.txt")
    for route, guard, _ in sorted(set(gated))[:8]:
        print(f"  {route:45s} guard={guard}")


if __name__ == "__main__":
    main()

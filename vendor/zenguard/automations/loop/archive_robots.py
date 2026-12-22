#!/usr/bin/env python3
"""archive_robots.py - robots.txt and sitemap history (backlog C13).

Today's robots.txt hides what was once public: an archived copy often lists
paths that are gone from the current file (and from the site's links).

    python3 archive_robots.py --campaign ~/work/example-campaign [--roots 8] [--max-snaps 3]

For each root: Wayback CDX for /robots.txt and /sitemap files, fetch a bounded
number of unique snapshots plus the live copy, extract Disallow/Allow/Sitemap,
and diff.

Output:
  state/robots_history.tsv     host, snapshot_ts, source(archive|live), kind, path
  state/robots_new_paths.txt   paths only the archive knows
Doctrine: 1 request/second, bounded snapshots, disk first.
"""
import argparse
import json
import os
import re
import subprocess
import time
import urllib.parse

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
UA = "Mozilla/5.0 aiyzen-robots-history"
LINE = re.compile(r"^\s*(Disallow|Allow|Sitemap)\s*:\s*(\S+)", re.I)


def curl(url, timeout=20):
    r = subprocess.run(["curl", "-sS", "-m", str(timeout), "-A", UA, url], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def parse(text):
    out = []
    for line in text.splitlines():
        m = LINE.match(line)
        if m:
            out.append((m.group(1).lower(), m.group(2).strip()))
    return out


def cdx(host, pattern):
    url = ("http://web.archive.org/cdx/search/cdx?url=" + urllib.parse.quote(f"{host}{pattern}") +
           "&output=json&collapse=digest&limit=40&fl=timestamp,original,statuscode")
    raw = curl(url, 30)
    try:
        rows = json.loads(raw)
    except ValueError:
        return []
    return [r for r in rows[1:] if len(r) >= 2 and r[2] in ("200", "301", "302")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    ap.add_argument("--roots", type=int, default=8)
    ap.add_argument("--max-snaps", type=int, default=3)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    try:
        dom = json.load(open(os.path.join(camp, "state", "estate.json")))["domains"]
    except (OSError, ValueError, KeyError):
        dom = {}
    roots = sorted(dom)[: a.roots]
    rows, live_sets = [], {}
    for host in roots:
        live = parse(curl(f"https://{host}/robots.txt"))
        live_sets[host] = {p for _k, p in live}
        for kind, path in live:
            rows.append((host, "live", "live", kind, path))
        snaps = []
        for pat in ("/robots.txt", "/sitemap.xml", "/sitemap_index.xml", "/sitemap-index.xml"):
            snaps += cdx(host, pat)
            time.sleep(1)  # archive.org is one host: 1 request/second
        seen = set()
        for ts, orig, _sc in snaps:
            if (orig, ts[:8]) in seen:
                continue
            seen.add((orig, ts[:8]))
            if len(seen) > a.max_snaps:  # noqa: the check runs after insert; see below
                seen.pop()
                break
            body = curl(f"https://web.archive.org/web/{ts}id_/{orig}")
            time.sleep(1)
            for kind, path in parse(body):
                rows.append((host, ts, "archive", kind, path))
    hist_only = sorted({p for h, ts, src, k, p in rows if src == "archive" and p.startswith("/")
                        and p not in live_sets.get(h, set())})
    os.makedirs(os.path.join(camp, "state"), exist_ok=True)
    with open(os.path.join(camp, "state", "robots_history.tsv"), "w") as fh:
        fh.write("host\tsnapshot_ts\tsource\tkind\tpath\n")
        for r in rows:
            fh.write("\t".join(r) + "\n")
    open(os.path.join(camp, "state", "robots_new_paths.txt"), "w").write("\n".join(hist_only) + ("\n" if hist_only else ""))
    arch = sum(1 for r in rows if r[2] == "archive")
    print(f"{len(roots)} root(s), {arch} archived entries, {len(hist_only)} path(s) only the archive knows")
    for p in hist_only[:10]:
        print("  ", p)


if __name__ == "__main__":
    main()

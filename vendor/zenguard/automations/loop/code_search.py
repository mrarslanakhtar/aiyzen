#!/usr/bin/env python3
"""code_search.py - public code-search engines (backlog C27, code-leak-recon).

Search public code for the target's strings (brand domains, origin IPs, internal
host names) and mine the matching files for hosts and keys. Engines that need no
paid key: GitHub code search through `gh`, and publicwww (HTML, best effort).
grep.app is recorded as blocked when it answers a challenge.

    python3 code_search.py --campaign ~/work/example-campaign [--max-files 5]

Output:
  state/code_search.tsv   engine, query, repo, path, url
  state/code_search_hosts.txt  hosts found inside the matched files
Doctrine: 1 request/second, bounded file fetches, read-only.
"""
import argparse
import json
import os
import re
import subprocess
import time
import urllib.parse

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
QUERIES = ['"example.com"', '"example-brand"', '"example.net"', '"203.0.113.10"', '"fed2.example.com"']
HOST = re.compile(r"https?://([A-Za-z0-9.-]+\.[A-Za-z]{2,})")


def gh_search(q):
    r = subprocess.run(["gh", "api", f"search/code?q={urllib.parse.quote(q)}&per_page=20"],
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        return [], (r.stderr or "")[:120]
    try:
        d = json.loads(r.stdout)
    except ValueError:
        return [], "bad json"
    rows = [(it["repository"]["full_name"], it["path"], it["html_url"], it.get("url", "")) for it in d.get("items", [])]
    return rows, f"{d.get('total_count', 0)} total"


def raw_url(repo, path):
    return f"https://raw.githubusercontent.com/{repo}/HEAD/{urllib.parse.quote(path)}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    ap.add_argument("--max-files", type=int, default=5)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    rows, hosts = [], set()
    try:
        estate = set(json.load(open(os.path.join(camp, "state", "estate.json")))["domains"])
    except (OSError, ValueError, KeyError):
        estate = set()
    BARE = re.compile(r"[A-Za-z0-9][A-Za-z0-9.-]*\.[A-Za-z]{2,}")
    for q in QUERIES:
        hits, note = gh_search(q)
        for repo, path, html, _api in hits:
            rows.append(("github", q, repo, path, html))
        for repo, path, _html, _api in hits[: a.max_files]:
            r = subprocess.run(["curl", "-sS", "-m", "20", raw_url(repo, path)], capture_output=True, text=True)
            time.sleep(1)
            if r.returncode == 0:
                token = q.strip('"').lower()
                lines = r.stdout.splitlines()
                for i, line in enumerate(lines):
                    if token not in line.lower():
                        continue
                    # only the neighbourhood of the real match, never the whole file
                    window = "\n".join(lines[max(0, i - 2): i + 3])
                    for h in HOST.findall(window):
                        hosts.add(h.lower())
                    # a bare internal host name is the real prize: keep only estate suffixes
                    for h in BARE.findall(window):
                        hl = h.lower().strip(".")
                        if any(hl == d or hl.endswith("." + d) for d in estate):
                            hosts.add(hl)
        time.sleep(1)
        print(f"github {q:18s} {len(hits):3d} hit(s) {note}")
    st = os.path.join(camp, "state")
    os.makedirs(st, exist_ok=True)
    with open(os.path.join(st, "code_search.tsv"), "w") as fh:
        fh.write("engine\tquery\trepo\tpath\turl\n")
        for r in rows:
            fh.write("\t".join(r) + "\n")
    open(os.path.join(st, "code_search_hosts.txt"), "w").write("\n".join(sorted(hosts)) + ("\n" if hosts else ""))
    print(f"{len(rows)} row(s), {len(hosts)} host(s) mined -> state/code_search_hosts.txt")


if __name__ == "__main__":
    main()

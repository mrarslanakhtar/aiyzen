#!/usr/bin/env python3
"""js_diff.py - historical vs live JavaScript sets and their drift (backlog C9).

The core of bundle diffing: the same extractor on two corpora, then set
subtraction. A route that only the historical bundles know is a zombie
candidate: the UI dropped it, the server may not have.

    python3 js_diff.py --campaign ~/work/example-campaign [--fetch-live]

Inputs:
  urls/js_urls.txt          live bundles (harvested)
  urls/*.arch.txt           archived bundles (historical-sweep)
  state/historical/*/js/    already-downloaded historical bodies (no network)

Output:
  state/js-diff/manifest.tsv        sha1, source(live|hist), url, bytes
  state/js-diff/ext/{live,hist}_{endpoints,params}.txt
  state/js-diff/zombie_candidates.txt
  state/js-diff/param_candidates.txt
Doctrine: historical bodies come from disk first; live downloads are 1/s per host.
"""
import argparse
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
# regex literals and template fragments are webpack noise, not routes
NOISE = re.compile(r"[\[\]{}|\\^]|\(\?:|\.\*|\.\+|<[^>]+>")


def jsluice_bin():
    for c in (os.path.expanduser("~/go/bin/jsluice"), "/usr/local/bin/jsluice", "/usr/bin/jsluice"):
        if os.path.exists(c):
            return c
    return "jsluice"


def store(out, source, url, data):
    sha = hashlib.sha1(data).hexdigest()
    d = os.path.join(out, source)
    os.makedirs(d, exist_ok=True)
    fp = os.path.join(d, sha + ".js")
    if not os.path.exists(fp):
        open(fp, "wb").write(data)
    return sha, len(data)


def fetch(url, timeout=20):
    r = subprocess.run(["curl", "-sS", "-L", "-m", str(timeout), "-A",
                        "Mozilla/5.0 aiyzen-jsdiff", url], capture_output=True)
    return r.stdout if r.returncode == 0 else b""


def file_hosts(out, source):
    """sha -> host, from the manifest (the URL the bundle came from)."""
    m = {}
    try:
        for line in open(os.path.join(out, "manifest.tsv"), errors="replace"):
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 3 and parts[1] == source:
                sha, _src, url = parts[0], parts[1], parts[2]
                host = urllib.parse.urlsplit(url).netloc if url.startswith("http") else ""
                m[sha] = host
    except OSError:
        pass
    return m


def extract(directory, host_of=None):
    eps, params = set(), set()
    per_host = {}
    jl = jsluice_bin()
    host_of = host_of or {}
    for fp in glob.glob(os.path.join(directory, "*.js")):
        h = host_of.get(os.path.basename(fp)[:-3], "")
        bucket = per_host.setdefault(h, set())
        r = subprocess.run([jl, "urls", fp], capture_output=True, text=True)
        for line in r.stdout.splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            u = row.get("url") or ""
            if u and not NOISE.search(u):
                ep = u.split("?")[0].rstrip("/")
                eps.add(ep)
                bucket.add(ep)
            for q in row.get("queryParams") or []:
                params.add(q)
            for q in row.get("bodyParams") or []:
                params.add("body:" + q)
    return eps, params, per_host


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    ap.add_argument("--fetch-live", action="store_true", help="download the live bundles (1/s per host)")
    ap.add_argument("--max-live", type=int, default=120)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    out = os.path.join(camp, "state", "js-diff")
    os.makedirs(out, exist_ok=True)
    man = []

    # historical: disk bodies first, archived urls next
    hist_bodies = glob.glob(os.path.join(camp, "state", "historical", "*", "js", "*"))
    for fp in hist_bodies:
        try:
            data = open(fp, "rb").read()
        except OSError:
            continue
        sha, n = store(out, "hist", fp, data)
        man.append((sha, "hist", fp, n))
    arch_urls = []
    for f in glob.glob(os.path.join(camp, "urls", "*.arch.txt")):
        for line in open(f, errors="replace"):
            u = line.strip()
            if u.lower().endswith((".js", ".mjs")) or ".js?" in u.lower():
                arch_urls.append(u)
    # a bounded sample of archived urls, one per host+path
    _last = None
    for u in list(dict.fromkeys(arch_urls))[: a.max_live]:
        _h = urllib.parse.urlsplit(u).netloc
        if _h == _last:
            time.sleep(1)  # 1 request/second per host
        _last = _h
        data = fetch(u)
        if data:
            sha, n = store(out, "hist", u, data)
            man.append((sha, "hist", u, n))

    # live
    try:
        live_urls = [l.strip() for l in open(os.path.join(camp, "urls", "js_urls.txt")) if l.strip()]
    except OSError:
        live_urls = []
    if a.fetch_live:
        last_host = None
        for u in live_urls[: a.max_live]:
            host = urllib.parse.urlsplit(u).netloc
            if host != last_host:
                last_host = host
            else:
                time.sleep(1)  # 1 request/second per host
            data = fetch(u)
            if data:
                sha, n = store(out, "live", u, data)
                man.append((sha, "live", u, n))
    else:
        # without downloading, the already-mined live corpus still counts: state/tests raw JS
        for fp in glob.glob(os.path.join(camp, "state", "tests", "**", "raw", "**", "*.js"), recursive=True):
            try:
                data = open(fp, "rb").read()
            except OSError:
                continue
            sha, n = store(out, "live", fp, data)
            man.append((sha, "live", fp, n))

    with open(os.path.join(out, "manifest.tsv"), "w") as fh:
        fh.write("sha1\tsource\turl\tbytes\n")
        for r in man:
            fh.write("\t".join(map(str, r)) + "\n")

    le, lp, _ = extract(os.path.join(out, "live"), file_hosts(out, "live"))
    he, hp, he_host = extract(os.path.join(out, "hist"), file_hosts(out, "hist"))
    ext = os.path.join(out, "ext")
    os.makedirs(ext, exist_ok=True)
    for name, st in (("live_endpoints", le), ("live_params", lp), ("hist_endpoints", he), ("hist_params", hp)):
        open(os.path.join(ext, name + ".txt"), "w").write("\n".join(sorted(st)) + ("\n" if st else ""))
    zombie = sorted(he - le)
    param = sorted(hp - lp)
    open(os.path.join(out, "zombie_candidates.txt"), "w").write("\n".join(zombie) + ("\n" if zombie else ""))
    # the same candidates with the host they were served from: the probe needs it
    with open(os.path.join(out, "zombie_by_host.tsv"), "w") as fh:
        fh.write("host\tendpoint\n")
        for host, eps in sorted(he_host.items()):
            if not host:
                continue
            for ep in sorted(eps - le):
                fh.write(f"{host}\t{ep}\n")
    open(os.path.join(out, "param_candidates.txt"), "w").write("\n".join(param) + ("\n" if param else ""))
    print(f"bundles: live {len(glob.glob(os.path.join(out,'live','*.js')))} / hist {len(glob.glob(os.path.join(out,'hist','*.js')))}")
    print(f"endpoints: live {len(le)} / hist {len(he)} -> {len(zombie)} zombie candidate(s)")
    print(f"params:    live {len(lp)} / hist {len(hp)} -> {len(param)} historical-only param(s)")
    for z in zombie[:8]:
        print("  zombie", z)


if __name__ == "__main__":
    sys.exit(main())

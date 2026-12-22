#!/usr/bin/env python3
"""sourcemap_archive.py - sourcemap hunting in archives (backlog C35).

A historical build often shipped its .map once and fixed it in the next build.
Wayback still has it. This tool asks the archive for <js-url>.map of archived
bundles, fetches a bounded snapshot, and expands sourcesContent when found.

    python3 sourcemap_archive.py --campaign ~/work/example-campaign [--max 40]

Output:
  state/sourcemaps_archive.tsv   js_url, map_url, snapshot_ts, status, sources
  state/tests/sourcemap-archive/src/<sha>/...   expanded original sources
Doctrine: 1 request/second, bounded, disk first.
"""
import argparse
import glob
import hashlib
import json
import os
import subprocess
import time
import urllib.parse

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
UA = "Mozilla/5.0 aiyzen-sourcemap-archive"


def curl(url, timeout=30):
    r = subprocess.run(["curl", "-sS", "-L", "-m", str(timeout), "-A", UA, url], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def cdx(url, retries=1):
    q = ("https://web.archive.org/cdx/search/cdx?url=" + urllib.parse.quote(url) +
         "&output=json&collapse=digest&fl=timestamp,original,statuscode&limit=20")
    raw = curl(q, 45)
    if not raw.lstrip().startswith("[") and retries:
        time.sleep(10)  # Wayback is flaky: one retry, then it is "unavailable"
        return cdx(url, retries - 1)
    if not raw.lstrip().startswith("["):
        return None
    try:
        rows = json.loads(raw)
    except ValueError:
        return None
    return [r for r in rows[1:] if len(r) >= 3 and r[2] == "200"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    ap.add_argument("--max", type=int, default=40)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    js = []
    for f in glob.glob(os.path.join(camp, "urls", "*.arch.txt")):
        for line in open(f, errors="replace"):
            u = line.strip()
            if u.lower().endswith((".js", ".mjs")) or ".js?" in u.lower():
                js.append(u)
    js = list(dict.fromkeys(js))[: a.max]
    outdir = os.path.join(camp, "state", "tests", "sourcemap-archive")
    os.makedirs(outdir, exist_ok=True)
    rows = []
    for u in js:
        snaps = cdx(u + ".map")
        time.sleep(1)
        if snaps is None:
            rows.append((u, u + ".map", "unavailable", "archive unavailable", 0))
            continue
        if not snaps:
            rows.append((u, u + ".map", "none", "no archived map", 0))
            continue
        ts, orig, _ = snaps[-1]
        body = curl(f"https://web.archive.org/web/{ts}id_/{orig}")
        time.sleep(1)
        try:
            m = json.loads(body)
            srcs = m.get("sources") or []
            contents = m.get("sourcesContent") or []
        except ValueError:
            rows.append((u, u + ".map", ts, "not json", 0))
            continue
        if not m.get("mappings"):
            rows.append((u, u + ".map", ts, "no mappings", len(srcs)))
            continue
        d = os.path.join(outdir, "src", hashlib.sha1(u.encode()).hexdigest()[:10])
        n = 0
        for name, content in zip(srcs, contents):
            if not content:
                continue
            safe = name.replace("..", "_").lstrip("/").replace(":", "_")
            fp = os.path.join(d, safe)
            os.makedirs(os.path.dirname(fp), exist_ok=True)
            open(fp, "w").write(content)
            n += 1
        rows.append((u, u + ".map", ts, "expanded", n))
        print(f"  MAP {u[:70]} -> {n} source file(s)")
    with open(os.path.join(camp, "state", "sourcemaps_archive.tsv"), "w") as fh:
        fh.write("js_url\tmap_url\tsnapshot_ts\tstatus\tsources\n")
        for r in rows:
            fh.write("\t".join(map(str, r)) + "\n")
    hits = sum(1 for r in rows if r[3] == "expanded")
    print(f"{len(rows)} archived JS url(s), {hits} sourcemap(s) expanded")


if __name__ == "__main__":
    main()

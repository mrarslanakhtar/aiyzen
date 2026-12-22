#!/usr/bin/env python3
"""zombie_probe.py - probe and rank the JS-diff zombie candidates (backlog C10).

A zombie candidate is a route only the historical bundles know. This tool asks
each one on the host it was served from, with a per-host 404 baseline so an SPA
catch-all is never counted, and ranks what answered:

    ALIVE_200   a real 2xx body (not the catch-all)
    ALIVE_AUTH  401/403/405/415/422 - the handler exists, auth/method missing
    REDIRECT    3xx (record the final URL: a login page is not a handler)
    DEAD        404/410 or the baseline shell
    ERROR       transport failure

    python3 zombie_probe.py --campaign ~/work/example-campaign [--limit 200]

Output:
  state/js-diff/probed.tsv        host endpoint status size sha class baseline
  state/js-diff/probed.txt       one line per non-dead result
  state/js-diff/ranked_alive.tsv  ALIVE_200 first, then ALIVE_AUTH, then REDIRECT
Doctrine: 1 request/second per host, 2 hosts in parallel, GET only.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
UA = "Mozilla/5.0 (X11; Linux x86_64) aiyzen-zombie-probe"
AUTH = {"401", "403", "405", "415", "422"}


def get(host, path, follow=False):
    with tempfile.TemporaryDirectory() as td:
        body = os.path.join(td, "b")
        cmd = ["curl", "-sS", "-m", "12", "-A", UA, "-o", body,
               "-w", "%{http_code}\t%{size_download}\t%{url_effective}"]
        if follow:
            cmd.insert(1, "-L")
        r = subprocess.run(cmd + [f"https://{host}{path}"], capture_output=True, text=True)
        if r.returncode != 0:
            return "0", "0", "", ""
        code, size, final = (r.stdout.split("\t") + ["", "", ""])[:3]
        try:
            data = open(body, "rb").read()
        except OSError:
            data = b""
        return code, size, hashlib.sha256(data).hexdigest()[:12], final


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    ap.add_argument("--limit", type=int, default=200)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    src = os.path.join(camp, "state", "js-diff", "zombie_by_host.tsv")
    rows = []
    try:
        for line in open(src, errors="replace"):
            parts = line.rstrip("\n").split("\t")
            if len(parts) == 2 and parts[0] != "host":
                rows.append(tuple(parts))
    except OSError:
        sys.exit(f"no {src}: run js_diff.py first")
    rows = rows[: a.limit]
    hosts = sorted({h for h, _ in rows})
    baseline = {}
    for h in hosts:  # one control per host
        code, size, sha, _ = get(h, "/" + os.urandom(6).hex())
        baseline[h] = (code, size, sha)
        time.sleep(1)
    out = []
    by_host = {}
    for h, ep in rows:
        by_host.setdefault(h, []).append(ep)

    def job(h):
        res = []
        for ep in by_host[h]:
            res.append(one(h, ep))
            time.sleep(1)  # 1 rps per host, strictly sequential for this host
        return res

    def one(h, ep):
        code, size, sha, final = get(h, ep)
        if code == "0":
            cls = "ERROR"
        elif code[:1] == "2":
            cls = "DEAD" if (code, size, sha) == baseline[h] else "ALIVE_200"
        elif code in AUTH:
            cls = "ALIVE_AUTH"
        elif code[:1] == "3":
            cls = "REDIRECT"
        else:
            cls = "DEAD"
        return (h, ep, code, size, sha, cls, f"{baseline[h][0]}({baseline[h][1]}B)", final)
    with ThreadPoolExecutor(max_workers=2) as ex:
        for res in ex.map(job, sorted(by_host)):
            out.extend(res)
    with open(os.path.join(camp, "state", "js-diff", "probed.tsv"), "w") as fh:
        fh.write("host\tendpoint\tstatus\tsize\tsha\tclass\tbaseline\tfinal_url\n")
        for r in out:
            fh.write("\t".join(map(str, r)) + "\n")
    rank = {"ALIVE_200": 0, "ALIVE_AUTH": 1, "REDIRECT": 2}
    alive = sorted([r for r in out if r[5] in rank], key=lambda r: (rank[r[5]], r[0], r[1]))
    with open(os.path.join(camp, "state", "js-diff", "probed.txt"), "w") as fh:
        for r in alive:
            fh.write(f"{r[5]:10s} {r[0]:25s} {r[1]:45s} -> {r[2]} {r[3]}B {r[8] if len(r) > 8 else ''}\n")
    with open(os.path.join(camp, "state", "js-diff", "ranked_alive.tsv"), "w") as fh:
        fh.write("rank\thost\tendpoint\tstatus\tsize\tclass\tfinal_url\n")
        for i, r in enumerate(alive, 1):
            fh.write(f"{i}\t{r[0]}\t{r[1]}\t{r[2]}\t{r[3]}\t{r[5]}\t{r[8] if len(r) > 8 else ''}\n")
    counts = {}
    for r in out:
        counts[r[5]] = counts.get(r[5], 0) + 1
    print(f"{len(out)} probed on {len(hosts)} host(s): {counts}")
    for r in alive[:10]:
        print(f"  {r[5]:10s} {r[0]:24s} {r[1]:40s} {r[2]} {r[3]}B")


if __name__ == "__main__":
    main()

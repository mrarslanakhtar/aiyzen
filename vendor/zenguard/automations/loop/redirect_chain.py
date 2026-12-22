#!/usr/bin/env python3
"""redirect_chain.py - redirect chain analysis (backlog C26).

Every hop is recorded: a redirect that leaves the host, changes the scheme, or
lands on a login page tells you where the app really lives (and sometimes that a
parameter drives it). Loops and cross-domain hops are flagged.

    python3 redirect_chain.py --campaign ~/work/example-campaign [--hosts 60] [--max-hops 8]

Output:
  state/redirect_chains.tsv   host, path, hop, url, status, location, cross_domain
  state/redirect_external.txt unique external domains reached
Doctrine: 1 request/second per host, 2 hosts in parallel, GET only.
"""
import argparse
import os
import subprocess
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
UA = "Mozilla/5.0 (X11; Linux x86_64) aiyzen-redirect"
PATHS = ["/", "/login", "/admin", "/api", "/dashboard"]


def head(url):
    r = subprocess.run(["curl", "-sS", "-m", "12", "-A", UA, "-o", "/dev/null",
                        "-w", "%{http_code}\t%{redirect_url}", url], capture_output=True, text=True)
    if r.returncode != 0:
        return "0", ""
    code, loc = (r.stdout.split("\t") + ["", ""])[:2]
    return code, loc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    ap.add_argument("--hosts", type=int, default=60)
    ap.add_argument("--max-hops", type=int, default=8)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    try:
        hosts = [l.strip() for l in open(os.path.join(camp, "state", "live.txt")) if l.strip()][: a.hosts]
    except OSError:
        hosts = []
    rows = []

    def job(host):
        local = []
        for path in PATHS:
            url = f"https://{host}{path}"
            seen = set()
            for hop in range(a.max_hops + 1):
                if url in seen:
                    local.append((host, path, hop, url, "LOOP", "", ""))
                    break
                seen.add(url)
                code, loc = head(url)
                time.sleep(1)  # 1 request/second per host
                cross = ""
                if loc:
                    lh = urllib.parse.urlsplit(loc).hostname or ""
                    cross = "yes" if lh and lh != host else ""
                local.append((host, path, hop, url, code, loc[:120], cross))
                if not loc or not code.startswith("3"):
                    break
                url = loc
        return local

    with ThreadPoolExecutor(max_workers=2) as ex:
        for local in ex.map(job, hosts):
            rows += local
    st = os.path.join(camp, "state")
    os.makedirs(st, exist_ok=True)
    with open(os.path.join(st, "redirect_chains.tsv"), "w") as fh:
        fh.write("host\tpath\thop\turl\tstatus\tlocation\tcross_domain\n")
        for r in rows:
            fh.write("\t".join(map(str, r)) + "\n")
    ext = sorted({urllib.parse.urlsplit(r[5]).hostname for r in rows if r[6] == "yes" and r[5]})
    open(os.path.join(st, "redirect_external.txt"), "w").write("\n".join(ext) + ("\n" if ext else ""))
    hops = sum(1 for r in rows if r[2] > 0)
    print(f"{len(hosts)} host(s), {len(rows)} rows, {hops} extra hop(s), {len(ext)} external domain(s)")
    for d in ext[:10]:
        print("  external ->", d)


if __name__ == "__main__":
    main()

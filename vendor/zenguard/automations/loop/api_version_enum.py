#!/usr/bin/env python3
"""api_version_enum.py - hidden API version enumeration (backlog C23).

Old and internal API families stay mounted long after the UI moved on:
/api/v1 next to /api/internal, /Api/V2, //api, /api/./v1. This tool probes the
families, with a per-host random baseline so an SPA catch-all is never counted,
and classifies every answer.

    python3 api_version_enum.py --campaign ~/work/example-campaign [--hosts 25]

Classes: ALIVE (2xx), REDIRECT (3xx, Location recorded), AUTH (401/403/407),
METHOD (405), VALIDATED (400/422 - the route parsed the request), SERVER_ERR (5xx),
DEAD (404/410 or the baseline), ERROR (transport).
Output:
  state/api_versions.tsv        host, path, status, size, location, class
  state/api_versions_alive.txt  every non-dead answer
Doctrine: 1 request/second per host, 2 hosts in parallel, GET/HEAD only.
"""
import argparse
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
UA = "Mozilla/5.0 (X11; Linux x86_64) aiyzen-api-version"
FAMILIES = ["api", "api/v1", "api/v2", "api/v3", "api/v0", "api/beta", "api/internal",
            "api/private", "api/admin", "api/legacy", "api/old", "api/next", "api/dev",
            "api/test", "api/staging", "v1", "v2", "v3", "v4", "internal", "private",
            "admin", "beta", "legacy", "old", "next", "dev", "API", "Api", "api/V1", "api/V2",
            "api/1", "api/2", "api/current", "api/latest"]
VARIANTS = {"//{p}": lambda p: "//" + p, "/{p}/": lambda p: "/" + p + "/",
            "/./{p}": lambda p: "/./" + p}
SPECIAL = {"/%76%31": "/%76%31", "/api/%76%31": "/api/%76%31", "/api/./v1": "/api/./v1",
           "/api//v1": "/api//v1", "/api/v1/;": "/api/v1/;"}


def get(host, path, timeout=12):
    r = subprocess.run(["curl", "-sS", "-m", str(timeout), "-A", UA, "-o", "/dev/null",
                        "-w", "%{http_code}\t%{size_download}\t%{redirect_url}",
                        f"https://{host}{path}"], capture_output=True, text=True)
    if r.returncode != 0:
        return "0", "0", ""
    code, size, loc = (r.stdout.split("\t") + ["", "", ""])[:3]
    return code, size, loc


def classify(code, size, base):
    if code == "0":
        return "ERROR"
    if (code, size) == base:
        return "DEAD"
    if code.startswith("2"):
        return "ALIVE"
    if code.startswith("3"):
        return "REDIRECT"
    if code in ("401", "403", "407"):
        return "AUTH"
    if code == "405":
        return "METHOD"
    if code in ("400", "422"):
        return "VALIDATED"
    if code.startswith("5"):
        return "SERVER_ERR"
    return "DEAD"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    ap.add_argument("--hosts", type=int, default=25)
    ap.add_argument("--variants", action="store_true", help="also probe path-normalisation variants")
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    try:
        hosts = [l.strip() for l in open(os.path.join(camp, "state", "live.txt")) if l.strip()][: a.hosts]
    except OSError:
        hosts = []
    paths = ["/" + f for f in FAMILIES]
    if a.variants:
        for fam in ("api", "api/v1", "api/v2"):
            paths += [fn("/" + fam) for fn in VARIANTS.values()]
        paths += list(SPECIAL)

    def job(host):
        rows = []
        rnd = os.urandom(6).hex()
        bcode, bsize, _ = get(host, "/" + rnd)
        base = (bcode, bsize)
        time.sleep(1)
        for p in paths:
            code, size, loc = get(host, p)
            rows.append((host, p, code, size, loc[:80], classify(code, size, base)))
            time.sleep(1)  # 1 request/second per host
        return rows

    out = []
    with ThreadPoolExecutor(max_workers=2) as ex:
        for rows in ex.map(job, hosts):
            out += rows
    st = os.path.join(camp, "state")
    os.makedirs(st, exist_ok=True)
    with open(os.path.join(st, "api_versions.tsv"), "w") as fh:
        fh.write("host\tpath\tstatus\tsize\tlocation\tclass\n")
        for r in out:
            fh.write("\t".join(map(str, r)) + "\n")
    alive = [r for r in out if r[5] not in ("DEAD", "ERROR")]
    open(os.path.join(st, "api_versions_alive.txt"), "w").write(
        "\n".join(f"https://{r[0]}{r[1]}\t{r[2]}\t{r[5]}" for r in alive) + ("\n" if alive else ""))
    import collections
    cnt = collections.Counter(r[5] for r in out)
    print(f"{len(hosts)} host(s), {len(paths)} path(s), {len(out)} request(s): {dict(cnt)}")
    for r in [x for x in alive if x[5] in ("ALIVE", "AUTH", "VALIDATED", "METHOD")][:10]:
        print(f"  {r[5]:10s} {r[0]:32s} {r[1]:18s} {r[2]} {r[3]}B {r[4]}")


if __name__ == "__main__":
    main()

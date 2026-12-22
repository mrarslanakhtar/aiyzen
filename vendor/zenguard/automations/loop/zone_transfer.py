#!/usr/bin/env python3
"""zone_transfer.py - AXFR attempts with per-round retries (backlog C38).

A zone transfer is rare but total: every name in the zone at once. This tool
tries every nameserver of every estate domain (bounded), records the exact
answer (refused, failed, or a real transfer) and keeps a transferred zone.

    python3 zone_transfer.py --campaign ~/work/example-campaign

Output:
  state/axfr.tsv                 domain, ns, status(ok|refused|failed|timeout), records
  state/axfr/<domain>.zone.txt   only when a transfer really succeeded
Doctrine: one query per NS, 10 s timeout, no retry storm.
"""
import argparse
import json
import os
import subprocess


def dig(name, rtype):
    r = subprocess.run(["dig", "+short", name, rtype], capture_output=True, text=True, timeout=15)
    return [l.strip().rstrip(".") for l in r.stdout.splitlines() if l.strip() and not l.startswith(";")]


def axfr(ns, domain):
    try:
        r = subprocess.run(["dig", f"@{ns}", domain, "AXFR", "+time=10", "+tries=1"],
                           capture_output=True, text=True, timeout=25)
    except subprocess.TimeoutExpired:
        return "timeout", 0, ""
    out = r.stdout
    if "Transfer failed" in out or "communications error" in out:
        return "failed", 0, ""
    if "Connection timed out" in out or "no servers could be reached" in out:
        return "timeout", 0, ""
    if "XFR size" in out or out.count("\n") > 2:
        n = out.count("\n")
        return "ok", n, out
    if "REFUSED" in out or "refused" in out.lower():
        return "refused", 0, ""
    return "refused", 0, ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign")))
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    try:
        doms = sorted(json.load(open(os.path.join(camp, "state", "estate.json")))["domains"])
    except (OSError, ValueError, KeyError):
        doms = []
    outdir = os.path.join(camp, "state", "axfr")
    os.makedirs(outdir, exist_ok=True)
    rows, ok = [], 0
    for d in doms:
        for ns in dig(d, "NS"):
            status, n, zone = axfr(ns, d)
            rows.append((d, ns, status, n))
            if status == "ok":
                ok += 1
                open(os.path.join(outdir, f"{d}.zone.txt"), "w").write(zone)
            print(f"  {d:32s} @ {ns:35s} {status} ({n})")
    with open(os.path.join(camp, "state", "axfr.tsv"), "w") as fh:
        fh.write("domain\tns\tstatus\trecords\n")
        for r in rows:
            fh.write("\t".join(map(str, r)) + "\n")
    print(f"{len(doms)} domain(s), {len(rows)} NS quer(ies), {ok} real transfer(s)")


if __name__ == "__main__":
    main()

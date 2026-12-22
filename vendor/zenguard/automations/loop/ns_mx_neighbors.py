#!/usr/bin/env python3
"""ns_mx_neighbors.py - NS/MX neighbour analysis (backlog C34).

Domains that share a nameserver pair or a mail exchanger are one operational
family. This tool records NS/MX/SPF per estate domain, resolves the mail hosts,
and groups the domains by what they share. (A true reverse-NS database is not
available here; the grouping is over the known estate plus resolved mail hosts.)

    python3 ns_mx_neighbors.py --campaign ~/work/example-campaign

Output:
  state/ns_mx.tsv        domain, kind(NS|MX|SPF|MX_PTR), value
  state/ns_mx_groups.json {shared_ns: {ns_pair: [domains]}, shared_mx: {mx: [domains]}}
Doctrine: one resolver, sequential queries.
"""
import argparse
import collections
import json
import os
import subprocess


def dig(name, rtype):
    r = subprocess.run(["dig", "+short", name, rtype], capture_output=True, text=True, timeout=15)
    # dig warnings/comments (";; Warning: ...") are not records
    return [l.strip().rstrip(".") for l in r.stdout.splitlines()
            if l.strip() and not l.strip().startswith(";")]


def main():
    camp = os.path.abspath(os.path.expanduser(os.environ.get("AIYZEN_CAMPAIGN", "~/work/example-campaign")))
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=camp)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    try:
        doms = sorted(json.load(open(os.path.join(camp, "state", "estate.json")))["domains"])
    except (OSError, ValueError, KeyError):
        doms = []
    rows, ns_by_dom, mx_by_dom = [], {}, {}
    for d in doms:
        ns = tuple(sorted(dig(d, "NS")))
        # MX comes as "10 mail.example." - keep the priority for the record, the host for lookups
        mx = tuple(sorted(dig(d, "MX")))
        spf = [t for t in dig(d, "TXT") if t.lower().startswith("v=spf1")]
        ns_by_dom[d] = ns
        mx_by_dom[d] = mx
        for x in ns:
            rows.append((d, "NS", x))
        for x in mx:
            rows.append((d, "MX", x))
        for x in spf:
            rows.append((d, "SPF", x))
        for m in mx:
            host = m.split()[-1] if m.split() else m
            for ptr in dig(host, "PTR"):
                rows.append((d, "MX_PTR", f"{host} -> {ptr}"))
            for ip in dig(host, "A"):
                rows.append((d, "MX_A", f"{host} -> {ip}"))
    ns_groups = collections.defaultdict(list)
    for d, ns in ns_by_dom.items():
        if ns:
            ns_groups["|".join(ns)].append(d)
    mx_groups = collections.defaultdict(list)
    for d, mx in mx_by_dom.items():
        for m in mx:
            mx_groups[m].append(d)
    st = os.path.join(camp, "state")
    with open(os.path.join(st, "ns_mx.tsv"), "w") as fh:
        fh.write("domain\tkind\tvalue\n")
        for r in rows:
            fh.write("\t".join(r) + "\n")
    json.dump({"shared_ns": {k: v for k, v in ns_groups.items() if len(v) > 1},
               "shared_mx": {k: v for k, v in mx_groups.items() if len(v) > 1}},
              open(os.path.join(st, "ns_mx_groups.json"), "w"), indent=2)
    print(f"{len(doms)} domain(s), {len(rows)} row(s), "
          f"{sum(1 for v in ns_groups.values() if len(v) > 1)} shared NS group(s), "
          f"{sum(1 for v in mx_groups.values() if len(v) > 1)} shared MX host(s)")
    for k, v in list(ns_groups.items())[:3]:
        if len(v) > 1:
            print(f"  NS {k[:60]:60s} {v[:4]}")


if __name__ == "__main__":
    main()

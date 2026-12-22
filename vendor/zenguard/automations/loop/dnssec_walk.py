#!/usr/bin/env python3
"""dnssec_walk.py - NSEC zone walk (backlog C19).

A DNSSEC-signed zone that uses NSEC (not NSEC3) hands out its whole name space
one record at a time: each NSEC names the next owner. This walks that chain,
bounded, and records every name.

    python3 dnssec_walk.py --campaign ~/work/example-campaign [--max-names 500]

States per domain: unsigned, nsec (walked), nsec3 (hashed, not enumerable),
no-dnskey, error.
Output:
  state/dnssec_walk.tsv   domain, state, names_found
  urls/dnssec_names.txt  every name the walk returned
Doctrine: one resolver, sequential queries, bounded.
"""
import argparse
import json
import os
import sys

try:
    import dns.flags
    import dns.message
    import dns.name
    import dns.query
    import dns.rdatatype
except ImportError:
    sys.exit("dnspython missing (pip3 install --user dnspython)")

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))


def q(name, rtype, resolver):
    m = dns.message.make_query(name, rtype, want_dnssec=True)
    try:
        r = dns.query.udp(m, resolver, timeout=8)
    except Exception:  # noqa: BLE001
        return None
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    ap.add_argument("--resolver", default=None, help="default: the system resolver from /etc/resolv.conf")
    ap.add_argument("--max-names", type=int, default=500)
    a = ap.parse_args()
    resolver = a.resolver
    if not resolver:
        for line in open("/etc/resolv.conf"):
            if line.startswith("nameserver"):
                resolver = line.split()[1]
                break
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    try:
        dom = json.load(open(os.path.join(camp, "state", "estate.json")))["domains"]
    except (OSError, ValueError, KeyError):
        dom = {}
    rows, all_names = [], set()
    for d in sorted(dom):
        r = q(d, dns.rdatatype.DNSKEY, resolver)
        if r is None:
            rows.append((d, "error", 0))
            continue
        has_key = any(rr.rdtype == dns.rdatatype.DNSKEY for rr in r.answer)
        if not has_key:
            rows.append((d, "unsigned", 0))
            continue
        names = set()
        cur = dns.name.from_text(d)
        start = cur
        state = "nsec"
        for _ in range(a.max_names):
            r = q(cur.to_text(), dns.rdatatype.NSEC, resolver)
            if r is None or r.rcode() != 0:
                state = "error"
                break
            nxt = None
            for rr in r.answer:
                if rr.rdtype == dns.rdatatype.NSEC:
                    nxt = rr
                    break
            if nxt is None:
                # NSEC absent but zone signed: NSEC3 (hashed) or a white lie
                r3 = q(cur.to_text(), dns.rdatatype.NSEC3PARAM, resolver)
                # NSEC3PARAM in authority means the zone prefers NSEC3, but every
                # NSEC we followed named a real owner: keep those names
                state = "nsec3" if (r3 and any(rr.rdtype == dns.rdatatype.NSEC3PARAM for rr in r3.authority + r3.answer)) else "partial"
                break
            names.add(cur.to_text().rstrip("."))
            nxt_name = nxt[0].next  # RRset -> rdata.next
            if nxt_name == start:
                break
            cur = nxt_name
        names.discard("")
        all_names |= names
        rows.append((d, state, len(names)))
        print(f"{d:32s} {state:8s} {len(names)} names")
    st = os.path.join(camp, "state")
    os.makedirs(st, exist_ok=True)
    with open(os.path.join(st, "dnssec_walk.tsv"), "w") as fh:
        fh.write("domain\tstate\tnames_found\n")
        for r in rows:
            fh.write("\t".join(map(str, r)) + "\n")
    open(os.path.join(camp, "urls", "dnssec_names.txt"), "w").write("\n".join(sorted(all_names)) + ("\n" if all_names else ""))
    print(f"{len(rows)} domain(s), {len(all_names)} name(s) walked")


if __name__ == "__main__":
    main()

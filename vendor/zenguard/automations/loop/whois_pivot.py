#!/usr/bin/env python3
"""whois_pivot.py - registrant pivot over the estate (backlog C33).

WHOIS/RDAP is redacted for many TLDs, but when it answers it names the owner.
Grouping every estate domain by registrant shows which domains share one owner
and which "affiliate" is really an unrelated namesake.

    python3 whois_pivot.py --campaign ~/work/example-campaign

Output:
  state/whois_pivot.tsv   domain, registrar, registrant, email, created, expires, ns
  state/whois_groups.json {org: [domains]}, {email: [domains]}
A true reverse-WHOIS service (Whoxy/ViewDNS) needs a key: recorded gap, not faked.
Doctrine: one whois per domain, sequential.
"""
import argparse
import collections
import json
import os
import re
import subprocess

FIELDS = {"registrar": r"(?i)^\s*registrar\s*:\s*(.+)$",
          "registrant": r"(?i)^\s*(?:registrant organization|registrant name|org-name|holder)\s*:\s*(.+)$",
          "email": r"(?i)^\s*(?:registrant email|e-mail|email)\s*:\s*(.+)$",
          "created": r"(?i)^\s*(?:creation date|created|registered)\s*:\s*(.+)$",
          "expires": r"(?i)^\s*(?:registry expiry date|expiry date|expires)\s*:\s*(.+)$"}


def whois(domain, timeout=25):
    try:
        r = subprocess.run(["whois", domain], capture_output=True, text=True, timeout=timeout)
        return r.stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign")))
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    try:
        doms = sorted(json.load(open(os.path.join(camp, "state", "estate.json")))["domains"])
    except (OSError, ValueError, KeyError):
        doms = []
    rows = []
    by_org, by_mail = collections.defaultdict(list), collections.defaultdict(list)
    for d in doms:
        out = whois(d)
        rec = {"domain": d}
        for k, rx in FIELDS.items():
            vals = {m.group(1).strip().rstrip(".") for m in re.finditer(rx, out, re.M)}
            vals = {v for v in vals if v and "redacted" not in v.lower() and "not disclosed" not in v.lower()}
            # a captured value that is itself a field header is the next line, not the value
            vals = {v for v in vals if not re.match(r"(?i)^(registrant|admin|tech|billing|name server|registrar)\b[^:]*:", v)}
            if k == "registrant":
                # a whois line can carry the next field inline: cut at it
                vals = {re.split(r"(?i);\s*(?:registrant|admin|tech|billing)\b", v)[0].strip() for v in vals}
            rec[k] = ";".join(sorted(v for v in vals if v))[:120]
        ns = sorted({m.group(1).strip().rstrip(".") for m in re.finditer(r"(?im)^\s*name server\s*:\s*(\S+)", out)})
        rec["ns"] = ",".join(ns)[:120]
        rows.append(rec)
        if rec["registrant"]:
            by_org[rec["registrant"].lower()].append(d)
        if rec["email"]:
            by_mail[rec["email"].lower()].append(d)
    st = os.path.join(camp, "state")
    os.makedirs(st, exist_ok=True)
    with open(os.path.join(st, "whois_pivot.tsv"), "w") as fh:
        fh.write("domain\tregistrar\tregistrant\temail\tcreated\texpires\tns\n")
        for r in rows:
            fh.write("\t".join(r[k] for k in ("domain", "registrar", "registrant", "email", "created", "expires", "ns")) + "\n")
    json.dump({"org": {k: v for k, v in by_org.items() if v},
               "email": {k: v for k, v in by_mail.items() if v}},
              open(os.path.join(st, "whois_groups.json"), "w"), indent=2)
    redacted = sum(1 for r in rows if not r["registrant"] and not r["email"])
    print(f"{len(rows)} domain(s), {len(by_org)} registrant group(s), {len(by_mail)} email group(s), {redacted} fully redacted")
    for k, v in list(by_org.items())[:5]:
        print(f"  {k[:50]:50s} {v[:4]}")


if __name__ == "__main__":
    main()

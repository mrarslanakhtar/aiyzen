#!/usr/bin/env python3
"""estate_map.py - step 0 of every campaign: know the target before testing.

Reads the scope contract and everything already on disk, and writes
state/estate.json: companies/brands, domains (+ wildcard status when known),
IPs, ASNs, apps and packages, with a gap list for what discovery still owes.

Offline by default. `--online` adds bounded whois/ASN lookups for IPs that have
no ASN yet (max 1 request/second, only for IPs already in scope).

    python3 estate_map.py --campaign ~/work/acme
    python3 estate_map.py --campaign ~/work/acme --online
"""
import argparse
import ipaddress
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loop_paths import campaign, target as _target  # noqa: E402
CAMP = None  # resolved in main() from --campaign/env
TARGET = None  # resolved in main()


def load_json(path, default):
    try:
        return json.load(open(path))
    except (OSError, ValueError):
        return default


def _is_ip(v):
    try:
        ipaddress.ip_address(v)
        return True
    except ValueError:
        return False


def read_lines(path):
    try:
        return [l.strip() for l in open(path, errors="replace") if l.strip()]
    except OSError:
        return []


def asn_lookup(ip, cache):
    if ip in cache:
        return cache[ip]
    try:
        out = subprocess.run(["whois", ip], capture_output=True, text=True, timeout=20).stdout
        m = re.search(r"(?im)^(?:origin|originas|origin_as|aut-num|bgp-origin)\s*:\s*(AS\d+)", out) \
            or re.search(r"\bAS(\d{2,6})\b", out)
        asn = ""
        if m:
            asn = m.group(1).upper()
            if not asn.startswith("AS"):
                asn = "AS" + asn
        org = ""
        mo = re.search(r"(?im)^(?:org-name|orgname|netname|descr|Organization)\s*:\s*(.+)$", out)
        if mo:
            org = mo.group(1).strip()[:80]
        cache[ip] = {"asn": asn, "org": org}
    except (OSError, subprocess.TimeoutExpired):
        cache[ip] = {"asn": "", "org": ""}
    time.sleep(1)
    return cache[ip]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--campaign", default=None)
    ap.add_argument("--online", action="store_true", help="bounded whois for IPs without an ASN")
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign)) if a.campaign else campaign()
    global CAMP, TARGET; CAMP = camp; TARGET = _target(camp)
    st = os.path.join(camp, "state")
    scope = load_json(os.path.join(st, "scope.json"), {})
    tokens = [t for t in scope.get("in_scope", []) if isinstance(t, str)]
    seeds = scope.get("seeds", [])

    domains, wildcards, ips, cidrs = {}, {}, set(), []
    for t in tokens:
        t = t.strip()
        try:
            net = ipaddress.ip_network(t, strict=False)
            cidrs.append(str(net))
            continue
        except ValueError:
            pass
        if t.startswith("/") and t.endswith("/"):
            continue  # URL regex rule
        host = t.split(":")[0].split("/")[0].lower()
        if not host or re.match(r"^\d+\.\d+\.\d+\.\d+$", host):
            if host:
                ips.add(host)
            continue
        apex = ".".join(host.lstrip("*.").split(".")[-2:])
        domains.setdefault(apex, set())
        if host.startswith("*") or t.startswith("**."):
            wildcards.setdefault(apex, "declared")

    # everything discovered so far
    names = set()
    for rel in ("urls/subs_all.txt", "state/live.txt"):
        names.update(h.lower() for h in read_lines(os.path.join(camp, rel)))
    for n in names:
        apex = ".".join(n.lstrip("*.").split(".")[-2:])
        if apex:
            domains.setdefault(apex, set()).add(n)
    for row in read_lines(os.path.join(camp, "state", "httpx.jsonl")):
        try:
            r = json.loads(row)
        except ValueError:
            continue
        for ip in (r.get("a") or []) + (r.get("host_ip") and [r["host_ip"]] or []):
            if ip:
                ips.add(ip)

    # wildcard status from the host-coverage report / matrix raw when present
    for root, _dirs, files in os.walk(os.path.join(camp, "state", "tests")):
        for fn in files:
            if fn == "report.md" and "host-coverage" in root:
                try:
                    text = open(os.path.join(root, fn), errors="replace").read()
                except OSError:
                    continue
                for m in re.finditer(r"`(\*?\.?[a-z0-9-]+(?:\.[a-z0-9-]+)+)`\s*\|\s*\*{0,2}(yes|no|wildcard)", text, re.I):
                    wildcards[m.group(1).lstrip("*.")] = m.group(2).lower()

    cache = {}
    if a.online:
        for ip in sorted(ips):
            if not ip.replace(".", "").isdigit():
                continue
            r = asn_lookup(ip, cache)
            if r["asn"]:
                cache[ip] = r

    asns = {}
    for ip, r in cache.items():
        if r.get("asn"):
            asns.setdefault(r["asn"], {"org": r.get("org", ""), "ips": []})["ips"].append(ip)

    # company/proof edges recorded by osint-footprint and the recon skills
    relations = []
    for rel in ("osint/relations.jsonl", os.path.join("state", "osint", "relations.jsonl")):
        for line in read_lines(os.path.join(camp, rel)):
            try:
                relations.append(json.loads(line))
            except ValueError:
                pass
    for r in relations:
        for side in ("from", "to"):
            v = str(r.get(side, "")).strip().lower()
            if v and "." in v and not v.replace(".", "").isdigit():
                apex = ".".join(v.split(".")[-2:])
                domains.setdefault(apex, set()).add(v)

    # asset graph: every host/service node already modelled
    ag = load_json(os.path.join(camp, "state", "asset_graph.json"), {})
    for n in (ag.get("nodes") or []):
        val = str(n.get("value") or n.get("id") or "").lower()
        if n.get("type") in ("host", "subdomain", "service") and val:
            host = val.split(":")[0].split("/")[0]
            if "." in host:
                apex = ".".join(host.split(".")[-2:])
                domains.setdefault(apex, set()).add(host)

    # API specifications and packages
    specs = []
    sdir = os.path.join(camp, "state", "specs")
    if os.path.isdir(sdir):
        specs = sorted(f for f in os.listdir(sdir) if f.endswith((".json", ".yaml", ".yml")))
    packages = []
    for rel in ("state/packages.json", os.path.join("mine", "packages.txt")):
        fp = os.path.join(camp, rel)
        if os.path.isfile(fp):
            if fp.endswith(".json"):
                packages += list(load_json(fp, {}) or {})
            else:
                packages += read_lines(fp)

    # apps and packages if the campaign kept them
    apps = sorted(os.listdir(os.path.join(camp, "state", "apps"))) if os.path.isdir(os.path.join(camp, "state", "apps")) else []

    gaps = []
    for ap_, hosts in sorted(domains.items()):
        if not hosts:
            gaps.append(f"{ap_}: in scope but no host discovered yet")
        if ap_ not in wildcards:
            gaps.append(f"{ap_}: wildcard status unknown (run host-coverage)")
    if ips and not asns:
        gaps.append(f"{len(ips)} IP(s) without ASN (run with --online or osint-footprint)")
    for c in cidrs:
        net = ipaddress.ip_network(c, strict=False)
        discovered = [i for i in ips if _is_ip(i) and ipaddress.ip_address(i) in net]
        if net.num_addresses <= 256 and not discovered:
            gaps.append(f"{c}: CIDR declared but no IP from it discovered")

    estate = {
        "campaign": camp,
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "companies": sorted({d for d in domains}),
        "scope_tokens": len(tokens),
        "domains": {k: {"hosts": len(v), "host_list": sorted(v)[:200], "wildcard": wildcards.get(k, "unknown")} for k, v in sorted(domains.items())},
        "ips": sorted(ips),
        "cidrs": cidrs,
        "asns": asns,
        "apps": apps,
        "api_specs": specs,
        "packages": packages[:500],
        "company_edges": len(relations),
        "gaps": gaps,
    }
    os.makedirs(st, exist_ok=True)
    out = os.path.join(st, "estate.json")
    tmp = out + ".tmp"
    json.dump(estate, open(tmp, "w"), indent=2, sort_keys=True)
    os.replace(tmp, out)
    print(f"estate: {len(domains)} domain(s), {len(ips)} IP(s), {len(asns)} ASN(s), {len(apps)} app(s)")
    print(f"gaps:  {len(gaps)}")
    for g in gaps[:20]:
        print("  -", g)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()

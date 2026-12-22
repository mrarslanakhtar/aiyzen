#!/usr/bin/env python3
"""asn_ptr_sweep.py - ASN -> prefix -> PTR sweep automation (backlog C12).

Names on the target's own netblocks are the estate's surface that no CT log
needs to know. This tool resolves the ASN with Team Cymru whois (no API key),
takes the BGP prefix, samples it politely, and resolves PTR records.

    python3 asn_ptr_sweep.py --campaign ~/work/example-campaign [--max-ips 512]

Output:
  state/asn_ptr.tsv   ip  asn  prefix  ptr_names
  urls/asn_ptr.txt    every name found (feeds asset-harvest)
Doctrine: one whois per IP, PTR through dnsx with a rate limit, bounded sample.
"""
import argparse
import json
import ipaddress
import os
import subprocess
import sys

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))


def tool(name):
    for d in (os.path.expanduser("~/go/bin"), os.path.expanduser("~/.local/bin"), "/usr/bin", "/usr/local/bin"):
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    return name


def cymru(ip):
    """ASN + BGP prefix from Team Cymru whois (free, no key)."""
    try:
        r = subprocess.run(["whois", "-h", "whois.cymru.com", f" -v {ip}"], capture_output=True, text=True, timeout=25)
    except (OSError, subprocess.TimeoutExpired):
        return "", ""
    for line in r.stdout.splitlines():
        parts = [x.strip() for x in line.split("|")]
        if len(parts) >= 3 and parts[0].isdigit():
            return "AS" + parts[0], parts[2]
    return "", ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    ap.add_argument("--max-ips", type=int, default=512)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    seeds = set()
    try:
        d = json.load(open(os.path.join(camp, "state", "scope.json")))
        for t in d.get("in_scope", []):
            ip = str(t).split("/")[0].split(":")[0].strip()
            if ip.count(".") == 3 and ip.replace(".", "").isdigit():
                seeds.add(ip)
    except (OSError, ValueError):
        pass
    try:
        e = json.load(open(os.path.join(camp, "state", "estate.json")))
        for x in e.get("ips", []):
            ip = str(x).split(":")[0].strip()
            try:
                ipaddress.ip_address(ip)
                seeds.add(ip)
            except ValueError:
                pass
    except (OSError, ValueError):
        pass
    if not seeds:
        sys.exit("no seed IPs (scope.json / estate.json)")
    # a CDN /24 belongs to the CDN, not the target: sample it only when nothing else is left
    CDN_ASN = {"AS13335", "AS16509", "AS15169", "AS54113", "AS20940", "AS16625", "AS19551"}
    rows, targets = [], []
    for ip in sorted(seeds):
        asn, prefix = cymru(ip)
        if not prefix or "/" not in prefix:
            continue
        try:
            net = ipaddress.ip_network(prefix, strict=False)
        except ValueError:
            continue
        # the seed itself is the most interesting address of its net
        if net.num_addresses <= 256:
            sample = [ip] + [str(x) for x in net.hosts() if str(x) != ip]
        else:
            # polite: only the /24 that holds the seed, seed first
            sample = [ip] + [str(x) for x in ipaddress.ip_network(ip + "/24", strict=False).hosts()
                             if str(x) != ip]
        rows.append([ip, asn, prefix, 0 if asn in CDN_ASN else 1, sample])
    # one /24 once, target-owned first, and a fair share per /24 (round-robin)
    nets = {}
    for _ip, _asn, _prefix, prio, sample in sorted(rows, key=lambda r: -r[3]):
        net24 = _ip.rsplit(".", 1)[0]
        e = nets.setdefault(net24, {"prio": prio, "seeds": [], "sample": sample})
        if _ip not in e["seeds"]:
            e["seeds"].append(_ip)
            e["sample"] = e["seeds"] + [x for x in e["sample"] if x not in e["seeds"]]
    quota = max(1, a.max_ips // max(1, len(nets)))
    ordered = []
    for k in range(quota):
        for net24 in nets:
            if k < len(nets[net24]["sample"]):
                ordered.append(nets[net24]["sample"][k])
    targets = list(dict.fromkeys(ordered))[: a.max_ips]
    ptr, by_ip = {}, {}
    if targets:
        r = subprocess.run([tool("dnsx"), "-ptr", "-resp", "-silent", "-rl", "50"],
                           input="\n".join(targets), capture_output=True, text=True, timeout=1800)
        import re as _re
        ansi = _re.compile(r"\x1b\[[0-9;]*m")
        for line in r.stdout.splitlines():
            line = ansi.sub("", line).strip()
            if not line:
                continue
            m = _re.match(r"^(\S+)\s+.*\[([^\]]+)\]$", line)
            if m:  # "IP [PTR] [name]"
                ip, name = m.group(1), m.group(2).rstrip(".").lower()
                by_ip.setdefault(ip, []).append(name)
            else:
                name = line.rstrip(".").lower()
            ptr[name] = ptr.get(name, 0) + 1
    os.makedirs(os.path.join(camp, "state"), exist_ok=True)
    os.makedirs(os.path.join(camp, "urls"), exist_ok=True)
    with open(os.path.join(camp, "state", "asn_ptr.tsv"), "w") as fh:
        fh.write("ip\tasn\tprefix\tptr_names\n")
        for ip, asn, prefix, prio, _sample in rows:
            fh.write(f"{ip}\t{asn}\t{prefix}\t{','.join(sorted(set(by_ip.get(ip, []))))}\n")
    open(os.path.join(camp, "urls", "asn_ptr.txt"), "w").write("\n".join(sorted(ptr)) + ("\n" if ptr else ""))
    print(f"{len(rows)} seed IP(s), {len(targets)} PTR targets, {len(ptr)} name(s) -> urls/asn_ptr.txt")
    for n in sorted(ptr)[:10]:
        print("  ", n)


if __name__ == "__main__":
    main()

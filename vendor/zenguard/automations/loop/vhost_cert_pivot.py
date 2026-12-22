#!/usr/bin/env python3
"""vhost_cert_pivot.py - the certificate an IP serves when you name nothing (backlog C7).

Send no SNI (or a random one) and nginx/apache answers with the DEFAULT vhost: its
certificate usually names a different brand on the same box. That is how a hidden
sibling domain is found without any DNS record.

    python3 vhost_cert_pivot.py --campaign ~/work/example-campaign

Input IPs: state/scope.json IP tokens + state/estate.json ips + every A record of
state/live.txt (one resolution cache is not trusted).
Output:
  state/vhost_cert_pivot.tsv   ip  mode  subject_cn  san_list
  state/vhost_cert_pivot.json  ip -> {"nosni": {...}, "random": {...}}
"""
import argparse
import json
import os
import re
import socket
import subprocess
import sys

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))


def cert_for(ip, sni=None, timeout=8):
    cmd = ["openssl", "s_client", "-connect", f"{ip}:443", "-servername" if sni else "-noservername"]
    if sni:
        cmd.append(sni)
    try:
        r = subprocess.run(cmd, input="", capture_output=True, text=True, timeout=timeout + 5)
        pem = re.search(r"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----", r.stdout, re.S)
        if not pem:
            return {}
        x = subprocess.run(["openssl", "x509", "-noout", "-subject", "-ext", "subjectAltName"],
                           input=pem.group(0), capture_output=True, text=True, timeout=10)
        text = x.stdout
        cn = re.search(r"CN\s*=\s*([^/,\n]+)", text)
        sans = re.findall(r"DNS:([^,\s]+)", text)
        ip_sans = re.findall(r"IP Address:([^,\s]+)", text)
        return {"subject_cn": (cn.group(1).strip() if cn else ""),
                "sans": sorted(set(sans)), "ip_sans": sorted(set(ip_sans))}
    except (OSError, subprocess.TimeoutExpired):
        return {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    ips = set()
    try:
        d = json.load(open(os.path.join(camp, "state", "scope.json")))
        for t in d.get("in_scope", []):
            if re.match(r"^\d+\.\d+\.\d+\.\d+", str(t)):
                ips.add(str(t).split("/")[0])
    except (OSError, ValueError):
        pass
    try:
        e = json.load(open(os.path.join(camp, "state", "estate.json")))
        ips |= {x for x in e.get("ips", []) if re.match(r"^\d+\.\d+\.\d+\.\d+$", x)}
    except (OSError, ValueError):
        pass
    try:
        for h in [l.strip() for l in open(os.path.join(camp, "state", "live.txt")) if l.strip()]:
            try:
                ips.add(socket.getaddrinfo(h, 443, socket.AF_INET)[0][4][0])
            except OSError:
                pass
    except OSError:
        pass
    result, rows = {}, []
    for ip in sorted(ips):
        entry = {}
        for mode, sni in (("nosni", None), ("random", "nonexistent-" + os.urandom(3).hex() + ".example")):
            c = cert_for(ip, sni)
            if not c:
                continue
            entry[mode] = c
            rows.append((ip, mode, c.get("subject_cn", ""), ",".join(c.get("sans", [])[:6])))
        if entry:
            result[ip] = entry
    os.makedirs(os.path.join(camp, "state"), exist_ok=True)
    with open(os.path.join(camp, "state", "vhost_cert_pivot.tsv"), "w") as fh:
        fh.write("ip\tmode\tsubject_cn\tsans\n")
        for r in rows:
            fh.write("\t".join(r) + "\n")
    json.dump(result, open(os.path.join(camp, "state", "vhost_cert_pivot.json"), "w"), indent=2)
    print(f"{len(result)} IP(s) answered, {len(rows)} handshakes")
    for ip, e in list(result.items())[:8]:
        cn = (e.get("nosni") or {}).get("subject_cn") or (e.get("random") or {}).get("subject_cn")
        sans = (e.get("nosni") or {}).get("sans") or (e.get("random") or {}).get("sans") or []
        print(f"  {ip:16s} default CN={cn or '-':30s} SANs={sans[:3]}")


if __name__ == "__main__":
    sys.exit(main())

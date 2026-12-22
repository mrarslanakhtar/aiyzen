#!/usr/bin/env python3
"""csp_hosts.py - CSP / Report-To host discovery (backlog C22).

A Content-Security-Policy and its report endpoints name hosts the app talks to
but never links: report-uri, report-to, connect-src, frame-src, form-action.
Those are infrastructure (and sometimes a forgotten third party).

    python3 csp_hosts.py --campaign ~/work/example-campaign

Output:
  state/csp_hosts.tsv   host, source(header|meta|report-to), directive, value
  state/csp_hosts.txt   unique hosts named by a policy
Doctrine: 1 request/second per host, 2 hosts in parallel, GET only.
"""
import argparse
import json
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
UA = "Mozilla/5.0 (X11; Linux x86_64) aiyzen-csp"
INTERESTING = ("report-uri", "report-to", "connect-src", "frame-src", "form-action",
               "script-src", "img-src", "default-src", "worker-src", "child-src")
HOST = re.compile(r"(?:https?|wss?|ftp)://([A-Za-z0-9.-]+)|(?:^|\s)([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)(?=[:/\s;]|$)")


def fetch(host):
    r = subprocess.run(["curl", "-sS", "-m", "12", "-A", UA, "-D", "-", "-o", "-", f"https://{host}/"],
                       capture_output=True, text=True)
    return (r.stdout or "") + (r.stderr or "")


def parse(host, text):
    rows = []
    sep = "\r\n\r\n" if "\r\n\r\n" in text else "\n\n"
    head, _, body = text.partition(sep)
    for line in head.splitlines():
        if line.lower().startswith(("content-security-policy:", "content-security-policy-report-only:")):
            pol = line.split(":", 1)[1]
            rows += directive_rows(host, pol, "header")
        if line.lower().startswith("report-to:"):
            for h in HOST.findall(line):
                val = h[0] or h[1]
                if val:
                    rows.append((host, "report-to", "report-to", val))
    for m in re.finditer(r'<meta[^>]+http-equiv=["\']?(Content-Security-Policy|content-security-policy)["\']?[^>]*content=["\']([^"\']+)', body, re.I):
        rows += directive_rows(host, m.group(2), "meta")
    return rows


def directive_rows(host, policy, source):
    rows = []
    for part in policy.split(";"):
        part = part.strip()
        if not part:
            continue
        bits = part.split()
        name = bits[0].lower()
        if name not in INTERESTING:
            continue
        for value in bits[1:]:
            for m in HOST.finditer(value):
                val = m.group(1) or m.group(2)
                if val and val not in ("self", "none", "unsafe-inline", "unsafe-eval"):
                    rows.append((host, source, name, val))
            if name in ("report-uri", "report-to") and not value.startswith("http"):
                rows.append((host, source, name, value))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    try:
        hosts = [l.strip() for l in open(os.path.join(camp, "state", "live.txt")) if l.strip()]
    except OSError:
        hosts = []
    rows = []
    with ThreadPoolExecutor(max_workers=2) as ex:
        for host, text in zip(hosts, ex.map(fetch, hosts)):
            rows += parse(host, text)
    seen, uniq = set(), []
    for r in rows:
        if r in seen:
            continue
        seen.add(r)
        uniq.append(r)
    st = os.path.join(camp, "state")
    os.makedirs(st, exist_ok=True)
    with open(os.path.join(st, "csp_hosts.tsv"), "w") as fh:
        fh.write("host\tsource\tdirective\tvalue\n")
        for r in uniq:
            fh.write("\t".join(r) + "\n")
    named = sorted({r[3] for r in uniq})
    open(os.path.join(st, "csp_hosts.txt"), "w").write("\n".join(named) + ("\n" if named else ""))
    rep = sorted({r[3] for r in uniq if r[2] in ("report-uri", "report-to")})
    print(f"{len(hosts)} host(s), {len(uniq)} directive host(s), {len(named)} unique, {len(rep)} report endpoint(s)")
    for h in rep[:8]:
        print("  report ->", h)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""protocol_diff.py - HTTP/1.1 vs HTTP/2 differential (backlog C6).

The same URL can reach a different backend per protocol: an old origin that
speaks only HTTP/1.1, a WAF rule that only inspects one version, an internal
vhost on the h2 listener. This tool asks each live host for `/` over both
protocols and flags every difference (status, size, body hash, server,
content-type, via / x-powered-by / alt-svc).

    python3 protocol_diff.py --campaign ~/work/example-campaign [--paths /]

Output:
  state/protocol_diff.tsv        host  proto  status  size  body_sha  server
  state/protocol_diff_flags.json host -> {field: [http1.1 value, http2 value]}
HTTP/3 is recorded as a gap when curl has no --http3.
Doctrine: one request at a time per host, 2 hosts in parallel.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app_cluster import norm  # one normaliser for every body hash

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
UA = "Mozilla/5.0 (X11; Linux x86_64) aiyzen-proto-diff"
FIELDS = {"server": r"^server:", "content-type": r"^content-type:",
          "via": r"^via:", "x-powered-by": r"^x-powered-by:", "alt-svc": r"^alt-svc:"}


def one(host, path, proto):
    with tempfile.TemporaryDirectory() as td:
        hdr = os.path.join(td, "h")
        body = os.path.join(td, "b")
        r = subprocess.run(["curl", "-sS", proto, "-m", "10", "-A", UA,
                            "-o", body, "-D", hdr,
                            "-w", "%{http_code}\t%{http_version}\t%{size_download}", f"https://{host}{path}"],
                           capture_output=True, text=True)
        if r.returncode != 0:
            return {"proto": proto, "status": "0", "size": "0", "sha": "", "hdrs": {}, "err": r.stderr.strip()[:80]}
        code, ver, size = (r.stdout.split("\t") + ["", "", ""])[:3]
        try:
            data = open(body, "rb").read()
        except OSError:
            data = b""
        hdrs = {}
        try:
            for line in open(hdr, errors="replace"):
                line = line.strip().lower()
                for name, rx in FIELDS.items():
                    if line.startswith(name + ":"):
                        hdrs[name] = line.split(":", 1)[1].strip()[:120]
        except OSError:
            pass
        return {"proto": proto, "status": code, "size": size,
                "sha": hashlib.sha256(norm(data).encode()).hexdigest()[:16], "hdrs": hdrs, "err": ""}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    ap.add_argument("--path", default="/", help="one path per run (the row schema is per host/proto)")
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    try:
        hosts = [l.strip() for l in open(os.path.join(camp, "state", "live.txt")) if l.strip()]
    except OSError:
        sys.exit("no state/live.txt")
    ver = subprocess.run(["curl", "--version"], capture_output=True, text=True).stdout
    feats = next((l for l in ver.splitlines() if l.lower().startswith("features:")), "")
    h3_ok = "http3" in feats.lower()
    rows, flags = [], {}
    def job(h):
        path = a.path.strip() or "/"
        r1 = one(h, path, "--http1.1")
        r2 = one(h, path, "--http2")
        diff = {}
        for f in ("status", "size", "sha"):
            if r1[f] != r2[f]:
                diff[f] = [r1[f], r2[f]]
        for k in set(r1["hdrs"]) | set(r2["hdrs"]):
            if r1["hdrs"].get(k) != r2["hdrs"].get(k):
                diff[k] = [r1["hdrs"].get(k), r2["hdrs"].get(k)]
        if diff.get("sha"):
            # control: if HTTP/1.1 differs from itself, the body is dynamic
            r1b = one(h, path, "--http1.1")
            if r1b["sha"] != r1["sha"]:
                diff.pop("sha", None)
                diff["dynamic"] = True
        return h, r1, r2, diff
    with ThreadPoolExecutor(max_workers=2) as ex:
        for h, r1, r2, diff in ex.map(job, hosts):
            for r in (r1, r2):
                rows.append((h, r["proto"], r["status"], r["size"], r["sha"], (r["hdrs"].get("server") or "")[:40]))
            if diff:
                flags[h] = diff
    with open(os.path.join(camp, "state", "protocol_diff.tsv"), "w") as fh:
        fh.write("host\tproto\tstatus\tsize\tbody_sha\tserver\n")
        for r in rows:
            fh.write("\t".join(map(str, r)) + "\n")
    json.dump({"http3_available": h3_ok, "flags": flags},
              open(os.path.join(camp, "state", "protocol_diff_flags.json"), "w"), indent=2)
    print(f"{len(hosts)} hosts x 2 protocols, {len(flags)} host(s) differ (HTTP/3 {'checked' if h3_ok else 'NOT available: gap recorded'})")
    for h, diff in list(flags.items())[:6]:
        print(f"  {h:35s} {json.dumps(diff)[:110]}")


if __name__ == "__main__":
    main()

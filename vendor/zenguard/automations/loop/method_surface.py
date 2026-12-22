#!/usr/bin/env python3
"""method_surface.py - HTTP method surface per path (backlog C29).

A route that answers GET may also accept PUT/PATCH/DELETE (write surface) or
advertise TRACE. This tool reads OPTIONS' Allow header, probes HEAD and TRACE
(recorded, never abused), and flags dangerous methods.

    python3 method_surface.py --campaign ~/work/example-campaign [--hosts 60]

Output:
  state/method_surface.tsv        host, path, options_status, allow, head_status, trace_status
  state/method_surface_flags.json host+path -> {allow, write_methods, trace}
Doctrine: 1 request/second per host, 2 hosts in parallel. TRACE is recorded only.
"""
import argparse
import json
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
UA = "Mozilla/5.0 (X11; Linux x86_64) aiyzen-method-surface"
WRITE = {"PUT", "PATCH", "DELETE", "CONNECT"}


def req(host, path, method):
    # -I for HEAD: "-X HEAD" makes curl wait for a body that never comes
    flag = ["-I"] if method == "HEAD" else ["-X", method]
    r = subprocess.run(["curl", "-sS", "-m", "12", "-A", UA, *flag, "-o", "/dev/null",
                        "-D", "-", "-w", "\n%{http_code}", f"https://{host}{path}"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return "0", ""
    text = r.stdout
    code = text.rsplit("\n", 1)[-1].strip()
    allow = ""
    for line in text.splitlines():
        if line.lower().startswith("allow:"):
            allow = line.split(":", 1)[1].strip()
    return code, allow


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    ap.add_argument("--hosts", type=int, default=60)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    per_host = {}
    try:
        for line in open(os.path.join(camp, "state", "api_versions.tsv"), errors="replace"):
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 6 and parts[5] in ("ALIVE", "AUTH", "VALIDATED", "REDIRECT"):
                per_host.setdefault(parts[0], []).append(parts[1])
    except OSError:
        pass
    try:
        hosts = [l.strip() for l in open(os.path.join(camp, "state", "live.txt")) if l.strip()][: a.hosts]
    except OSError:
        hosts = []
    rows, flags = [], {}

    def job(host):
        local, found = [], {}
        paths = list(dict.fromkeys(per_host.get(host, []) + ["/"]))[:3]
        for path in paths:
            code, allow = req(host, path, "OPTIONS")
            time.sleep(1)
            hcode, _ = req(host, path, "HEAD")
            time.sleep(1)
            tcode, _ = req(host, path, "TRACE")
            time.sleep(1)
            local.append((host, path, code, allow, hcode, tcode))
            methods = {m.strip().upper() for m in allow.split(",") if m.strip()}
            write = sorted(methods & WRITE)
            trace = tcode not in ("0", "405", "501")
            if write or trace or code not in ("0", "404", "405", "501"):
                found[f"{host}{path}"] = {"allow": allow, "write_methods": write, "trace": trace,
                                          "options": code, "head": hcode}
        return local, found

    with ThreadPoolExecutor(max_workers=2) as ex:
        for local, found in ex.map(job, hosts):
            rows += local
            flags.update(found)
    st = os.path.join(camp, "state")
    os.makedirs(st, exist_ok=True)
    with open(os.path.join(st, "method_surface.tsv"), "w") as fh:
        fh.write("host\tpath\toptions_status\tallow\thead_status\ttrace_status\n")
        for r in rows:
            fh.write("\t".join(map(str, r)) + "\n")
    json.dump(flags, open(os.path.join(st, "method_surface_flags.json"), "w"), indent=2)
    writes = {k: v for k, v in flags.items() if v["write_methods"] or v["trace"]}
    print(f"{len(hosts)} host(s), {len(rows)} path probes, {len(flags)} interesting, {len(writes)} with write/TRACE")
    for k, v in list(writes.items())[:10]:
        print(f"  {k:55s} allow={v['allow'][:40]} trace={v['trace']}")


if __name__ == "__main__":
    main()

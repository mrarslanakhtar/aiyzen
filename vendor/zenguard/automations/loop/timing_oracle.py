#!/usr/bin/env python3
"""timing_oracle.py - time-based existence oracle (backlog C25).

When every answer is the same 404, timing still separates "checked a database and
said no" from "nothing there": a path that exists but is denied usually costs
more. This tool samples controls, known paths and candidates, and flags a
candidate whose median latency is clearly above the control distribution.

    python3 timing_oracle.py --campaign ~/work/example-campaign [--hosts 10] [--samples 3]

Output:
  state/timing_oracle.tsv        host, path, kind(control|known|candidate), status, samples_ms, median_ms
  state/timing_oracle_flags.json host+path -> {median, control_median, ratio, status}
Doctrine: 1 request/second per host, 2 hosts in parallel, GET only.
"""
import argparse
import json
import os
import statistics
import subprocess
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
UA = "Mozilla/5.0 (X11; Linux x86_64) aiyzen-timing"
SAMPLES = 3
SLOW_RATIO = 1.5
SLOW_ABS_MS = 60


def timed(host, path):
    r = subprocess.run(["curl", "-sS", "-m", "15", "-A", UA, "-o", "/dev/null",
                        "-w", "%{http_code}\t%{time_total}", f"https://{host}{path}"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return "0", None
    code, t = (r.stdout.split("\t") + ["", ""])[:2]
    try:
        return code, float(t) * 1000
    except ValueError:
        return code, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    ap.add_argument("--hosts", type=int, default=10)
    ap.add_argument("--samples", type=int, default=SAMPLES)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    try:
        hosts = [l.strip() for l in open(os.path.join(camp, "state", "live.txt")) if l.strip()][: a.hosts]
    except OSError:
        hosts = []
    # candidates: paths from the whole corpus, per host when the URL names it
    by_host = {}
    import glob as _glob
    corpus = [os.path.join(camp, "urls", "all_urls.txt")] + _glob.glob(os.path.join(camp, "urls", "*.arch.txt"))
    for fp in corpus:
        if not os.path.isfile(fp):
            continue
        for line in open(fp, errors="replace"):
            try:
                u = urllib.parse.urlsplit(line.strip())
            except ValueError:
                continue
            if u.hostname and u.path and u.path != "/":
                by_host.setdefault(u.hostname, set()).add(u.path.split("?")[0])
    known_auth = {}
    try:
        for line in open(os.path.join(camp, "state", "api_versions.tsv"), errors="replace"):
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 6 and parts[5] in ("AUTH", "ALIVE", "VALIDATED"):
                known_auth.setdefault(parts[0], set()).add(parts[1])
    except OSError:
        pass
    rows, flags, cal = [], {}, []

    def job(host):
        local = []
        control = []
        for _ in range(5):
            p = "/" + os.urandom(6).hex()
            _c, ms = timed(host, p)
            time.sleep(1)
            if ms is not None:
                control.append(ms)
            local.append((host, p, "control", _c, ms))
        if not control:
            return local, {}
        ctl = statistics.median(control)
        known = ["/", "/robots.txt"]
        for p in known:
            _c, ms = timed(host, p)
            time.sleep(1)
            local.append((host, p, "known", _c, ms))
        found = {}
        for p in sorted(known_auth.get(host, ()))[:3]:
            samples = []
            code = ""
            for _ in range(a.samples):
                code, ms = timed(host, p)
                time.sleep(1)
                if ms is not None:
                    samples.append(ms)
            if samples:
                med = statistics.median(samples)
                local.append((host, p, "known_auth", code, med))
                cal.append(med > ctl * SLOW_RATIO and med - ctl > SLOW_ABS_MS)
        for p in list(by_host.get(host, ()))[:5]:
            samples = []
            code = ""
            for _ in range(a.samples):
                code, ms = timed(host, p)
                time.sleep(1)
                if ms is not None:
                    samples.append(ms)
            if not samples:
                continue
            med = statistics.median(samples)
            local.append((host, p, "candidate", code, med))
            if med > ctl * SLOW_RATIO and med - ctl > SLOW_ABS_MS:
                found[f"{host}{p}"] = {"median_ms": round(med), "control_median_ms": round(ctl),
                                       "ratio": round(med / ctl, 2), "status": code}
        return local, found

    with ThreadPoolExecutor(max_workers=2) as ex:
        for local, found in ex.map(job, hosts):
            rows += local
            flags.update(found)
    st = os.path.join(camp, "state")
    os.makedirs(st, exist_ok=True)
    with open(os.path.join(st, "timing_oracle.tsv"), "w") as fh:
        fh.write("host\tpath\tkind\tstatus\tms_median\n")
        for r in rows:
            fh.write("\t".join(map(str, r)) + "\n")
    json.dump(flags, open(os.path.join(st, "timing_oracle_flags.json"), "w"), indent=2)
    n_cand = sum(1 for r in rows if r[2] in ("candidate", "known_auth"))
    n_cal = len(cal)
    n_cal_detected = sum(1 for c in cal if c)
    n_hosts_cand = len({r[0] for r in rows if r[2] == "candidate"})
    verdict = "UNPROVEN (too few candidates)" if n_cand < 5 else "NEGATIVE (no oracle)" if not flags else "FLAGGED"
    print(f"{len(hosts)} host(s), {len(rows)} rows, {n_cand} candidate(s) on {n_hosts_cand} host(s), {len(flags)} slow -> {verdict}")
    print(f"calibration: {n_cal_detected}/{n_cal} known-existing path(s) detected as slower")
    for k, v in list(flags.items())[:10]:
        print(f"  {k:60s} median {v['median_ms']}ms vs control {v['control_median_ms']}ms ({v['ratio']}x) {v['status']}")


if __name__ == "__main__":
    main()

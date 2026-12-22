#!/usr/bin/env python3
"""app_cluster.py - body-hash and header-order clustering of live hosts (backlog C3).

Two hosts that return the same normalized body are the same app; two hosts with
the same header ORDER share the same proxy/stack even when the bodies differ.

    python3 app_cluster.py --campaign ~/work/example-campaign [--paths /,/login] [--limit N]

Output: state/app_clusters.tsv  host, path, status, title, body_sha, hdr_order_sha
        state/app_families.json  body_sha -> hosts, hdr_order_sha -> hosts
Respects the doctrine: one request at a time per host, 2 hosts in parallel.
"""
import argparse
import hashlib
import json
import os
import re
import ssl
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
UA = "Mozilla/5.0 (X11; Linux x86_64) aiyzen-app-cluster"
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}),
                                    urllib.request.HTTPSHandler(context=CTX))
LOCKS = {}
GUARD = threading.Lock()


def host_lock(h):
    with GUARD:
        return LOCKS.setdefault(h, threading.Lock())


def norm(body):
    """Collapse the volatile parts so the same app hashes the same."""
    t = body.decode("utf-8", "replace")
    t = re.sub(r"(?i)(nonce|csrf|token|timestamp|build|version)[\"'=: ]+[A-Za-z0-9._-]{6,}", r"\1=<v>", t)
    t = re.sub(r"\b[0-9a-f]{8,}\b", "<hex>", t)
    t = re.sub(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}[^\"< ]*", "<ts>", t)
    t = re.sub(r"\d+", "<n>", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def probe(host, path, timeout=12):
    url = f"https://{host}{path}"
    with host_lock(host):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            r = OPENER.open(req, timeout=timeout)
            body = r.read(400000)
            status = r.status
            hdrs = [k.lower() for k, _ in r.getheaders()]
            reason = ""
        except urllib.error.HTTPError as e:
            body = e.read(200000) if hasattr(e, "read") else b""
            status = e.code
            hdrs = [k.lower() for k, _ in (e.headers.items() if e.headers else [])]
            reason = str(e.reason)[:60]
        except Exception as exc:  # noqa: BLE001
            return {"host": host, "path": path, "status": 0, "title": "", "body_sha": "",
                    "hdr_order_sha": "", "error": str(exc)[:80]}
        m = re.search(r"<title[^>]*>(.*?)</title>", body.decode("utf-8", "replace"), re.I | re.S)
        title = re.sub(r"\s+", " ", m.group(1)).strip()[:80] if m else ""
        return {"host": host, "path": path, "status": status,
                "title": title,
                "body_sha": hashlib.sha256(norm(body).encode()).hexdigest()[:16],
                "hdr_order_sha": hashlib.sha256("|".join(hdrs).encode()).hexdigest()[:16],
                "error": reason}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    ap.add_argument("--paths", default="/")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    try:
        hosts = [l.strip() for l in open(os.path.join(camp, "state", "live.txt")) if l.strip()]
    except OSError:
        sys.exit("no state/live.txt")
    if a.limit:
        hosts = hosts[: a.limit]
    paths = [p.strip() for p in a.paths.split(",") if p.strip()]
    rows = []
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=2) as ex:  # doctrine: 2 hosts at a time
        futs = [ex.submit(probe, h, p) for h in hosts for p in paths]
        for i, f in enumerate(futs, 1):
            rows.append(f.result())
            if i % 50 == 0:
                print(f"  {i}/{len(futs)} probes, {time.time()-t0:.0f}s", flush=True)
    fam, hdr = {}, {}
    for r in rows:
        if not r.get("status"):
            continue
        fam.setdefault(r["body_sha"], []).append(f"{r['host']}{r['path']}")
        hdr.setdefault(r["hdr_order_sha"], []).append(f"{r['host']}{r['path']}")
    os.makedirs(os.path.join(camp, "state"), exist_ok=True)
    with open(os.path.join(camp, "state", "app_clusters.tsv"), "w") as fh:
        fh.write("host\tpath\tstatus\ttitle\tbody_sha\thdr_order_sha\n")
        for r in rows:
            fh.write(f"{r['host']}\t{r['path']}\t{r['status']}\t{r['title']}\t{r['body_sha']}\t{r['hdr_order_sha']}\n")
    json.dump({"body_clusters": {k: v for k, v in fam.items() if len(v) > 1},
               "header_clusters": {k: v for k, v in hdr.items() if len(v) > 1}},
              open(os.path.join(camp, "state", "app_families.json"), "w"), indent=2)
    multi = sum(1 for v in fam.values() if len(v) > 1)
    print(f"{len(rows)} probes, {len(fam)} distinct app bodies, {multi} multi-host families, "
          f"{sum(1 for v in hdr.values() if len(v) > 1)} multi-host header stacks -> state/app_clusters.tsv")


if __name__ == "__main__":
    main()

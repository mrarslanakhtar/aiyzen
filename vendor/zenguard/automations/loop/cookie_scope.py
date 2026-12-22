#!/usr/bin/env python3
"""cookie_scope.py - cookie Domain/Path scope pivots (backlog C5).

A Set-Cookie with Domain=.sibling.example proves the app itself claims that
sibling. A distinctive cookie NAME shared across two roots proves one login
system. This tool records both, and every Domain attribute becomes an estate
candidate.

    python3 cookie_scope.py --campaign ~/work/example-campaign [--paths /,/login]

Output:
  state/cookie_scope.tsv    host  cookie  domain_attr  path_attr  flags(Secure,HttpOnly,SameSite)
  state/cookie_pivots.json  domain_attr -> hosts, cookie_name -> domains
Doctrine: 2 hosts in parallel, one request per host per path.
"""
import argparse
import json
import os
import ssl
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
UA = "Mozilla/5.0 (X11; Linux x86_64) aiyzen-cookie-scope"
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=CTX))


def probe(host, path):
    try:
        r = OPENER.open(urllib.request.Request(f"https://{host}{path}", headers={"User-Agent": UA}), timeout=12)
        raw = r.headers.get_all("Set-Cookie") or []
        r.read(5000)
    except urllib.error.HTTPError as e:
        raw = (e.headers.get_all("Set-Cookie") if e.headers else None) or []
    except Exception:  # noqa: BLE001
        return []
    out = []
    for sc in raw:
        parts = [x.strip() for x in sc.split(";")]
        name = parts[0].split("=")[0] if parts else ""
        attrs = {}
        for x in parts[1:]:
            if "=" in x:
                k, v = x.split("=", 1)
                attrs[k.strip().lower()] = v.strip()
            else:
                attrs[x.strip().lower()] = True
        out.append((host, name, attrs.get("domain", ""), attrs.get("path", ""),
                    ",".join(f for f in ("secure", "httponly", "samesite") if attrs.get(f))))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    ap.add_argument("--paths", default="/,/login")
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    try:
        hosts = [l.strip() for l in open(os.path.join(camp, "state", "live.txt")) if l.strip()]
    except OSError:
        sys.exit("no state/live.txt")
    paths = [p.strip() for p in a.paths.split(",") if p.strip()]
    rows = []
    with ThreadPoolExecutor(max_workers=2) as ex:
        for res in ex.map(lambda hp: probe(*hp), [(h, p) for h in hosts for p in paths]):
            rows.extend(res)
    dom, names = {}, {}
    for host, name, d, path, flags in rows:
        if d:
            dom.setdefault(d, set()).add(host)
        if name:
            names.setdefault(name, set()).add(d or host)
    os.makedirs(os.path.join(camp, "state"), exist_ok=True)
    with open(os.path.join(camp, "state", "cookie_scope.tsv"), "w") as fh:
        fh.write("host\tcookie\tdomain_attr\tpath_attr\tflags\n")
        for r in rows:
            fh.write("\t".join(r) + "\n")
    json.dump({"domain_attr": {k: sorted(v) for k, v in dom.items()},
               "cookie_names": {k: sorted(v) for k, v in names.items() if len(v) > 1}},
              open(os.path.join(camp, "state", "cookie_pivots.json"), "w"), indent=2)
    print(f"{len(rows)} Set-Cookie rows, {len(dom)} distinct Domain attributes, "
          f"{sum(1 for v in names.values() if len(v) > 1)} cookie name(s) shared across domains")
    for d, hs in sorted(dom.items(), key=lambda x: -len(x[1]))[:8]:
        print(f"  Domain={d:35s} set by {len(hs)} host(s) e.g. {sorted(hs)[:2]}")


if __name__ == "__main__":
    main()

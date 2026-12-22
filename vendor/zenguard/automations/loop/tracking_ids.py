#!/usr/bin/env python3
"""tracking_ids.py - third-party fingerprint pivots (backlog C4).

One analytics / pixel / error-SDK id shared by two brands proves one operator
behind both. This tool collects those ids from live HTML and from the saved JS
corpus, groups hosts by id, and writes search dorks for the ids that need an
external pivot.

    python3 tracking_ids.py --campaign ~/work/example-campaign [--no-live]

Output:
  state/tracking_ids.tsv     host  id_type  id  source(live|js)
  state/tracking_groups.json id_type:id -> hosts
  state/tracking_dorks.md    one search URL per unique id
Doctrine: 2 hosts in parallel, one request per host, bounded body.
"""
import argparse
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
UA = "Mozilla/5.0 (X11; Linux x86_64) aiyzen-tracking"
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=CTX))

PATTERNS = {
    "ga_ua": r"\bUA-\d{4,10}-\d{1,4}\b",
    "ga4": r"\bG-[A-Z0-9]{6,12}\b",
    "gtm": r"\bGTM-[A-Z0-9]{5,8}\b",
    "facebook_pixel": r"fbq\(['\"]init['\"],\s*['\"](\d{10,20})['\"]",
    "hotjar": r"hjid\s*[:=]\s*['\"]?(\d{5,9})",
    "segment": r"analytics\.load\(['\"](\w{20,32})['\"]",
    "sentry_dsn": r"https://([0-9a-f]{32})@([a-z0-9.-]+)/(\d+)",
    "hubspot": r"js\.hs-scripts\.com/(\d{5,12})\.js",
    "mixpanel": r"mixpanel\.init\(['\"]([0-9a-f]{32})['\"]",
    "amplitude": r"amplitude\.init\(['\"]([0-9a-f]{32})['\"]",
    "intercom": r"intercomSettings\s*=\s*\{[^}]*app_id\s*:\s*['\"](\w{6,10})",
    "posthog": r"posthog\.init\(['\"](phc_\w{20,})",
}
CASELESS = {"sentry_dsn", "hubspot"}  # id classes are case-sensitive by default
COMP = {k: re.compile(v, re.I if k in CASELESS else 0) for k, v in PATTERNS.items()}


def ids_in(text):
    found = []
    for k, rx in COMP.items():
        for m in rx.finditer(text):
            if k == "sentry_dsn":
                val = m.group(0)  # key AND ingest host
            else:
                val = m.group(1) if m.groups() and m.group(1) else m.group(0)
            found.append((k, val))
    return found


def fetch(host, timeout=12):
    try:
        r = OPENER.open(urllib.request.Request(f"https://{host}/", headers={"User-Agent": UA}), timeout=timeout)
        return r.read(600000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        try:
            return e.read(300000).decode("utf-8", "replace")
        except Exception:  # noqa: BLE001
            return ""
    except Exception:  # noqa: BLE001
        return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    ap.add_argument("--no-live", action="store_true")
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    rows = []
    hosts = []
    try:
        hosts = [l.strip() for l in open(os.path.join(camp, "state", "live.txt")) if l.strip()]
    except OSError:
        pass
    if not a.no_live and hosts:
        with ThreadPoolExecutor(max_workers=2) as ex:
            for host, body in zip(hosts, ex.map(fetch, hosts)):
                for k, v in ids_in(body):
                    rows.append((host, k, v, "live"))
    # the saved JS corpus costs no request
    for root, dirs, files in os.walk(os.path.join(camp, "state", "tests")):
        for fn in files:
            if not fn.endswith((".js", ".json", ".html", ".txt")):
                continue
            fp = os.path.join(root, fn)
            try:
                if os.path.getsize(fp) > 3_000_000:
                    continue
                text = open(fp, errors="replace").read()
            except OSError:
                continue
            for k, v in ids_in(text):
                rows.append((os.path.relpath(fp, camp), k, v, "js"))
    # dedupe (host, type, id)
    seen, uniq = set(), []
    for r in rows:
        if r[:3] in seen:
            continue
        seen.add(r[:3])
        uniq.append(r)
    groups = {}
    for host, k, v, src in uniq:
        groups.setdefault(f"{k}:{v}", set()).add(host)
    os.makedirs(os.path.join(camp, "state"), exist_ok=True)
    with open(os.path.join(camp, "state", "tracking_ids.tsv"), "w") as fh:
        fh.write("host\tid_type\tid\tsource\n")
        for r in uniq:
            fh.write("\t".join(r) + "\n")
    json.dump({k: sorted(v) for k, v in groups.items()},
              open(os.path.join(camp, "state", "tracking_groups.json"), "w"), indent=2)
    with open(os.path.join(camp, "state", "tracking_dorks.md"), "w") as fh:
        fh.write("# Tracking-id pivots (run these searches)\n\n")
        for key in sorted(groups):
            typ, val = key.split(":", 1)
            q = f'"{val}"'
            fh.write(f"- `{key}` ({len(groups[key])} host(s)): https://www.google.com/search?q={urllib.parse.quote(q)} "
                     f"| https://github.com/search?q={urllib.parse.quote(q)}&type=code\n")
    multi = {k: v for k, v in groups.items() if len(v) > 1}
    print(f"{len(uniq)} ids, {len(groups)} distinct, {len(multi)} shared by more than one host")
    for k, v in sorted(multi.items(), key=lambda x: -len(x[1]))[:6]:
        print(f"  {k:45s} {len(v)} hosts e.g. {sorted(v)[:3]}")


if __name__ == "__main__":
    import urllib.parse  # noqa: E402  (used in the dork writer)
    main()

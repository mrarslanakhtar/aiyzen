#!/usr/bin/env python3
"""saas_surface.py - third-party SaaS tenant enumeration (backlog C20).

A company usually rents the same SaaS twice: a public status page, a support
desk, a wiki, a docs workspace. Each tenant is a separate attack surface with
its own auth and its own data. This tool tries the standard host patterns per
brand and classifies what answers.

    python3 saas_surface.py --campaign ~/work/example-campaign [--brands 20]

Output:
  state/saas_surface.tsv   brand, provider, url, status, evidence
Doctrine: 1 request/second per host, 2 hosts in parallel, GET only, no login.
"""
import argparse
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
UA = "Mozilla/5.0 (X11; Linux x86_64) aiyzen-saas-surface"
# provider -> (url template, body marker)
PROVIDERS = {
    "zendesk":   ("https://{b}.zendesk.com/", r"zendesk"),
    "statuspage": ("https://{b}.statuspage.io/", r"statuspage"),
    "atlassian": ("https://{b}.atlassian.net/", r"atlassian"),
    "freshdesk": ("https://{b}.freshdesk.com/", r"freshdesk"),
    "servicenow": ("https://{b}.service-now.com/", r"servicenow"),
    "postman":   ("https://www.postman.com/{b}/", r"postman"),
}


def fetch(url):
    r = subprocess.run(["curl", "-sS", "-L", "-m", "12", "-A", UA, "-o", "-", "-w", "\\n%{http_code}",
                        url], capture_output=True, text=True)
    if r.returncode != 0:
        return "000", ""
    body, _, code = r.stdout.rpartition("\n")
    return code.strip(), body[:40000]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    ap.add_argument("--brands", type=int, default=20)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    try:
        doms = sorted(json.load(open(os.path.join(camp, "state", "estate.json")))["domains"])
    except (OSError, ValueError, KeyError):
        doms = []
    brands = []
    for d in doms:
        sld = d.split(".")[-2] if d.count(".") >= 1 else d
        if sld not in brands:
            brands.append(sld)
    TLDS = {"com", "net", "org", "io", "app", "at", "de", "im", "eu", "ai", "dev", "co", "pk", "us", "bw"}
    brands = [b for b in brands if b not in TLDS and len(b) >= 3][: a.brands]
    # a control brand: if it answers the same as a real one, the signal is generic
    ctl = "aiyzen-nonexistent-" + os.urandom(3).hex()
    control = {}
    for prov, (tpl, marker) in PROVIDERS.items():
        code, body = fetch(tpl.format(b=ctl))
        title = body.lower().split("<title>")[1].split("</title>")[0][:60] if "<title>" in body.lower() else ""
        control[prov] = (code, title)
    print("controls:", {k: v for k, v in control.items()})
    jobs = [(b, prov, tpl.format(b=b), marker) for b in brands for prov, (tpl, marker) in PROVIDERS.items()]

    def job(j):
        b, prov, url, marker = j
        code, body = fetch(url)
        title = body.lower().split("<title>")[1].split("</title>")[0][:60] if "<title>" in body.lower() else ""
        ctl_code, ctl_title = control.get(prov, ("", ""))
        # generic means: the control answered the same way
        generic = (code == ctl_code and title == ctl_title)
        exists = code not in ("000", "404", "410") and marker in body.lower() and not generic
        ev = ""
        if exists:
            ev = f"marker={marker}; title={title}"
            try:
                open(os.path.join(rawdir, f"{b}__{prov}.html"), "w").write(body[:200000])
            except OSError:
                pass
        elif generic:
            ev = "generic (same as the control)"
        return (b, prov, url, code, "TENANT" if exists else "none", ev)

    rows = []
    rawdir = os.path.join(camp, "state", "tests", "saas-surface", "raw")
    os.makedirs(rawdir, exist_ok=True)
    with ThreadPoolExecutor(max_workers=2) as ex:
        for r in ex.map(job, jobs):
            rows.append(r)
    st = os.path.join(camp, "state")
    os.makedirs(st, exist_ok=True)
    with open(os.path.join(st, "saas_surface.tsv"), "w") as fh:
        fh.write("brand\tprovider\turl\tstatus\texists\tevidence\n")
        for r in rows:
            fh.write("\t".join(map(str, r)) + "\n")
    found = [r for r in rows if r[4] == "TENANT"]
    print(f"{len(brands)} brand(s) x {len(PROVIDERS)} provider(s) = {len(jobs)} probes, {len(found)} tenant(s)")
    for r in found[:10]:
        print(f"  {r[1]:12s} {r[2]:45s} {r[5][:60]}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""error_trigger.py - error-triggered disclosure (backlog C24).

Malformed input makes frameworks talk: stack traces, file paths, SQL errors,
template names. This tool sends a small set of harmless malformed requests and
records what the app reveals, always compared with the normal baseline.

    python3 error_trigger.py --campaign ~/work/example-campaign [--hosts 30]

Output:
  state/error_triggers.tsv      host, payload, status, size, indicator
  state/error_disclosures.txt   hosts that leaked something (indicator != none)
Doctrine: 1 request/second per host, 2 hosts in parallel, no state change.
"""
import argparse
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
CAMP_DIR = CAMP
UA = "Mozilla/5.0 (X11; Linux x86_64) aiyzen-error-trigger"
# (label, method, path, extra curl args)
PAYLOADS = [
    ("null-byte", "GET", "/%00", []),
    ("array-param", "GET", "/?id[]=1", []),
    ("malformed-bracket", "GET", "/?id[=1", []),
    ("quote", "GET", "/%27", []),
    ("traversal-shape", "GET", "/../../etc/passwd", []),
    ("invalid-utf8", "GET", "/?x=%ff%fe", []),
    ("long-path", "GET", "/" + "A" * 3000, []),
    ("json-broken", "POST", "/", ["-H", "Content-Type: application/json", "--data", "{"]),
    ("json-array", "POST", "/", ["-H", "Content-Type: application/json", "--data", "[1]"]),
    ("xml-broken", "POST", "/", ["-H", "Content-Type: application/xml", "--data", "<x>"]),
]
INDICATORS = {
    "python": ["Traceback (most recent call last)", 'File "', "django", "werkzeug"],
    "java": ["at java.", "at org.", "java.lang.", "springframework", "Exception in thread"],
    "node": ["node_modules", "at Object.<anonymous>", "TypeError:", "ReferenceError:", "webpack://"],
    "php": ["Fatal error:", "Warning:", "Notice:", "Illuminate\\", "Symfony\\", "laravel", "Whoops"],
    "sql": ["SQLSTATE", "syntax error at or near", "SQL syntax", "ORA-", "mysql_", "PostgreSQL"],
    "ruby": ["ActionController", "ActiveRecord", "NoMethodError"],
    "dotnet": ["System.", "Microsoft.AspNet", "at System."],
    "path": ["/var/www", "/home/", "C:\\\\", "app/", "src/"],
    "generic": ["stack trace", "stacktrace", "exception", "internal server error"],
}


def req(host, method, path, extra):
    cmd = ["curl", "-sS", "-m", "12", "-A", UA, "-X", method, "-o", "-", "-w", "\n%{http_code}\t%{size_download}",
           f"https://{host}{path}"] + extra
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        return "0", "0", ""
    body, _, tail = r.stdout.rpartition("\n")
    code, size = (tail.split("\t") + ["", ""])[:2]
    return code, size, body


def indicator(body, baseline):
    low = body.lower()
    is_html = "<html" in low[:2000] or "<!doctype" in low[:2000]
    if body == baseline:
        return "none"
    hits = []
    for name, needles in INDICATORS.items():
        if name == "path" and is_html:
            continue  # an HTML page always embeds path-like strings
        if any(n.lower() in low for n in needles):
            hits.append(name)
    return ",".join(sorted(set(hits))) or "none"


def job(host):
    rows = []
    camp_raw = os.path.join(CAMP_DIR, "state", "tests", "error-trigger", "raw")
    os.makedirs(camp_raw, exist_ok=True)
    _c, _s, base = req(host, "GET", "/", [])
    time.sleep(1)
    for label, method, path, extra in PAYLOADS:
        code, size, body = req(host, method, path, extra)
        ind = indicator(body, base)
        if code not in ("0", "404", "400", "405") or ind != "none":
            rows.append((host, label, code, size, ind))
            if ind != "none" or code.startswith("5"):
                raw = os.path.join(camp_raw, f"{host}__{label}.txt")
                try:
                    open(raw, "w").write(body[:300000])
                except OSError:
                    pass
        time.sleep(1)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    ap.add_argument("--hosts", type=int, default=30)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    try:
        hosts = [l.strip() for l in open(os.path.join(camp, "state", "live.txt")) if l.strip()][: a.hosts]
    except OSError:
        hosts = []
    global CAMP_DIR
    CAMP_DIR = camp
    out = []
    with ThreadPoolExecutor(max_workers=2) as ex:
        for rows in ex.map(job, hosts):
            out += rows
    st = os.path.join(camp, "state")
    os.makedirs(st, exist_ok=True)
    with open(os.path.join(st, "error_triggers.tsv"), "w") as fh:
        fh.write("host\tpayload\tstatus\tsize\tindicator\n")
        for r in out:
            fh.write("\t".join(map(str, r)) + "\n")
    # "generic" alone is a standard error page, not a disclosure
    leaked = sorted({r[0] for r in out if r[4] not in ("none", "generic")})
    open(os.path.join(st, "error_disclosures.txt"), "w").write("\n".join(leaked) + ("\n" if leaked else ""))
    print(f"{len(hosts)} host(s), {len(out)} notable response(s), {len(leaked)} host(s) leaked an indicator")
    for r in out[:10]:
        print(f"  {r[0]:30s} {r[1]:16s} {r[2]:4s} {r[3]:>7s} {r[4]}")


if __name__ == "__main__":
    main()

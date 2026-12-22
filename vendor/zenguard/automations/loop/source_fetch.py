#!/usr/bin/env python3
"""source_fetch.py - resilient multi-source asset harvesting.

The problem: CT and reverse-IP sources are flaky (crt.sh down, CertSpotter 429,
OTX 403, threatminer timeout). A recon run that depends on one source silently
loses assets. This tool:

  - keeps a registry of sources with a parser each,
  - fetches with retry/backoff and a 7-day disk cache (a source outage returns
    the cached answer instead of nothing),
  - records per-source health and a retry queue for failures,
  - unions every answer into one deduped list and prints an honest table
    (source, status, count) including the zeros.

Usage
  source_fetch.py harvest --domain example.com --out osint/harvest
  source_fetch.py harvest --domain example.com --out osint/harvest --retry
  source_fetch.py reverse --ip 203.0.113.10 --out osint/revip
  source_fetch.py health
  source_fetch.py retry --campaign /path/to/campaign
"""
import argparse
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

CACHE_TTL = 7 * 24 * 3600
RETRY_AFTER = 6 * 3600
UA = "Mozilla/5.0 (X11; Linux x86_64) aiyzen-source-fetch"
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

# name: (url template, parser kind)
CT_SOURCES = {
    "crt.sh": ("https://crt.sh/?q=%25.{d}&output=json", "crt"),
    "certspotter": ("https://api.certspotter.com/v1/issuances?domain={d}&include_subdomains=true&expand=dns_names", "certspotter"),
    "hackertarget": ("https://api.hackertarget.com/hostsearch/?q={d}", "ht"),
    "rapiddns": ("https://rapiddns.io/subdomain/{d}?full=1", "rapid"),
    "urlscan": ("https://urlscan.io/api/v1/search/?q=domain:{d}", "urlscan"),
    "otx": ("https://otx.alienvault.com/api/v1/indicators/domain/{d}/passive_dns", "otx"),
    "anubis": ("https://jldc.me/anubis/subdomains/{d}", "anubis"),
    "wayback": ("https://web.archive.org/cdx/search/cdx?url={d}&matchType=domain&collapse=urlkey&limit=20000", "wayback"),
    "threatminer": ("https://api.threatminer.org/v2/domain.php?q={d}&rt=5", "tm"),
    "subdomain_center": ("https://api.subdomain.center/?domain={d}", "lines"),
    "mnemonic": ("https://api.mnemonic.no/pdns/v3/{d}", "mnemonic"),
}
REVIP_SOURCES = {
    "hackertarget_rev": ("https://api.hackertarget.com/reverseiplookup/?q={d}", "lines"),
    "rapiddns_sameip": ("https://rapiddns.io/sameip/{d}?full=1", "rapid"),
    "shodan_internetdb": ("https://internetdb.shodan.io/{d}", "internetdb"),
}


def tool(name):
    for d in (os.path.expanduser("~/.local/bin"), os.path.expanduser("~/go/bin"),
              "/usr/local/bin", "/usr/bin", "/bin"):
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    return name


def campaign(root):
    return os.path.abspath(os.path.expanduser(root or os.environ.get("AIYZEN_CAMPAIGN") or os.getcwd()))


def paths(c):
    return {"cache": os.path.join(c, "osint", "cache"),
            "health": os.path.join(c, "osint", "source_health.json"),
            "queue": os.path.join(c, "state", "source_queue.jsonl")}


def load(p, default):
    try:
        return json.load(open(p))
    except (OSError, ValueError):
        return default


def save(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(d, fh, indent=2, sort_keys=True)
        fh.write("\n")
    os.replace(tmp, p)


def cache_path(c, name, url):
    return os.path.join(paths(c)["cache"], f"{name}_{hashlib.sha1(url.encode()).hexdigest()[:16]}.txt")


def fetch(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with OPENER.open(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", "replace")


def parse(kind, body):
    out = set()
    try:
        if kind == "crt":
            for row in json.loads(body):
                for n in str(row.get("name_value", "")).split("\n"):
                    out.add(n.strip().lower())
        elif kind == "certspotter":
            for row in json.loads(body):
                for n in row.get("dns_names", []):
                    out.add(str(n).lower())
        elif kind == "ht":
            for line in body.splitlines():
                if "," in line and "error" not in line.lower():
                    out.add(line.split(",")[0].strip().lower())
        elif kind == "rapid":
            out.update(x.lower() for x in re.findall(r"<td>([A-Za-z0-9._-]+\.[A-Za-z]{2,})</td>", body))
        elif kind == "urlscan":
            for row in (json.loads(body).get("results") or []):
                pg = row.get("page") or {}
                for v in (pg.get("domain"), pg.get("ip")):
                    if v and not re.match(r"^[\d.]+$", str(v)):
                        out.add(str(v).lower())
        elif kind == "otx":
            for row in (json.loads(body).get("passive_dns") or []):
                if row.get("hostname"):
                    out.add(str(row["hostname"]).lower())
        elif kind == "anubis":
            out.update(str(x).lower() for x in json.loads(body))
        elif kind == "wayback":
            for line in body.splitlines():
                m = re.search(r"https?://([^/:]+)", line)
                if m:
                    out.add(m.group(1).lower())
        elif kind == "tm":
            for x in (json.loads(body).get("results") or []):
                out.add(str(x).lower())
        elif kind == "mnemonic":
            for row in (json.loads(body).get("data") or []):
                for f in ("query", "answer"):
                    v = str(row.get(f) or "").lower().rstrip(".")
                    if v and not re.match(r"^[\d.]+$", v) and "." in v:
                        out.add(v)
        elif kind == "internetdb":
            d = json.loads(body)
            for h in (d.get("hostnames") or []):
                out.add(str(h).lower())
        elif kind == "lines":
            for line in body.splitlines():
                line = line.strip().lower()
                if re.match(r"^[a-z0-9.-]+\.[a-z]{2,}$", line):
                    out.add(line)
    except (ValueError, KeyError, TypeError):
        pass
    return {x for x in out if x and "*" not in x}


def do_one(c, name, url, kind, use_cache=True, force=False):
    """Return (status, names, from_cache). Never raises."""
    health = load(paths(c)["health"], {})
    h = health.setdefault(name, {"ok": 0, "fail": 0})
    cp = cache_path(c, name, url)
    if use_cache and not force and os.path.isfile(cp):
        age = time.time() - os.path.getmtime(cp)
        if age < CACHE_TTL:
            names = set(open(cp, errors="replace").read().split())
            return "cache", names, True
    try:
        status, body = fetch(url)
        names = parse(kind, body)
        if status >= 400 or not names:
            raise ValueError(f"http {status}, {len(names)} names")
        os.makedirs(os.path.dirname(cp), exist_ok=True)
        with open(cp, "w") as fh:
            fh.write("\n".join(sorted(names)) + "\n")
        h["ok"] += 1
        h["last_status"] = status
        h["last_ok"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        save(paths(c)["health"], health)
        return f"ok:{status}", names, False
    except (urllib.error.URLError, urllib.error.HTTPError, socket.timeout, ValueError, OSError) as exc:
        h["fail"] += 1
        h["last_error"] = str(exc)[:160]
        h["last_try"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        save(paths(c)["health"], health)
        # always queue the failure, even when a cache serves the answer now
        os.makedirs(os.path.dirname(paths(c)["queue"]), exist_ok=True)
        with open(paths(c)["queue"], "a") as fh:
            fh.write(json.dumps({"url": url, "kind": kind, "source": name,
                                 "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}) + "\n")
        if os.path.isfile(cp):
            names = set(open(cp, errors="replace").read().split())
            return f"fail->cache ({str(exc)[:40]})", names, True
        return f"fail ({str(exc)[:40]})", set(), False


def cmd_harvest(a):
    c = campaign(a.campaign)
    out = os.path.join(c, a.out)
    os.makedirs(out, exist_ok=True)
    union = set()
    rows = []
    for i, (name, (tpl, kind)) in enumerate(CT_SOURCES.items()):
        if i:
            time.sleep(1)  # one request per second
        status, names, cached = do_one(c, name, tpl.format(d=a.domain), kind, force=a.force)
        names = {n for n in names if n.endswith(a.domain) or n == a.domain}
        open(os.path.join(out, name + ".txt"), "w").write("\n".join(sorted(names)) + ("\n" if names else ""))
        union |= names
        rows.append((name, status, len(names), "cached" if cached else "live"))
    open(os.path.join(out, "all.txt"), "w").write("\n".join(sorted(union)) + "\n")
    print(f"domain {a.domain}: {len(union)} unique names")
    for name, status, n, src in rows:
        print(f"  {name:18s} {status:26s} {n:5d} names  [{src}]")
    return 0


def cmd_reverse(a):
    c = campaign(a.campaign)
    out = os.path.join(c, a.out)
    os.makedirs(out, exist_ok=True)
    union = set()
    for i, (name, (tpl, kind)) in enumerate(REVIP_SOURCES.items()):
        if i:
            time.sleep(1)
        status, names, cached = do_one(c, f"{name}:{a.ip}", tpl.format(d=a.ip), kind, force=a.force)
        open(os.path.join(out, f"{name}.txt"), "w").write("\n".join(sorted(names)) + "\n")
        union |= names
        print(f"  {name:18s} {status:26s} {len(names):5d} names  [{'cached' if cached else 'live'}]")
    # local PTR fallback for the /24: independent of every third party
    net = ".".join(a.ip.split(".")[:3]) + ".0/24"
    try:
        r = subprocess.run([tool("mapcidr"), "-s", "-silent", "-cidr", net], capture_output=True, text=True, timeout=10)
        ips = "\n".join(l for l in (r.stdout or "").splitlines()
                        if re.match(r"^\d+\.\d+\.\d+\.\d+$", l.strip())) if r.returncode == 0 else ""
        if ips:
            r = subprocess.run([tool("dnsx"), "-ptr", "-resp-only", "-silent"], input=ips,
                               capture_output=True, text=True, timeout=120)
            ptr = {x.strip().lower() for x in r.stdout.splitlines() if x.strip()}
            open(os.path.join(out, "ptr.txt"), "w").write("\n".join(sorted(ptr)) + "\n")
            union |= ptr
            print(f"  {'dnsx PTR /24':18s} {'ok (local tool)':26s} {len(ptr):5d} names")
    except (OSError, subprocess.TimeoutExpired):
        print("  dnsx PTR           skipped (tool missing or timed out)")
    open(os.path.join(out, "all.txt"), "w").write("\n".join(sorted(union)) + "\n")
    print(f"reverse {a.ip}: {len(union)} unique names")
    return 0


def cmd_live_ct(a):
    """Read the live CT stream for N minutes and keep certs for this domain.
    Independent of crt.sh/CertSpotter availability."""
    c = campaign(a.campaign)
    out = os.path.join(c, a.out)
    os.makedirs(out, exist_ok=True)
    names = set()
    proc = subprocess.Popen([tool("certstream"), "--json", "--full"], stdout=subprocess.PIPE,
                            stderr=subprocess.DEVNULL, text=True)
    end = time.time() + a.minutes * 60
    try:
        while time.time() < end:
            line = proc.stdout.readline()
            if not line:
                break
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            data = (msg.get("data") or {}).get("leaf_cert") or {}
            sans = list(data.get("all_domains") or []) + [data.get("subject", {}).get("CN", "")]
            for n in sans:
                n = str(n or "").lower().lstrip("*.")
                if n and (n == a.domain or n.endswith("." + a.domain)):
                    names.add(n)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
    open(os.path.join(out, "live-ct.txt"), "w").write("\n".join(sorted(names)) + "\n")
    print(f"live CT {a.minutes} min: {len(names)} name(s) -> {out}/live-ct.txt")
    return 0


def cmd_dns_history(a):
    """Passive-DNS history diff: what a name pointed at before vs now.
    Sources: mnemonic passive DNS (free) + the live resolver. One bounded query."""
    c = campaign(a.campaign)
    out = os.path.join(c, a.out)
    os.makedirs(out, exist_ok=True)
    cur = set()
    for rt in ("A", "AAAA", "CNAME"):
        r = subprocess.run([tool("dig"), "+short", a.domain, rt], capture_output=True, text=True, timeout=15)
        cur |= {x.strip().rstrip(".") for x in r.stdout.split() if x.strip()}
    hist = {}
    try:
        status, body = fetch(f"https://api.mnemonic.no/pdns/v3/{a.domain}?limit=1000", timeout=60)
        for row in (json.loads(body).get("data") or []):
            if not str(row.get("query", "")).lower().rstrip(".").endswith(a.domain.lower()):
                continue
            ans = str(row.get("answer") or "").strip().rstrip(".")
            if not ans:
                continue
            h = hist.setdefault(ans, {"first": row.get("firstSeenTimestamp"), "last": row.get("lastSeenTimestamp"), "n": 0})
            h["n"] += 1
            h["first"] = min(filter(None, (h["first"], row.get("firstSeenTimestamp"))), default=h["first"])
            h["last"] = max(filter(None, (h["last"], row.get("lastSeenTimestamp"))), default=h["last"])
    except Exception as exc:  # noqa: BLE001
        print("history fetch failed:", str(exc)[:100])
    import datetime as _dt

    def ts(v):
        try:
            return _dt.datetime.fromtimestamp(int(v) / 1000, _dt.timezone.utc).strftime("%Y-%m-%d")
        except (TypeError, ValueError):
            return "?"

    rows = []
    for val in sorted(hist):
        h = hist[val]
        rows.append((val, ts(h["first"]), ts(h["last"]), h["n"],
                     "current" if val in cur else "GONE"))
    with open(os.path.join(out, "history.tsv"), "w") as fh:
        fh.write(chr(9).join(["value","first_seen","last_seen","occurrences","state"]) + chr(10))
        for r in rows:
            fh.write("\t".join(map(str, r)) + "\n")
    gone = [r for r in rows if r[4] == "GONE"]
    print(f"dns history {a.domain}: {len(rows)} value(s), {len(gone)} GONE, {len(cur)} current")
    for r in gone[:10]:
        print(f"  GONE {r[0]:30s} {r[1]} -> {r[2]} ({r[3]}x)")
    return 0


def cmd_netblock(a):
    """ASN expansion: who owns the IP, which prefixes it announces."""
    c = campaign(a.campaign)
    out = os.path.join(c, a.out)
    os.makedirs(out, exist_ok=True)
    prefixes = set()
    # 1. Team Cymru whois: ASN + BGP prefix, no key
    try:
        r = subprocess.run(["whois", "-h", "whois.cymru.com", "-v", a.ip], capture_output=True, text=True, timeout=30)
        for line in r.stdout.splitlines():
            parts = [x.strip() for x in line.split("|")]
            if len(parts) >= 3 and parts[0].isdigit():
                asn, pref = parts[0], parts[2]
                print(f"  cymru        AS{asn:8s} {pref:20s} {parts[-1][:40]}")
                if "/" in pref:
                    prefixes.add(pref)
    except (OSError, subprocess.TimeoutExpired):
        print("  cymru        failed")
    # 2. PeeringDB API: every prefix the ASN announces
    if prefixes:
        asn = None
        for line in open(os.path.join(out, "asn.txt"), "w") if False else []:
            pass
        # derive the ASN from the first prefix line
        asn = a.asn or ""
    if a.asn:
        try:
            status, body = fetch(f"https://www.peeringdb.com/api/net?asn={a.asn.lstrip('AS')}")
            for row in json.loads(body).get("data") or []:
                for key in ("netblock", "irr_as_set"):
                    v = row.get(key)
                    if v and "/" in str(v):
                        prefixes.add(str(v))
            print(f"  peeringdb    {len(prefixes)} prefix(es) for AS{a.asn.lstrip('AS')}")
        except Exception as exc:  # noqa: BLE001
            print(f"  peeringdb    failed: {str(exc)[:60]}")
    open(os.path.join(out, "prefixes.txt"), "w").write("\n".join(sorted(prefixes)) + "\n")
    print(f"netblock: {len(prefixes)} prefix(es) -> {out}/prefixes.txt")
    return 0


def cmd_health(a):
    c = campaign(a.campaign)
    h = load(paths(c)["health"], {})
    if not h:
        print("no health data yet")
    for k, v in sorted(h.items()):
        print(f"{k:24s} ok={v.get('ok',0):<3d} fail={v.get('fail',0):<3d} last_ok={v.get('last_ok','-'):20s} last={v.get('last_error','')[:60]}")
    q = [l for l in open(paths(c)["queue"])] if os.path.isfile(paths(c)["queue"]) else []
    print(f"retry queue: {len(q)} row(s) -> {paths(c)['queue']}")
    return 0


def cmd_retry(a):
    c = campaign(a.campaign)
    if any(os.path.exists(os.path.join(c, "state", f)) for f in ("PAUSE_TESTING", "PAUSE_MATRIX")):
        print("paused: PAUSE_TESTING/PAUSE_MATRIX present, retry skipped")
        return 0
    qp = paths(c)["queue"]
    if not os.path.isfile(qp):
        print("queue empty")
        return 0
    rows = []
    for line in open(qp):
        try:
            rows.append(json.loads(line))
        except ValueError:
            pass
    keep, done = [], 0
    for r in rows:
        try:
            age = time.time() - time.mktime(time.strptime(r.get("ts", ""), "%Y-%m-%dT%H:%M:%S"))
        except ValueError:
            age = RETRY_AFTER
        if age < RETRY_AFTER:
            keep.append(r)
            continue
        status, names, _ = do_one(c, r["source"], r["url"], r["kind"], use_cache=True, force=True)
        print(f"retry {r['source']:18s} {status:26s} {len(names)} names")
        if status.startswith("ok"):
            done += 1
        else:
            r["ts"] = time.strftime("%Y-%m-%dT%H:%M:%S")
            keep.append(r)
        time.sleep(1)
    # merge atomically: rows appended by other runs while we worked are kept
    attempted = {(r.get("source"), r.get("url")) for r in rows}
    remaining = []
    with open(qp) as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if (r.get("source"), r.get("url")) not in attempted:
                remaining.append(r)
    remaining += keep
    tmp = qp + ".tmp"
    with open(tmp, "w") as fh:
        for r in remaining:
            fh.write(json.dumps(r) + "\n")
    os.replace(tmp, qp)
    print(f"recovered {done}, still queued {len(remaining)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--campaign", default=None)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("harvest"); p.add_argument("--domain", required=True); p.add_argument("--out", default="osint/harvest")
    p.add_argument("--force", action="store_true"); p.set_defaults(fn=cmd_harvest)
    p = sub.add_parser("reverse"); p.add_argument("--ip", required=True); p.add_argument("--out", default="osint/revip")
    p.add_argument("--force", action="store_true"); p.set_defaults(fn=cmd_reverse)
    p = sub.add_parser("live-ct"); p.add_argument("--domain", required=True); p.add_argument("--minutes", type=int, default=10)
    p.add_argument("--out", default="osint/live-ct"); p.set_defaults(fn=cmd_live_ct)
    p = sub.add_parser("dns-history"); p.add_argument("--domain", required=True)
    p.add_argument("--out", default="osint/dns-history"); p.set_defaults(fn=cmd_dns_history)
    p = sub.add_parser("netblock"); p.add_argument("--ip", required=True); p.add_argument("--asn", default="")
    p.add_argument("--out", default="osint/netblock"); p.set_defaults(fn=cmd_netblock)
    p = sub.add_parser("health"); p.set_defaults(fn=cmd_health)
    p = sub.add_parser("retry"); p.set_defaults(fn=cmd_retry)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())

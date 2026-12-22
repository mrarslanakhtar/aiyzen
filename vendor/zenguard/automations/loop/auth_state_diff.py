#!/usr/bin/env python3
"""auth_state_diff.py - identity differential on API responses (backlog C21).

The same endpoint answered as anon, user A and admin: the differences are the
authorization boundaries. It runs the identities that exist and records the
missing ones as BLOCKED_MISSING_AUTHORIZATION instead of guessing.

    python3 auth_state_diff.py --campaign ~/work/example-campaign [--limit 30]

Identity files (optional, one per identity): state/identities/<label>.env
    COOKIE="name=value; other=value"
    HEADER="Authorization: Bearer ..."

Output:
  state/auth_state_diff.tsv   identity, endpoint, status, size, body_sha
  state/auth_state_diffs.json endpoints whose answer differs per identity
Doctrine: 1 request/second per host, GET only, no state change.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import time

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
UA = "Mozilla/5.0 (X11; Linux x86_64) aiyzen-auth-diff"


def identities(camp):
    ids = {"anon": {}}
    d = os.path.join(camp, "state", "identities")
    if os.path.isdir(d):
        for fn in sorted(os.listdir(d)):
            if not fn.endswith(".env"):
                continue
            label = fn[:-4]
            env = {}
            for line in open(os.path.join(d, fn), errors="replace"):
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")
            ids[label] = env
    return ids


def get(url, env, save=None):
    cmd = ["curl", "-sS", "-m", "12", "-A", UA, "-o", "-", "-w", "\n%{http_code}\t%{size_download}", url]
    if env.get("COOKIE"):
        cmd += ["-H", "Cookie: " + env["COOKIE"]]
    if env.get("HEADER"):
        cmd += ["-H", env["HEADER"]]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        return "0", "0", ""
    body, _, tail = r.stdout.rpartition("\n")
    code, size = (tail.split("\t") + ["", ""])[:2]
    if save:
        try:
            os.makedirs(os.path.dirname(save), exist_ok=True)
            open(save, "w").write(body[:200000])
        except OSError:
            pass
    return code, size, hashlib.sha256(body.encode()).hexdigest()[:12]


def endpoints(camp):
    out = []
    for rel in ("urls/clean.txt", "state/endpoints.tsv"):
        fp = os.path.join(camp, rel)
        if not os.path.isfile(fp):
            continue
        for line in open(fp, errors="replace"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if rel.endswith(".tsv"):
                parts = line.split("\t")
                host = parts[0]
                path = parts[1] if len(parts) > 1 else "/"
                if not path.startswith("/"):
                    path = "/" + path
                out.append(f"https://{host}{path}")
            elif line.startswith("http"):
                out.append(line)
    return list(dict.fromkeys(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    ap.add_argument("--limit", type=int, default=30)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    ids = identities(camp)
    eps = endpoints(camp)[: a.limit]
    if not eps:
        print("no endpoints to test")
        return
    rows, diffs = [], {}
    for url in eps:
        host = url.split("/")[2]
        per = {}
        for label, env in ids.items():
            code, size, sha = get(url, env)
            per[label] = {"status": code, "size": size, "sha": sha}
            rows.append((label, url, code, size, sha))
            time.sleep(1)  # 1 request/second per host
        if len({(v["status"], v["sha"]) for v in per.values()}) > 1:
            diffs[url] = per
            for label in per:  # evidence for the difference
                get(url, ids[label], save=os.path.join(camp, "state", "tests", "auth-state-diff", "raw",
                                                      f"{label}__{url.split('//')[1].replace('/', '_')}.txt"))
                time.sleep(1)
    st = os.path.join(camp, "state")
    os.makedirs(st, exist_ok=True)
    with open(os.path.join(st, "auth_state_diff.tsv"), "w") as fh:
        fh.write("identity\tendpoint\tstatus\tsize\tbody_sha\n")
        for r in rows:
            fh.write("\t".join(map(str, r)) + "\n")
    expected = {"user_a", "user_b", "admin"}
    json.dump({"identities": sorted(ids), "blocked_missing": sorted(expected - set(ids)),
               "diffs": diffs}, open(os.path.join(st, "auth_state_diffs.json"), "w"), indent=2)
    print(f"{len(eps)} endpoint(s) x {len(ids)} identity(ies), {len(diffs)} differing endpoint(s)")
    if len(ids) == 1:
        print("BLOCKED_MISSING_AUTHORIZATION: only the anon identity exists "
              "(add state/identities/<label>.env; cross-account testing needs D7 permission)")
    for url, per in list(diffs.items())[:8]:
        print("  DIFF", url, {k: v["status"] for k, v in per.items()})


if __name__ == "__main__":
    main()

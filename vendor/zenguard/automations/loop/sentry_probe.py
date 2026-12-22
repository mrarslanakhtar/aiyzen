#!/usr/bin/env python3
"""sentry_probe.py - public Sentry DSN reachability (backlog C31).

A DSN found in a bundle is a write capability into the target's error tracker.
This tool collects every DSN from the corpus and proves the state with ONE
minimal event (the smallest proof; no bulk, no data touched).

    python3 sentry_probe.py --campaign ~/work/example-campaign

Output:
  state/sentry_probe.tsv   dsn_host, project, key_last4, status, accepts_events, event_id
Classes: ACCEPTS_EVENTS (200), KEY_VALID_BAD_PAYLOAD (400), REJECTED (401/403),
         UNREACHABLE (0/5xx).
Doctrine: one request per DSN, no bulk, the event is empty by design.
"""
import argparse
import glob
import json
import os
import re
import subprocess

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
DSN = re.compile(r"https://([0-9a-f]{32})@([A-Za-z0-9.-]+)/(\d+)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    found = {}
    roots = [os.path.join(camp, "state"), os.path.join(camp, "osint"), os.path.join(camp, "urls")]
    for root in roots:
        for fp in glob.glob(os.path.join(root, "**", "*"), recursive=True):
            if not os.path.isfile(fp) or os.path.getsize(fp) > 5_000_000:
                continue
            if not fp.endswith((".js", ".json", ".tsv", ".txt", ".html", ".md", ".jsonl")):
                continue
            try:
                text = open(fp, errors="replace").read()
            except OSError:
                continue
            for k, h, p in DSN.findall(text):
                found.setdefault((h, p, k), fp)
    rows = []
    for (host, proj, key), src in sorted(found.items()):
        r = subprocess.run(["curl", "-sS", "-m", "15", "-o", "-", "-w", "\n%{http_code}",
                            "-X", "POST", f"https://{host}/api/{proj}/store/",
                            "-H", "Content-Type: application/json",
                            "-H", f"X-Sentry-Auth: Sentry sentry_version=7, sentry_key={key}, sentry_client=aiyzen-recon/1.0",
                            "-d", "{}"], capture_output=True, text=True)
        body, _, code = r.stdout.rpartition("\n")
        code = code.strip() if r.returncode == 0 else "0"
        eid = ""
        try:
            eid = (json.loads(body) or {}).get("id", "")
        except ValueError:
            pass
        cls = ("ACCEPTS_EVENTS" if code == "200" else "KEY_VALID_BAD_PAYLOAD" if code == "400"
               else "REJECTED" if code in ("401", "403") else "UNREACHABLE")
        # read side: the public API must not answer without a token
        # the API root answers 200 with auth:null - that is a handshake, not access.
        # A data endpoint decides: /api/0/projects/ must be 401 without a token.
        rr = subprocess.run(["curl", "-sS", "-m", "12", "-w", "\n%{http_code}",
                             f"https://{host}/api/0/projects/"], capture_output=True, text=True)
        body2, _, rc2 = rr.stdout.rpartition("\n")
        read_code = rc2.strip() if rr.returncode == 0 else "0"
        read_state = "OPEN" if read_code == "200" and '"id"' in body2 else "gated"
        rows.append((host, proj, key[-4:], f"{code} {cls}", "yes" if code == "200" else "no", eid,
                     f"read:{read_code} {read_state}", os.path.relpath(src, camp)))
    st = os.path.join(camp, "state")
    with open(os.path.join(st, "sentry_probe.tsv"), "w") as fh:
        fh.write("dsn_host\tproject\tkey_last4\tstatus\taccepts_events\tevent_id\tread_access\tsource\n")
        for r in rows:
            fh.write("\t".join(r) + "\n")
    print(f"{len(rows)} DSN(s): " + ", ".join(f"{r[0]} -> {r[3]}" for r in rows))


if __name__ == "__main__":
    main()

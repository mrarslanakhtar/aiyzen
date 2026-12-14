#!/usr/bin/env python3
"""doctrine_guard.py - cron watchdog that keeps the escalation doctrine loud.

Exit 1 and log when any campaign has an open (non-terminal) finding, so the state is
visible between sessions. Never mutates campaign data.

    python3 doctrine_guard.py [--base ~/recon] [--quiet]
"""
import argparse, json, os, sys

HOME = os.path.expanduser("~")
TERMINAL = ("proven_p1", "closed_negative", "hard_gate")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=os.path.join(HOME, "recon"))
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    base = os.path.expanduser(a.base)
    bad = 0
    for t in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        fp = os.path.join(base, t, "state", "findings.jsonl")
        if not os.path.isfile(fp):
            continue
        opened = []
        for ln in open(fp, encoding="utf-8", errors="replace"):
            try:
                r = json.loads(ln)
            except Exception:
                continue
            if (r.get("end_state") or "open") not in TERMINAL:
                opened.append(f"{r.get('fid') or r.get('id')}({r.get('severity')})")
        if opened:
            bad += 1
            line = f"{t}: {len(opened)} open below P1 -> escalation required ({', '.join(opened[:5])})"
            if not a.quiet:
                print(line)
            log = os.path.join(base, t, "state", "doctrine.log")
            with open(log, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
    if not a.quiet:
        print(f"doctrine_guard: {'OK' if not bad else str(bad) + ' campaign(s) with open findings'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

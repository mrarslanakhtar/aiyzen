#!/usr/bin/env python3
"""vault_guard.py - fail the NEXT skill run if the vault was not synced.

Every skill must hand off to the hub (vault update). skill_sync.py writes a stamp
(state/vault_sync.json) after each sync; this recomputes the state signature and,
if it differs (a skill changed state but never synced the vault), prints an ERROR
with a HINT and exits 1 so the next skill run says so instead of silently drifting.

    python3 vault_guard.py --auto             # check all campaigns (plugin start gate)
    python3 vault_guard.py --target kraken    # check one

Exit 0 = fresh; 1 = stale (run skill_sync.py); 2 = no campaign/vault.
"""
import argparse
import os
import sys

SCRIPTS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPTS)
import skill_sync as ss  # noqa: E402


def check_one(t, c):
    d = c["campaign"]
    stamp = ss.read_stamp(d)
    if not os.path.isdir(d):
        return ("skip", f"{t}: no campaign dir")
    cur = ss.signature(d)
    if not stamp:
        # never synced yet: not a drift, the idle auto-sync will stamp it
        return ("unstamped", f"{t}: no vault_sync stamp yet (auto-sync will stamp it).")
    if stamp.get("sig") != cur:
        return ("stale", f"ERROR[vault-stale] {t}: state changed after the last vault sync "
                         f"(last {stamp.get('ts')}). HINT: the previous skill did not update the hub. "
                         f"Run `python3 {SCRIPTS}/skill_sync.py --target {t}` before continuing.")
    return ("fresh", f"{t}: vault fresh ({stamp.get('ts')})")


def project_of(c):
    real = os.path.realpath(c["campaign"])
    if os.path.basename(real) in ("01_recon", "02_recon", "recon", "state"):
        return os.path.dirname(real)
    return real


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--auto", action="store_true")
    ap.add_argument("--target")
    ap.add_argument("--cwd", default="")
    a = ap.parse_args()
    camps = ss.discover()
    if a.cwd:
        p = os.path.abspath(os.path.expanduser(a.cwd))
        camps = {t: c for t, c in camps.items()
                 if project_of(c) == p or p.startswith(project_of(c) + os.sep)
                 or project_of(c).startswith(p + os.sep)}
    if a.target:
        if a.target not in camps:
            print(f"ERROR[vault-guard] no vault found for target '{a.target}'. Register the campaign or run from ~/recon/<target>.")
            return 2
        state, msg = check_one(a.target, camps[a.target])
        print(msg)
        return 1 if state == "stale" else 0
    stale, fresh, skip = [], 0, 0
    for t, c in camps.items():
        state, msg = check_one(t, c)
        if state == "stale":
            stale.append(msg)
        elif state == "fresh":
            fresh += 1
        else:
            skip += 1
    for m in stale:
        print(m)
    if not a.auto:
        print(f"fresh={fresh} stale={len(stale)} skip={skip}")
    if stale:
        print("GATE FAILED: sync the vault before the next skill (skill_sync.py).")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

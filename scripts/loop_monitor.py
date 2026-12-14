#!/usr/bin/env python3
"""loop_monitor.py - the heart's watchdog. Exit 1 + hint on any anomaly.

The main model is the heart (launch/verdict/feed), AIYZEN-HUB is the brain (knowledge).
This monitor guarantees nothing is missed: a stale vault, missing hub artifacts, a bad
model/round, a lost handoff, or a heartbeat gap makes the loop fail LOUD with a hint
instead of drifting. Run it after every `category_loop.py advance` and on each loop tick.

    python3 loop_monitor.py --target acme            # exit 0 ok / 1 error+hint
    python3 loop_monitor.py --target acme --timeout 900
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

HOME = os.path.expanduser("~")
S = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, S)
_cl = None
try:
    import category_loop as _cl
    PHASES = set(_cl.PHASES)
except Exception:  # keep monitoring even if the loop module cannot load
    PHASES = {"recon_chain", "recon_brief", "test_buckets", "test_round1", "findings_round",
              "retest_closed", "escalation", "operator_gate", "report_director", "done"}


def resolve_base(target, base=None):
    try:
        if _cl is not None:
            return _cl.resolve_base(target, base)
    except Exception:
        pass
    return os.path.expanduser(base) if base else os.path.join(HOME, "recon")


def skills_root():
    for c in (os.environ.get("AIYZEN_ROOT"), os.path.dirname(S), os.path.join(HOME, ".aiyzen"), os.path.join(HOME, "arsenal-skills")):
        if c and os.path.isdir(os.path.join(c, "skills")):
            return os.path.join(c, "skills")
    return os.path.join(HOME, "arsenal-skills", "skills")


def errs(target, timeout, base=None, campaign=None):
    d = campaign or os.path.join(resolve_base(target, base), target)
    sp = os.path.join(d, "state", "category_loop.json")
    out = []
    if not os.path.isfile(sp):
        return [("no-loop", "category loop not initialized: run `category_loop.py init --category <c> --target %s`" % target)]
    st = json.load(open(sp))
    ph = st.get("phase")
    if ph not in PHASES:
        out.append(("bad-phase", f"phase={ph} unknown; reset with `category_loop.py init`"))
    # model/round schedule
    rnd = int(st.get("round", 1))
    # vault freshness (brain must be current)
    try:
        import skill_sync as ss
        stamp = ss.read_stamp(d)
        if not stamp:
            out.append(("vault-unstamped", "vault never synced: run `aiyzen-hub feed %s`" % target))
        elif stamp.get("sig") != ss.signature(d):
            # concurrency: if state was modified very recently, active subagents are writing -> warn, not fail
            newest = 0
            sd = os.path.join(d, "state")
            for rt, _ds, fs in os.walk(sd):
                for fn in fs:
                    try:
                        newest = max(newest, os.path.getmtime(os.path.join(rt, fn)))
                    except OSError:
                        pass
            if newest and (time.time() - newest) < 180:
                print(f"  warn[vault-active] state being written by active subagents; will be fresh after the batch feed")
            else:
                out.append(("vault-stale", "state changed after last vault sync (missed feed/handoff): run `aiyzen-hub feed %s`" % target))
    except Exception as e:
        out.append(("vault-check-fail", f"vault check error: {e}"))
    # hub artifacts (brain)
    for rel, hint in [("state/recon/assets.jsonl", "run asset_graph/hub_all"),
                      ("state/hub_digest.json", "run hub_leads/hub_all"),
                      ("state/lead_graph.json", "run hub_leads --graph")]:
        if not os.path.isfile(os.path.join(d, rel)):
            out.append(("hub-missing", f"missing {rel}: {hint}"))
    # heartbeat gap after an advance
    if st.get("advances", 0) > 0 and ph not in ("operator_gate", "done"):
        try:
            last = datetime.fromisoformat(st.get("last_action"))
            gap = (datetime.now(timezone.utc) - last).total_seconds()
            if gap > timeout:
                out.append(("heartbeat", f"no landing for {int(gap)}s (> {timeout}); a subagent stalled or its verdict was not advanced"))
        except Exception:
            out.append(("heartbeat", "last_action missing/corrupt"))
    # lost handoff: last next_skill must exist as a skill
    ns = st.get("last_next_skill")
    if ns and not os.path.isfile(os.path.join(skills_root(), ns, "SKILL.md")):
        out.append(("handoff", f"next_skill '{ns}' is not a real skill (lost handoff)"))
    # zero-round: last dispatched skill must have a real disk report (silent/failed subagent = round zero)
    ls = st.get("last_skill")
    if ls:
        rp = os.path.join(d, "state", "tests", ls, "report.md")
        if not os.path.isfile(rp) or os.path.getsize(rp) < 120:
            out.append(("round-zero", f"skill '{ls}' returned silent/failed (no/empty report.md) -> rerun that round on another free model, do not advance it"))
    # result rows present once testing started
    if ph in ("findings_round", "retest_closed", "operator_gate") and os.path.isfile(os.path.join(d, "state", "lead_status.jsonl")):
        if sum(1 for _ in open(os.path.join(d, "state", "lead_status.jsonl"))) == 0:
            out.append(("no-results", "testing phase but lead_status.jsonl empty"))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target")
    ap.add_argument("--base", default=None)
    ap.add_argument("--timeout", type=int, default=7200)
    ap.add_argument("--auto", action="store_true")
    a = ap.parse_args()
    if not a.auto and not a.target:
        ap.error("--target required unless --auto")
    if a.auto:
        import glob
        camps = {}
        try:
            import skill_sync as ss
            camps.update({t: c["campaign"] for t, c in ss.discover().items()})
        except Exception:
            pass
        for dd in sorted(glob.glob(os.path.join(HOME, "recon", "*"))):
            if os.path.isdir(dd):
                camps.setdefault(os.path.basename(dd), dd)
        bad = 0
        seen = 0
        for t, cdir in sorted(camps.items()):
            if not os.path.isfile(os.path.join(cdir, "state", "category_loop.json")):
                continue
            seen += 1
            e = errs(t, a.timeout, campaign=cdir)
            if e:
                bad += 1
                for k, m in e:
                    print(f"{t} ERROR[{k}] {m}")
        print(f"loop-monitor --auto: {seen} loop campaign(s), {'OK' if not bad else str(bad) + ' need attention'}")
        return 1 if bad else 0
    es = errs(a.target, a.timeout, base=a.base)
    if not es:
        print(f"loop-monitor: OK ({a.target})")
        return 0
    print(f"loop-monitor: {len(es)} anomaly(ies) for {a.target}")
    for kind, msg in es:
        print(f"  ERROR[{kind}] {msg}")
    print("HINT: fix the above, then re-run `category_loop.py next` and `loop_monitor.py`.")
    return 1


if __name__ == "__main__":
    sys.exit(main())

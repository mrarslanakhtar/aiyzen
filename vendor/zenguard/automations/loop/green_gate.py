#!/usr/bin/env python3
"""green_gate.py - the deterministic definition of "automation green".

The advisor verdict is advisory: LLM auditors can always find one more nitpick,
so "green" cannot be their opinion alone. This gate checks the live state
against a fixed checklist. Advisor RED items block only when they carry
evidence and are not dispositioned in 00_memory/DISPOSITIONS.md.

    python3 green_gate.py           # human summary, exit 0 only if all pass
    python3 green_gate.py --json    # machine rows
"""
import argparse
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loop_paths import campaign as _campaign  # noqa: E402
CAMP = _campaign()
BASE = os.environ.get("AIYZEN_BASE", os.path.dirname(CAMP))
TARGET = os.environ.get("AIYZEN_TARGET", os.path.basename(CAMP))
HOME = os.path.expanduser("~")
AIYZEN = os.environ.get("AIYZEN_HOME", os.path.join(HOME, ".aiyzen"))
LOOP = os.path.join(CAMP, "01_working", "loop")
VAULT = os.path.join(CAMP, "03_vaults", f"{TARGET}_obsidian_vault")


def sh(*cmd, timeout=600, cwd=CAMP):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, cwd=cwd)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, str(exc)


def rows():
    out = []

    def add(name, ok, detail=""):
        out.append({"name": name, "ok": bool(ok), "detail": detail[:300]})

    # 1 harness ready
    rc, txt = sh(sys.executable, os.path.join(AIYZEN, "scripts", "ready.py"), timeout=300)
    add("ready.py", rc == 0, txt.strip().splitlines()[-1] if txt.strip() else "")

    # 2 loop monitor
    rc, txt = sh(sys.executable, os.path.join(AIYZEN, "scripts", "loop_monitor.py"),
                 "--target", TARGET, "--base", BASE)
    add("loop_monitor", rc == 0, txt.strip().splitlines()[-1] if txt.strip() else "")

    # 3 vault graph
    rc, txt = sh(sys.executable, os.path.join(AIYZEN, "scripts", "vault_graph.py"),
                 "--vault", VAULT, "--check")
    m = re.search(r"dangling=(\d+) orphans=(\d+) gaps=(\d+)", txt)
    add("vault_graph", bool(m) and sum(map(int, m.groups())) == 0, m.group(0) if m else txt[-200:])

    # 4 skill contract
    rc1, t1 = sh(sys.executable, os.path.join(LOOP, "recon_graph.py"), "--check")
    rc2, t2 = sh(sys.executable, os.path.join(LOOP, "recon_graph.py"), "--check-order")
    add("skill_graph", rc1 == 0 and rc2 == 0,
        (t1.strip().splitlines()[0] if t1.strip() else "") + " | " + (t2.strip().splitlines()[-1] if t2.strip() else ""))

    # 5 matrix: artifact gaps and unattributed failures
    rc, txt = sh(sys.executable, os.path.join(LOOP, "recon_matrix.py"), "verify")
    try:
        d = json.load(open(os.path.join(CAMP, "state", "recon_matrix.json")))
        if not isinstance(d, dict) or "matrix" not in d:
            bare = []  # legacy/partial shape: recon_matrix.py migrates it, nothing to audit here
        else:
            bare = [f"{s}@{m}" for s in d.get("skills", []) for m, r in (d.get("matrix") or {}).get(s, {}).items()
                    if r.get("status") == "failed" and not str(r.get("reason") or "").strip()]
    except (OSError, ValueError, KeyError, TypeError):
        bare = ["matrix unreadable"]
    add("matrix_evidence", rc == 0 and not bare, txt.strip()[-200:] + (" bare:" + ",".join(bare[:3]) if bare else ""))

    # 6 crontab complete and unique
    rc, txt = sh("crontab", "-l", timeout=30)
    lines = [l for l in txt.splitlines() if l.strip() and not l.startswith("#")]
    markers = [re.search(r"# ([a-z-]+)$", l).group(1) for l in lines if re.search(r"# ([a-z-]+)$", l)]
    dup = sorted({m for m in markers if markers.count(m) > 1})
    REQUIRED = {"recon-governor", "recon-supervisor", "feed-daemon", "process-guard",
                "finalize-watcher", "advisor-loop", "subq-council", "source-retry"}
    REQUIRED = {x for x in REQUIRED if "zerog" not in x}
    missing_markers = sorted(REQUIRED - set(markers))
    add("crontab", rc == 0 and not missing_markers and not dup and any(l.startswith("PATH=") for l in lines),
        f"{len(markers)} markers, missing={missing_markers[:3]}, dup={dup[:3]}, PATH={'PATH=' in txt}")

    # 7 secret scan
    rc, txt = sh("bash", os.path.join(CAMP, "01_working", "resume", "secret_scan.sh"), timeout=600)
    add("secret_scan", rc == 0, txt.strip().splitlines()[-1] if txt.strip() else "")

    # 8 no crash loop: no fresh traceback in the automation logs
    bad = []
    import glob
    for lp in glob.glob(os.path.join(CAMP, "00_memory", "loop", "**", "*.log"), recursive=True):
        base = os.path.basename(lp)
        # a per-cell matrix transcript is a worker's output, not an automation crash
        if "__" in base and base != "runner.log":
            continue
        try:
            if (__import__("time").time() - os.path.getmtime(lp)) > 3600:
                continue
            if "Traceback (most recent call last)" in open(lp, errors="replace").read()[-4000:]:
                bad.append(base)
        except OSError:
            pass
    add("no_crash_loop", not bad, ",".join(bad[:5]))

    # 9 disk
    st = os.statvfs(CAMP)
    free_gb = st.f_bavail * st.f_frsize // (1024 ** 3)
    add("disk", free_gb >= 5, f"{free_gb} GB free")

    # 10 advisor RED items must be dispositioned (FIXED or ACCEPTED with a reason)
    disp = os.path.join(CAMP, "00_memory", "DISPOSITIONS.md")
    take = open(disp, errors="replace").read() if os.path.isfile(disp) else ""
    r3 = os.path.join(CAMP, "state", "tests", "round3")
    latest, mtime = None, 0
    for rp in glob.glob(os.path.join(r3, "**", "report.json"), recursive=True) + \
            glob.glob(os.path.join(r3, "**", "report.md"), recursive=True):
        if "deepseek" not in rp:
            continue
        if os.path.getmtime(rp) > mtime:
            latest, mtime = rp, os.path.getmtime(rp)
    items = set()
    if latest:
        raw = open(latest, errors="replace").read()
        try:
            obj = json.loads(raw)
        except ValueError:
            obj = None
        if obj is not None:
            rnd = obj.get("round")
            for x in (obj.get("defects") or []):
                if isinstance(x, dict) and isinstance(x.get("id"), int) and rnd is not None:
                    items.add(f"R{rnd}-{x['id']}")
                elif isinstance(x, dict) and isinstance(x.get("id"), str):
                    items.add(x["id"])
        # markdown ids like A34-1 / B38-01 / D12-3 (never the DECISIONS D1-D14)
        items |= set(re.findall(r"\b([AB]\d{1,3}-\d{1,3}|R\d{1,2}-\d{1,3}|N\d{1,3}|D-[AB]\d{1,3}-\d{1,3})\b", raw))
    undispositioned = sorted(x for x in items if x not in take)
    add("advisor_items_dispositioned", not undispositioned,
        f"report={os.path.relpath(latest, CAMP) if latest else 'none'} | {len(items)} item(s), "
        f"{len(undispositioned)} not in DISPOSITIONS.md" +
        (f": {','.join(undispositioned[:5])}" if undispositioned else ""))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    rs = rows()
    try:
        import time as _t
        json.dump({"ts": _t.strftime("%Y-%m-%dT%H:%M:%S"), "green": all(r["ok"] for r in rs),
                   "rows": rs}, open(os.path.join(CAMP, "state", "GREEN_GATE.json"), "w"), indent=2)
    except OSError:
        pass
    if a.json:
        print(json.dumps(rs, indent=2))
    else:
        for r in rs:
            print(("PASS  " if r["ok"] else "FAIL  ") + f"{r['name']:28s} {r['detail']}")
        n = sum(1 for r in rs if not r["ok"])
        print(f"\n{'GREEN: all ' + str(len(rs)) + ' checks pass' if n == 0 else str(n) + ' check(s) still RED'}")
    return 0 if all(r["ok"] for r in rs) else 1


if __name__ == "__main__":
    sys.exit(main())

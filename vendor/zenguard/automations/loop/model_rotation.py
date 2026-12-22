#!/usr/bin/env python3
"""model_rotation.py - working-model subagent rotation for this campaign.

Implements the AIYZEN model rules on this machine, using only models that have
been probed and answered:

  free-first, task lanes (general / long / aggressive / decision),
  max 5 workers in parallel, max 2 workers per model, max 2 skills per worker,
  round-robin rotation so the same model is never asked twice for one job,
  fallback to the next working model when a launch fails.

State: <campaign>/state/model_pool.json (probe results, rotation cursor, batch counts).

Commands
  probe [--models a,b] [--workers 2] [--timeout 150]
  pool [--lane general]
  next --lane general [--batch round2]
  batch [--size 5] [--skills-per 2] [--skills a,b,c] [--lane general]
  plan
  reset --batch round2
"""
import argparse
import json
import os
import re
import signal
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

HOME = os.path.expanduser("~")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loop_paths import campaign, target as _target, base as _base  # noqa: E402
CAMP = campaign()
TARGET = _target(CAMP)
STATE = os.path.join(CAMP, "state", "model_pool.json")
CAPS = {"parallel": 5, "per_model": 2, "skills_per_worker": 2}

# Free-first shortlist: the lanes the rules name, limited to what this machine
# actually exposes in `opencode models`.
SHORTLIST = [
    {"id": "tokenrouter/deepseek/deepseek-v4.1-flash-1017-free", "lane": ["general", "aggressive"], "free": True},
    {"id": "tokenrouter/deepseek/deepseek-v4.1-flash-1214-free", "lane": ["general", "aggressive"], "free": True},
    {"id": "tokenrouter/z-ai/glm-5.3-free", "lane": ["general"], "free": True},
    {"id": "opencode/deepseek-v4.1-flash-free", "lane": ["general"], "free": True},
    {"id": "subq/subq-savant-1.4", "lane": ["long", "general"], "free": True},
    {"id": "flyrouter/deepseek-v4.1-flash-1214-free", "lane": ["general", "aggressive"], "free": True},
    {"id": "coarena/deepseek-v4-1-flash-1017", "lane": ["general", "aggressive"], "free": True},
    {"id": "coarena/ergo-1-0", "lane": ["general"], "free": True},
]
LANES = ("general", "long", "aggressive", "decision")
PROBE_TTL = int(os.environ.get("MODEL_PROBE_TTL", "3600"))  # a working status older than this is not trusted

# THE RULE: free only, a ranked open-ended allowlist across providers (no fixed
# count cap). Paid models are never dispatched, never probed into the pool and
# never accepted by run_skill.sh. Rank = freedom/headroom first, then latency,
# then context; new verified free lanes are appended.
# Dead lanes are out of the mechanism (operator instruction, 2026-12-19).
# A lane returns to TOP_FREE only after a fresh probe says "working".
RESERVE_DEAD = {
    "opencode-go/hy4-flash",
    "opencode-go/deepseek-v4.1-flash",
    "opencode-go/gpt-6-luna",
    "opencode-go/deepseek-v4.1-flash-fast",
    "tokenrouter/deepseek/deepseek-v4.1-flash-1017-free",
    "tokenrouter/z-ai/glm-5.3-free",
    "opencode/muse-ember-1.1-free",
    "tokenrouter/deepseek/deepseek-v4.1-flash-1214-free",
}

# Live-probed 2026-12-22 from the operator order file
# (working-models-2026-12-21.md). Working lanes in that file's order; a
# limited lane stays last until it recovers; dead lanes are removed.
TOP_FREE = [
    "opencode-go/subq-savant-1.4-free",
    "flyrouter/deepseek-v4.1-flash-1214-free",
    "subq/subq-savant-1.4",
    "sandbase/deepseek/deepseek-v4.1-flash:free",
    "sandbase/deepseek/deepseek-v4.1-flash-1214:free",
    "crowllm/nemotron-3.5-lightning-30b-a3b-uncensored:free",
    "opencode-go/beam-contributor",
    "opencode-go/iceman-contributor-free",
    "opencode/deepseek-v4.1-flash-free",
    "opencode/flint-v1.1-free",
    "opencode/hy4-flash-free",
    "opencode/nemotron-3.5-lightning-free",
    "opencode/nemotron-3.5-super-vl-free",
    "opencode/mimo-v2.6-flash-free",
    "opencode/iceman-free",
    "opencode/big-pickle",
    "openrouter/z-ai/glm-5.3:free",
    "openrouter/liquid/lfm-3-1.7b:free",
    "openrouter/nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
    "openrouter/nvidia/nemotron-3.5-lightning:free",
    "openrouter/nvidia/nemotron-3.5-super-vl:free",
    "openrouter/recursive/flint-v1.1:free",
    "openrouter/~recursive/flint-latest:free",
    "crowllm/glm-5.3-flash:free",
]


FREE_EXACT = {"opencode/big-pickle"}  # $0 in the live catalog, no "-free" in the id


def free_lane(model):
    """Free by explicit zero-cost entry, by name convention, or by plan lane.
    Never infer "free" from a provider's marketing: an exact entry or a
    -free/:free id, SubQ, or the Go Plus subscription group."""
    if model in METERED:
        return False
    if model in FREE_EXACT:
        return True
    return bool(re.search(r"(-free$|:free$|^subq/|^opencode-go/)", model))


METERED = {"opencode-go/glm-5.3", "opencode-go/kimi-k3", "opencode-go/qwen3.8-max",
           "opencode-go/glm-5.4", "opencode-go/kimi-k3.1-pro", "opencode-go/qwen4-max",
           "opencode-go/step-5", "opencode-go/grok-4.7", "opencode-go/gemini-4-argon",
           "opencode-go/claude-haiku-5-5", "opencode-go/minimax-m4", "opencode-go/deepseek-v4-pro"}


def is_free(model):
    """Dispatch rule: only lanes on the free allowlist may run. free_lane() is the
    second, independent guard against a typo or an edit that drops a paid id in."""
    return model in TOP_FREE and free_lane(model)


def load():
    try:
        return json.load(open(STATE))
    except (OSError, ValueError):
        return {"updated": None, "models": {}, "rotation": {"index": 0}, "batches": {}}


_POOL_DEPTH, _POOL_FH = 0, None


class _PoolLock:
    """Reentrant pool lock: load-modify-save runs under one acquisition."""

    def __enter__(self):
        global _POOL_DEPTH, _POOL_FH
        if _POOL_DEPTH == 0:
            import fcntl
            os.makedirs(os.path.dirname(STATE), exist_ok=True)
            _POOL_FH = open(os.path.join(CAMP, "state", "model_pool.lock"), "w")
            fcntl.flock(_POOL_FH, fcntl.LOCK_EX)
        _POOL_DEPTH += 1
        return self

    def __exit__(self, *exc):
        global _POOL_DEPTH, _POOL_FH
        _POOL_DEPTH -= 1
        if _POOL_DEPTH == 0 and _POOL_FH is not None:
            import fcntl
            fcntl.flock(_POOL_FH, fcntl.LOCK_UN)
            _POOL_FH.close()
            _POOL_FH = None


def save(d):
    """Serialized: probe, penalize and next all rewrite the pool."""
    d["updated"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    with _PoolLock():
        tmp = STATE + f".tmp.{os.getpid()}"
        with open(tmp, "w") as fh:
            json.dump(d, fh, indent=2, sort_keys=True)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, STATE)


def shortlist_map():
    return {m["id"]: m for m in SHORTLIST}


def infer_lane(model):
    low = model.lower()
    if "subq" in low or "nemotron-3-ultra" in low:
        return ["long", "general"]
    if "uncensored" in low or "abliterated" in low:
        return ["aggressive", "general"]
    if "deepseek" in low:
        return ["general", "aggressive"]
    return ["general"]


def discover_models():
    """Every configured model that looks free, so a new subscription
    (opencode-go/*-free) enters the mechanism without a code change."""
    try:
        out = subprocess.run(["opencode", "models"], capture_output=True, text=True, timeout=90).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    keep = []
    for line in out.splitlines():
        m = line.strip()
        if not m or "/" not in m:
            continue
        if re.search(r"(-free$|:free$|^subq/)", m) and "runcomputer" not in m:
            keep.append(m)
    return sorted(set(keep))


def opencode_bin():
    """Absolute path: cron has no ~/.opencode/bin in PATH."""
    for c in (os.environ.get("SUBQ_OPENCODE"), os.path.join(HOME, ".opencode/bin/opencode"),
              shutil.which("opencode"), "/usr/local/bin/opencode"):
        if c and os.path.exists(c):
            return c
    return "opencode"


def probe_one(model, timeout):
    t0 = time.time()
    cmd = [opencode_bin(), "run", "--standalone", "--agent", "build", "--model", model, "--auto",
           "--title", "model-probe", "Reply with exactly: OK"]
    proc = subprocess.Popen(cmd, cwd=CAMP, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, start_new_session=True,
                            env=dict(os.environ, AIYZEN_NO_FALLBACK="1"))
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)  # kill the whole tree, not just the parent
        except OSError:
            proc.kill()
        proc.communicate()
        return model, "limited", timeout, "timeout (process group killed) - transient, not dead"
    r = subprocess.CompletedProcess(cmd, proc.returncode, stdout, stderr)
    out = ((r.stdout or "") + "\n" + (r.stderr or "")).strip()
    lines = [l.strip() for l in out.splitlines() if l.strip()]
    # the model's answer is the last non-empty line; provider errors are
    # explicit lines (Error:, ! retrying ...), never the word "error" in prose
    answer = lines[-1] if lines else ""
    err_lines = [l for l in lines if re.match(r"^(Error:|!|.*\bretrying\b)", l, re.I)]
    dt = round(time.time() - t0, 1)
    joined = " ".join(err_lines).lower()
    if re.search(r"free usage limit|quota|rate.?limit|429|503|502|500|go is active|maintenance|overload|unavailable|temporar|timed? ?out|service unavailable", joined):
        return model, "limited", dt, " ".join(err_lines)[-300:]
    if r.returncode != 0 or err_lines:
        return model, "dead", dt, " ".join(err_lines)[-300:] or out[-300:]
    if re.fullmatch(r"ok[.!]?", answer.strip(), re.I):
        return model, "working", dt, ""
    return model, "working" if answer else "dead", dt, ("" if answer else out[-300:])


def cmd_probe(a):
    if a.dry_run:
        return _probe(a)  # prints the plan, returns an int
    # the pool lock guards only the read and the write, never the ~20 min of probes
    results = _probe(a)
    with _PoolLock():
        d = load()
        for model, status, dt, err in results:
            entry = d["models"].setdefault(model, {"successes": 0, "failures": 0})
            entry.update({"status": status, "latency_s": dt, "error": err,
                          "lane": infer_lane(model),
                          "free": free_lane(model),
                          "last_probe": time.strftime("%Y-%m-%dT%H:%M:%S%z")})
            if status == "working":
                entry["successes"] = entry.get("successes", 0) + 1
            else:
                entry["failures"] = entry.get("failures", 0) + 1
        save(d)
    for model, status, dt, err in results:
        print(f"{status:8s} {dt:>6}s  {model}" + (f"  ({err.splitlines()[-1][:100]})" if err else ""))
    return 0


def _probe(a):
    a = a or argparse.Namespace(discover=False, models=None, dry_run=False, workers=2, timeout=150)
    d = load()
    base = list(TOP_FREE)  # the allowlist is the probe set; legacy shortlist ids are not dispatched
    if a.discover:
        base += discover_models()
    want = [x.strip() for x in (a.models.split(",") if a.models else base) if x.strip()]
    want = [m for m in dict.fromkeys(want) if (d["models"].get(m) or {}).get("status") != "removed"]
    paid = [m for m in want if not free_lane(m) or m in METERED]
    if paid and not a.allow_paid_probe:
        print("refusing to probe non-free models: " + ", ".join(paid[:5]), file=sys.stderr)
        want = [m for m in want if free_lane(m) and m not in METERED]
    if a.dry_run:
        print(json.dumps({"would_probe": want, "count": len(want),
                          "workers": a.workers, "timeout": a.timeout}, indent=2))
        return 0
    results = []
    with ThreadPoolExecutor(max_workers=max(1, min(a.workers, CAPS["parallel"]))) as ex:
        futs = {ex.submit(probe_one, m, a.timeout): m for m in want}
        for f in as_completed(futs):
            try:
                model, status, dt, err = f.result()
            except Exception as exc:  # one bad lane must not discard the others
                model, status, dt, err = futs[f], "dead", 0.0, f"probe crashed: {exc}"
            results.append((model, status, dt, err))
    return results


def working(d, lane=None):
    """Working models in TOP_FREE order. Free-only is enforced here, so every
    consumer (next, batch, run_skill) inherits the rule."""
    out = []
    now_ts = time.time()
    for mid in TOP_FREE:
        m = d["models"].get(mid) or {}
        if m.get("status") != "working":
            continue
        if float(m.get("cooldown_until") or 0) > now_ts:
            continue  # recently refused by the provider: do not burn a slot on it
        try:
            age = now_ts - time.mktime(time.strptime(m.get("last_probe", ""), "%Y-%m-%dT%H:%M:%S%z"))
        except (ValueError, TypeError):
            continue  # unknown freshness is not fresh (same rule as advisor_loop._lane_ok)
        if age > PROBE_TTL:
            continue  # stale: re-probe before trusting it
        if lane and lane not in (m.get("lane") or ["general"]):
            continue
        out.append(mid)
    return out


def cmd_pool(a):
    d = load()
    for mid, m in sorted(d["models"].items()):
        print(f"{m.get('status','untested'):8s} {mid:58s} lanes={','.join(m.get('lane') or ['general'])}")
    w = working(d, a.lane)
    print(f"\nworking{f' in {a.lane}' if a.lane else ''}: {len(w)}")
    return 0


def cmd_next(a):
    with _PoolLock():
        return _next(a)


def _next(a):
    d = load()
    pool = working(d, a.lane)
    if not pool:
        print("no working model in this lane; run: model_rotation.py probe", file=sys.stderr)
        return 2
    b = d["batches"].setdefault(a.batch, {"counts": {}})
    i = int(d["rotation"].get("index", 0))
    for k in range(len(pool)):
        cand = pool[(i + k) % len(pool)]
        if b["counts"].get(cand, 0) < CAPS["per_model"]:
            b["counts"][cand] = b["counts"].get(cand, 0) + 1
            d["rotation"]["index"] = (i + k + 1) % len(pool)
            save(d)
            print(cand)
            return 0
    print("every working model is at the per-model cap for this batch", file=sys.stderr)
    return 3


def cmd_batch(a):
    with _PoolLock():
        return _batch(a)


def _batch(a):
    d = load()
    pool = working(d, a.lane)
    if not pool:
        print(json.dumps({"error": "no working model", "hint": "run probe first"}))
        return 2
    skills = [s.strip() for s in (a.skills.split(",") if a.skills else []) if s.strip()]
    workers, i, si = [], int(d["rotation"].get("index", 0)), 0
    b = d["batches"].setdefault(a.batch, {"counts": {}})
    counts = b["counts"]
    for n in range(a.size):
        for k in range(len(pool)):
            cand = pool[(i + k) % len(pool)]
            if counts.get(cand, 0) < CAPS["per_model"]:
                break
        else:
            break
        counts[cand] = counts.get(cand, 0) + 1
        i = (i + 1) % len(pool)
        grp = skills[si:si + min(a.skills_per, CAPS["skills_per_worker"])] if skills else []
        si += len(grp)
        workers.append({"worker": n + 1, "model": cand, "skills": grp})
    d["rotation"]["index"] = i
    b["counts"] = counts
    save(d)
    print(json.dumps({"caps": CAPS, "lane": a.lane, "batch": a.batch, "workers": workers}, indent=2))
    return 0


def cmd_penalize(a):
    with _PoolLock():
        return _penalize(a)


def _penalize(a):
    d = load()
    e = d["models"].setdefault(a.model, {})
    e["cooldown_until"] = int(time.time()) + a.seconds
    e["cooldown_reason"] = a.reason
    save(d)
    print(f"cooldown {a.seconds}s on {a.model}: {a.reason}")
    return 0


def cmd_top(a):
    d = load()
    for i, mid in enumerate(TOP_FREE, 1):
        st = (d["models"].get(mid) or {}).get("status", "untested")
        print(f"{i:2d}. {st:8s} {mid}")
    print(f"\nrule: free only ({len(TOP_FREE)} lanes, no count cap), rotation max 2 per model, 5 parallel")
    return 0


def cmd_allowed(a):
    ok = is_free(a.model)
    print(("ALLOWED " if ok else "REFUSED ") + a.model)
    return 0 if ok else 2


def cmd_plan(a):
    d = load()
    print(json.dumps({
        "rules": CAPS,
        "lanes": list(LANES),
        "working": {ln: working(d, ln) for ln in LANES},
        "rotation_index": d["rotation"].get("index", 0),
        "state": STATE,
    }, indent=2))
    return 0


def cmd_reconcile(a):
    with _PoolLock():
        return _reconcile(a)


def _reconcile(a):
    """Keep the pool honest with the allowlist: a working model that is not
    allowed is 'reserve', never 'working', so no report can call it available."""
    d = load()
    n = 0
    for m, e in d["models"].items():
        if e.get("status") == "working" and m not in TOP_FREE:
            e["status"] = "reserve"
            e["free"] = False
            e["error"] = "not on the free allowlist; dispatch refused"
            n += 1
    save(d)
    print(f"moved {n} non-allowlisted working model(s) to reserve")
    return 0


def cmd_reset(a):
    with _PoolLock():
        return _reset(a)


def _reset(a):
    d = load()
    d["batches"].pop(a.batch, None)
    save(d)
    print(f"reset {a.batch}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("probe"); p.add_argument("--models"); p.add_argument("--discover", action="store_true")
    p.add_argument("--dry-run", action="store_true"); p.add_argument("--workers", type=int, default=2)
    p.add_argument("--timeout", type=int, default=150)
    p.add_argument("--allow-paid-probe", action="store_true"); p.set_defaults(fn=cmd_probe)
    p = sub.add_parser("pool"); p.add_argument("--lane"); p.set_defaults(fn=cmd_pool)
    p = sub.add_parser("next"); p.add_argument("--lane", default="general"); p.add_argument("--batch", default="default"); p.set_defaults(fn=cmd_next)
    p = sub.add_parser("batch"); p.add_argument("--batch", default="default"); p.add_argument("--size", type=int, default=CAPS["parallel"]); p.add_argument("--skills-per", type=int, default=CAPS["skills_per_worker"]); p.add_argument("--skills", default=""); p.add_argument("--lane", default="general"); p.set_defaults(fn=cmd_batch)
    p = sub.add_parser("top"); p.set_defaults(fn=cmd_top)
    p = sub.add_parser("penalize"); p.add_argument("--model", required=True); p.add_argument("--seconds", type=int, default=3600)
    p.add_argument("--reason", default=""); p.set_defaults(fn=cmd_penalize)
    p = sub.add_parser("allowed"); p.add_argument("--model", required=True); p.set_defaults(fn=cmd_allowed)
    p = sub.add_parser("plan"); p.set_defaults(fn=cmd_plan)
    p = sub.add_parser("reconcile"); p.set_defaults(fn=cmd_reconcile)
    p = sub.add_parser("reset"); p.add_argument("--batch", required=True); p.set_defaults(fn=cmd_reset)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())

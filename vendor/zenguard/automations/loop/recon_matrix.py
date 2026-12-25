#!/usr/bin/env python3
"""recon_matrix.py - run EVERY recon skill on EVERY working free model.

The operator's rule: each recon skill runs at least once on each working model,
a failure is recorded and the matrix moves on, and coverage is reported as X/X
per skill (green only when every model has a terminal row).

State: <campaign>/state/recon_matrix.json (resumable, one row per skill x model).
Logs:  <campaign>/00_memory/loop/matrix/<skill>__<model>.log
Reports: <campaign>/state/tests/matrix/<model>/<skill>/{report.md,report.json,raw/,leads.jsonl}

Caps (from the model rules): 5 workers in parallel, 2 per model, 1 skill per worker.
Every worker keeps the campaign discipline: RECON ONLY, 1 request/second/host,
scope state/scope.json, disk-first.

Commands
  init [--skills a,b] [--models x,y]   build/refresh the matrix
  status [--json]                     coverage X/X per skill + totals
  run [--foreground]                  run pending cells until none are left
  ensure                              start the runner if work is pending and it is not running
  reset --skill <s> [--model <m>]      put failed cells back to pending
"""
import argparse
import fcntl
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone

HOME = os.path.expanduser("~")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loop_paths import campaign, target as _target, base as _base  # noqa: E402
CAMP = campaign()
TARGET = _target(CAMP)
AIYZEN = os.path.join(HOME, ".aiyzen")
MATRIX = os.path.join(CAMP, "state", "recon_matrix.json")
PIDFILE = os.path.join(CAMP, "state", "recon_matrix.pid")
LOGDIR = os.path.join(CAMP, "00_memory", "loop", "matrix")
TESTDIR = os.path.join(CAMP, "state", "tests", "matrix")
PARALLEL = int(os.environ.get("AIYZEN_MATRIX_PARALLEL", "5"))  # operator: 5 max (2026-12-21)
PER_MODEL, TIMEOUT = 2, 2700
PRIMARY_MODELS = 5  # matrix columns; a failed slot is filled by the next live fallback
PINNED_SKIP = set()  # no hard stops: every recon skill runs

# Discovery first, permanently: you cannot test a target you have not found.
# Everything after the first block keeps the catalogue order.
DISCOVERY_FIRST = [
    "scope-policy",
    "estate-discovery",
    "osint-footprint",
    "bbot-recon",
    "scopesentry",
    "asset-harvest",
    "host-coverage",
    "historical-sweep",
    "browse-browser",
    "caido-traffic",
    "playwright-cli",
    "url-js-harvest",
    "url-normalization",
    "js-bundle-diffing",
    "js-deobfuscation",
    "js-endpoint-mining",
    "code-leak-recon",
    "visual-tech-recon",
    "tech-cve-triage",
    "takeover-recon",
    "content-discovery",
    "api-spec-recon",
    "graphql-ws-grpc-recon",
    "cloud-recon",
    "info-disclosure",
    "recon-secrets-config",
    "recon-oauth-dcr",
    "recon-push-notifications",
    "recon-ai-llm",
    "recon-injection-mapping",
    "api-recon",
    "supply-chain-attack-recon",
    "hunt-shadow-api",
    "hunt-metrics-exposure",
    "recon-scope-triage",
    "recon-ledger",
    "regression-hunting",
    "mobile-recon",
    "recon-binary-apps",
    "bb-local-toolkit",
    "redteam-mindset",
    "hub-lead-nodes",
]


def ordered(skills):
    """Discovery skills first, the rest in catalogue order (stable)."""
    rank = {s: i for i, s in enumerate(DISCOVERY_FIRST)}
    return sorted(skills, key=lambda s: (rank.get(s, 10 ** 6), skills.index(s)))


def _run_model(for_model, live, fallback, counts=None):
    """The model that will execute this cell: its own when live, else the least-loaded live
    fallback (so five workers spread over five lanes instead of stacking on the first one).
    The cell key never changes, so the matrix stays 5 columns and the ledger keeps its identity."""
    if for_model in live:
        return for_model
    cands = [x for x in fallback if x in live]
    if not cands:
        return None
    if counts:
        return min(enumerate(cands), key=lambda t: (counts.get(t[1], 0), t[0]))[1]
    return cands[0]


def fresh_artifact(outdir, started_iso):
    """The single definition of a real landing artifact: report.md >= 200 bytes
    AND a valid non-empty report.json, both newer than the cell start."""
    try:
        started = datetime.fromisoformat(str(started_iso or "")).timestamp()
    except ValueError:
        started = 0
    md = os.path.join(outdir, "report.md")
    js = os.path.join(outdir, "report.json")
    if not (os.path.isfile(md) and os.path.getsize(md) >= 200):
        return False
    try:
        data = json.load(open(js))
    except (OSError, ValueError):
        return False
    if not data:
        return False
    for fp in (md, js):
        if started and os.path.getmtime(fp) < started - 5:
            return False
    return True


def _recon_fallback(d, skill, model):
    """Next recon skill in matrix order still pending for this model.
    Handoffs never leave the recon category: testing belongs to ARTEX."""
    skills = d.get("skills", [])
    if skill not in skills:
        return None
    i = skills.index(skill)
    for k in range(1, len(skills) + 1):
        cand = skills[(i + k) % len(skills)]
        if d.get("matrix", {}).get(cand, {}).get(model, {}).get("status") == "pending":
            return cand
    return None


def cmd_audit(a):
    """Matrix-aware round audit: coverage, artifact freshness, leads, findings,
    escalations, vault graph and loop monitor in one machine-readable record."""
    d = load()
    rows = coverage(d)
    total = sum(r["total"] for r in rows)
    done = sum(r["done"] for r in rows)
    failed = sum(r["failed"] for r in rows)
    running = sum(r["running"] for r in rows)
    pending = total - done - failed - running
    gaps = []
    for sk in d.get("skills", []):
        for m, row in d["matrix"].get(sk, {}).items():
            if row.get("status") == "done" and not fresh_artifact(os.path.join(TESTDIR, slug(m), sk), row.get("started")):
                gaps.append(f"{sk} @ {m}")
            if row.get("status") == "failed" and not str(row.get("reason") or "").strip():
                gaps.append(f"{sk} @ {m} (failed without a reason)")
    def n(path):
        try:
            return sum(1 for _ in open(os.path.join(CAMP, path)))
        except OSError:
            return 0
    graph = ""
    try:
        graph = subprocess.run([sys.executable, os.path.expanduser("~/.aiyzen/scripts/vault_graph.py"),
                                "--vault", os.path.join(CAMP, "03_vaults", f"{TARGET}_obsidian_vault"),
                                "--check"], capture_output=True, text=True, timeout=900).stdout.splitlines()
        graph = graph[1] if len(graph) > 1 else ""
    except (OSError, subprocess.TimeoutExpired):
        pass
    monitor = subprocess.run([sys.executable, os.path.expanduser("~/.aiyzen/scripts/loop_monitor.py"),
                              "--target", TARGET, "--base", os.path.dirname(CAMP)],
                             capture_output=True, text=True, timeout=300).returncode
    rec = {"ts": now(), "matrix": {"total": total, "done": done, "failed": failed, "running": running, "pending": pending},
           "artifact_gaps": gaps[:200], "artifact_gap_count": len(gaps),
           "leads": n("state/leads.jsonl"), "findings": n("state/findings.jsonl"),
           "escalations": n("state/escalations.jsonl"), "vault_graph": graph,
           "loop_monitor_rc": monitor,
           "verdict": "covered" if total > 0 and done > 0 and failed == 0 and pending == 0 and running == 0 and not gaps else "incomplete"}
    os.makedirs(os.path.join(CAMP, "audit"), exist_ok=True)
    out = os.path.join(CAMP, "audit", f"matrix-round-{a.round or int(time.time())}")
    json.dump(rec, open(out + ".json", "w"), indent=2)
    with open(out + ".md", "w") as fh:
        fh.write(f"# Matrix round audit {rec['ts']}\n\n")
        fh.write(f"- verdict: **{rec['verdict']}**\n- matrix: {done} done / {failed} failed / {running} running / {total}\n")
        fh.write(f"- artifact gaps: {len(gaps)}\n- leads: {rec['leads']} | findings: {rec['findings']} | escalations: {rec['escalations']}\n")
        fh.write(f"- vault graph: {graph}\n- loop monitor rc: {monitor}\n")
    print(f"audit {rec['verdict']}: {done}/{total} done, {failed} failed, {running} running, {len(gaps)} gap(s) -> {out}.json")
    return 0


def cmd_verify(a):
    """Audit every done cell against fresh_artifact(); writes the gaps as JSON."""
    d = load()
    gaps = []
    for sk in d.get("skills", []):
        for m, row in d["matrix"].get(sk, {}).items():
            if row.get("status") != "done":
                continue
            outdir = os.path.join(TESTDIR, slug(m), sk)
            if not fresh_artifact(outdir, row.get("started")):
                gaps.append(f"{sk} @ {m} (no fresh report.md>=200B or report.json)")
    data = {"done_cells_without_fresh_artifact": gaps, "count": len(gaps)}
    if a.out:
        json.dump(data, open(a.out, "w"), indent=2)
    print(f"artifact gaps: {len(gaps)}")
    return 0 if not gaps else 1


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def slug(m):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", m)


def migrate_legacy(d, verbose=False):
    """Normalise the legacy recon_rotate.py shape ({target,skills,models,done,...})
    into {matrix:{skill:{model:row}}}. Idempotent; keeps the old keys so nothing
    is lost, and every reader (status/verify/green) then sees one shape."""
    if not isinstance(d, dict) or "matrix" in d:
        return d
    if not any(k in d for k in ("done", "target", "skills", "models")):
        return d
    legacy_skills = d.get("skills") or []
    legacy_models = d.get("models") or []
    mat = {sk: {mm: {"status": "pending", "attempts": 0} for mm in legacy_models} for sk in legacy_skills}
    for key in d.get("done") or []:
        if "|" in str(key):
            sk, mm = str(key).split("|", 1)
            mat.setdefault(sk, {}).setdefault(mm, {"status": "pending", "attempts": 0})["status"] = "done"
    for key, val in (d.get("failed") or {}).items():
        if "|" in str(key):
            sk, mm = str(key).split("|", 1)
            row = mat.setdefault(sk, {}).setdefault(mm, {"status": "pending", "attempts": 0})
            row.update({"status": "failed", "reason": (val or {}).get("reason", "") if isinstance(val, dict) else str(val)})
    d["matrix"] = mat
    d.setdefault("skills", legacy_skills)
    d.setdefault("models", legacy_models)
    if verbose:
        print(f"migrated legacy matrix: {len(legacy_skills)} skills x {len(legacy_models)} models, "
              f"{len(d.get('done') or [])} done", file=sys.stderr)
    return d


def load():
    """Never returns {} for a corrupt existing file: an empty dict would let a
    later save wipe the whole matrix. Legacy shapes are normalised on read."""
    try:
        return migrate_legacy(json.load(open(MATRIX)))
    except FileNotFoundError:
        return {}
    except ValueError as exc:
        raise SystemExit(f"recon_matrix.json is corrupt ({exc}); refusing to continue and overwrite it")


_LOCK_DEPTH = 0
_LOCK_FH = None


class _Lock:
    """One lock for every writer (runner, TUI mark, supervisor, init).

    Reentrant inside one process: flock is per open file description, so a
    nested locked() on a second fd would deadlock against itself (observed
    2026-12-18 with supervisor holding the lock and save() re-locking).
    """

    def __enter__(self):
        global _LOCK_DEPTH, _LOCK_FH
        if _LOCK_DEPTH == 0:
            os.makedirs(os.path.dirname(MATRIX), exist_ok=True)
            _LOCK_FH = open(os.path.join(CAMP, "state", "recon_matrix.lock"), "w")
            fcntl.flock(_LOCK_FH, fcntl.LOCK_EX)
        _LOCK_DEPTH += 1
        return self

    def __exit__(self, *exc):
        global _LOCK_DEPTH, _LOCK_FH
        if _LOCK_DEPTH <= 0:
            return False  # already released manually: the with-exit is a no-op
        _LOCK_DEPTH -= 1
        if _LOCK_DEPTH == 0 and _LOCK_FH is not None:
            fcntl.flock(_LOCK_FH, fcntl.LOCK_UN)
            _LOCK_FH.close()
            _LOCK_FH = None


def locked():
    return _Lock()


def _save(d):
    """Write with a per-process tempfile; call only while holding locked()."""
    tmp = f"{MATRIX}.tmp.{os.getpid()}"
    with open(tmp, "w") as fh:
        json.dump(d, fh, indent=2, sort_keys=True)
        fh.write("\n")
    os.replace(tmp, MATRIX)


def save(d):
    with locked():
        _save(d)


def recon_skills():
    d = json.load(open(os.path.join(AIYZEN, "categories.json")))
    for c in d["categories"]:
        if c.get("id") == "recon":
            return [s for s in c["skills"] if s not in PINNED_SKIP]
    return []


def _rotation():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import model_rotation
    return model_rotation


def working_models():
    """Only lanes the free allowlist accepts (never a raw pool scan), with the
    same probe TTL and cooldown rules as the rotation."""
    R = _rotation()
    return sorted(R.working(R.load()))


def _runner_alive():
    try:
        pid = int(open(PIDFILE).read())
        os.kill(pid, 0)
        cmd = open(f"/proc/{pid}/cmdline", "rb").read().decode("utf-8", "replace")
        return "recon_matrix.py" in cmd and "run" in cmd
    except (OSError, ValueError):
        return False


def cmd_init(a):
    if _runner_alive() and not a.force:
        print("runner is alive; stop it first (or --force). init would reset live cells.", file=sys.stderr)
        return 2
    with locked():
        return _init_locked(a)


def _init_locked(a):
    d = load()
    migrate_legacy(d, verbose=True)
    skills = [s.strip() for s in a.skills.split(",")] if a.skills else recon_skills()
    models = [s.strip() for s in a.models.split(",")] if a.models else list(_rotation().TOP_FREE[:PRIMARY_MODELS])
    R = _rotation()
    refused = [m for m in models if not R.is_free(m)]
    if refused:
        if not a.allow_paid:
            print("refused non-free models (rule: free allowlist only): " + ", ".join(refused), file=sys.stderr)
        models = [m for m in models if R.is_free(m)]
    if not models or not skills:
        print("init refused: no allowed model (or skill) left; nothing was written", file=sys.stderr)
        return 2
    d.setdefault("matrix", {})
    # prune columns for models that are no longer in the allowlist, archiving
    # their rows first so the history is not lost
    arch = os.path.join(CAMP, "state", "recon_matrix_history.jsonl")
    pruned = 0
    for sk in list(d["matrix"]):
        for mm in list(d["matrix"][sk]):
            if mm not in models:
                row = dict(d["matrix"][sk].pop(mm))
                row.update({"skill": sk, "model": mm, "pruned": now()})
                with open(arch, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(row, sort_keys=True) + "\n")
                pruned += 1
    d["skills"], d["models"] = ordered(skills), models
    d["fallback"] = list(_rotation().TOP_FREE)  # the rotation order this matrix follows
    d["config"] = {"parallel": PARALLEL, "per_model": PER_MODEL, "timeout_s": TIMEOUT}
    d.setdefault("created", now())
    for s in skills:
        col = d["matrix"].setdefault(s, {})
        for m in models:
            row = col.setdefault(m, {"status": "pending", "attempts": 0})
            if row.get("status") == "running" and row.get("owner") not in ("tui", "run_skill") and not _runner_alive():
                row["status"] = "pending"  # stale from a killed runner
    _save(d)
    print(f"matrix: {len(skills)} skills x {len(models)} models = {len(skills)*len(models)} cells"
          + (f" (pruned {pruned} stale cell(s) to state/recon_matrix_history.jsonl)" if pruned else ""))
    print("models:", ", ".join(models))
    return 0


def coverage(d):
    rows = []
    for s in d.get("skills", []):
        col = d["matrix"].get(s, {})
        total = len(d["models"])
        done = sum(1 for m in d["models"] if col.get(m, {}).get("status") == "done")
        failed = sum(1 for m in d["models"] if col.get(m, {}).get("status") == "failed")
        running = sum(1 for m in d["models"] if col.get(m, {}).get("status") == "running")
        rows.append({"skill": s, "done": done, "failed": failed, "running": running,
                     "total": total, "green": done + failed == total and total > 0,
                     "full_green": done == total and total > 0, "x_x": f"{done + failed}/{total}"})
    return rows


def cmd_status(a):
    d = load()
    rows = coverage(d)
    if a.json:
        print(json.dumps({"target": TARGET, "rows": rows,
                          "totals": {k: sum(r[k] for r in rows) for k in ("done", "failed", "running", "total")}}, indent=2))
        return 0
    done = sum(r["done"] for r in rows); failed = sum(r["failed"] for r in rows)
    total = sum(r["total"] for r in rows); run = sum(r["running"] for r in rows)
    try:
        _R = _rotation()
        _pool = _R.load().get("models", {})
        working_n = sum(1 for m in d.get("models", []) if (_pool.get(m) or {}).get("status") == "working")
        live_n = len(working_models())
    except Exception:
        working_n = live_n = 0
    print(f"lanes: {working_n}/{len(d.get('models', []))} working in the pool, {live_n} with a fresh probe "
          f"(a stale probe is unknown, not dead; only the supervisor may close a lane, with a reason)")
    print(f"coverage {done + failed}/{total} cells terminal (done {done}, failed {failed}), running {run}")
    for r in rows:
        mark = "GREEN" if r["full_green"] else ("x" if r["green"] else " ")
        print(f"  [{mark}] {r['skill']:28s} {r['x_x']:>7s}  done={r['done']:<2d} failed={r['failed']:<2d}")
    return 0


def _probe_once(d):
    """Launch one rotation probe; the CHILD holds the lock, so the runner never
    blocks and two probes never overlap."""
    lock_path = os.path.join(CAMP, "00_memory", "loop", "probe.lock")
    os.makedirs(os.path.dirname(lock_path), exist_ok=True)
    subprocess.Popen(["flock", "-n", lock_path, sys.executable,
                      os.path.join(os.path.dirname(os.path.abspath(__file__)), "model_rotation.py"),
                      "probe", "--workers", "2", "--timeout", "150"],
                     cwd=CAMP, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)
    return True
def prompt_for(skill, model, round_dir):
    return f"""You are a recon worker on the AIYZEN campaign at {CAMP}.
1. Read {CAMP}/AGENTS.md, {CAMP}/00_memory/DOCTRINE.md and {CAMP}/01_working/recon-brief.md and obey them: RECON ONLY, 1 request/second per host, scope state/scope.json, disk-first.
POLICY FIRST: read the program's verbatim policy copy - the exact PDF/text the operator was given, never a summary ({CAMP}/02_scope/ plus {CAMP}/state/scope.json). List the program's reward anchors / paid categories and test those anchors and their assets FIRST. In ARTEX tasks the reward-anchor goals carry the marker [URGENT] - find them (GET /api/tasks/<ID>/goals) and pursue them urgently before everything else.
2. Load and execute the skill {AIYZEN}/skills/{skill}/SKILL.md for target {TARGET}.
3. EXPAND, do not restart: read any earlier reports for this skill under state/tests (round1 archive in 09_archives/recon-round1_tests, round2, round3, and state/tests/matrix/*/{skill}) and push every open thread one level deeper. Use the seed data on disk (state/live.txt, state/httpx.jsonl, urls/subs_all.txt, recon/ledger.tsv, state/tech.txt).
4. Write {round_dir}/report.md, {round_dir}/report.json and every raw response/download under {round_dir}/raw/ BEFORE finishing, then append leads to {round_dir}/leads.jsonl.
5. Where a surface is JS-only, needs a real browser session, or a login/form/redirect must be walked, use the browse MCP tools (real Brave browser) and record every tab you open. Where you send HTTP requests, route them through the Caido proxy (http://127.0.0.1:8081, e.g. curl -x http://127.0.0.1:8081) so the traffic keeps a proxy record, and mention it in the report.
6. Map the auth and IDOR surface explicitly: every login, token, cookie, session, object id, tenant id and role parameter you see gets a row (host, path, parameter, why it looks authorizable) even when you only prove existence.
7. Aggressive recon is expected: sweep siblings, mutate premises, record every negative with the exact request. Never drop a surface because a scope file or page calls it out of scope - collect it and note the association. Customer-facing and shared interfaces are in scope for existence mapping; when a test would touch real user data, prove with one record plus a count, redact it, and never bulk-extract. Do not run destructive actions or brute force auth, and never file or send anything.
Return a terse summary and the top leads with next_skill."""


def running_children(d, procs):
    n = {}
    for cell in procs.values():
        rm = cell.get("run_model") or cell["model"]
        n[rm] = n.get(rm, 0) + 1
    return n


def daemon_loop(d):
    os.makedirs(LOGDIR, exist_ok=True)
    os.makedirs(TESTDIR, exist_ok=True)
    run_lock = open(os.path.join(CAMP, "state", "recon_matrix.runner.lock"), "w")
    try:
        fcntl.flock(run_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        print("another matrix runner already holds the lock", flush=True)
        return 1
    with open(PIDFILE, "w") as fh:
        fh.write(str(os.getpid()))
    procs = {}
    pending_feed = False
    _code_mtime = os.path.getmtime(os.path.abspath(__file__))
    draining = False
    try:
        while True:
            _now_mtime = os.path.getmtime(os.path.abspath(__file__))
            if _now_mtime != _code_mtime:
                if not draining:
                    print("runner code changed on disk: draining live workers, no new launches", flush=True)
                draining = True
                _code_mtime = _now_mtime
            if draining and not procs:
                print("drained: re-exec into the new runner code", flush=True)
                os.execv(sys.executable, [sys.executable, os.path.abspath(__file__), "run", "--foreground"])
            if pending_feed:
                # outside the matrix lock: a slow hub feed must not starve marks
                pending_feed = False
                try:
                    subprocess.run([sys.executable, os.path.join(AIYZEN, "scripts", "skill_sync.py"),
                                    "--target", TARGET], capture_output=True, timeout=300)
                    subprocess.run([os.path.expanduser("~/.local/bin/aiyzen-hub"), "feed", TARGET],
                                   capture_output=True, timeout=900)
                except (OSError, subprocess.TimeoutExpired) as exc:
                    print(f"deferred hub feed: {exc}", flush=True)
            with locked() as lk:
                d = load()
                paused = any(os.path.exists(os.path.join(CAMP, "state", f)) for f in ("PAUSE_TESTING", "PAUSE_MATRIX"))
                pending = []
                live = set(working_models())
                _prio = d.get("priority") or {}
                for s in sorted(d.get("skills", []), key=lambda x: (_prio.get(x, 10 ** 6), d["skills"].index(x))):
                    for m in d.get("models", []):
                        if _run_model(m, live, d.get("fallback") or []) is None:
                            continue  # no lane (own or fallback) can run this cell right now
                        row = d["matrix"].get(s, {}).get(m, {})
                        stt = row.get("status")
                        if (s, m) in procs:
                            continue
                        if stt == "pending":
                            pending.append((s, m))
                        elif stt == "running" and row.get("owner") != "tui":
                            # only a stale row from a dead runner is retried, never a
                            # live TUI subagent's row
                            try:
                                age = (datetime.now(timezone.utc) - datetime.fromisoformat(row.get("started", ""))).total_seconds()
                            except Exception:
                                age = 10**9
                            if age > 7200:
                                row["status"] = "pending"
                                row["reason"] = "recovered: stale running row"
                                pending.append((s, m))
                _save(d)
                if paused and not procs:
                    print(f"PAUSED: PAUSE_TESTING/PAUSE_MATRIX present ({now()})", flush=True)
                    lk.__exit__(None, None, None)
                    time.sleep(30)
                    continue
                free_gb = shutil.disk_usage(CAMP).free // (1024 ** 3)
                if free_gb < 5:
                    print(f"DISK GUARD: {free_gb}G free, not launching", flush=True)
                    lk.__exit__(None, None, None)
                    time.sleep(60)
                    continue
                counts = running_children(d, procs)
                while (not paused) and (not draining) and pending and len(procs) < PARALLEL:
                    s, m = pending.pop(0)
                    _rm = _run_model(m, live, d.get("fallback") or [], counts)
                    if not _rm:
                        continue  # no live lane at all: the cell waits
                    if counts.get(_rm, 0) >= PER_MODEL:
                        pending.append((s, m))
                        def _at_cap(cell):
                            r = _run_model(cell[1], live, d.get("fallback") or [], counts)
                            return (not r) or counts.get(r, 0) >= PER_MODEL
                        if all(_at_cap(x) for x in pending):
                            break
                        continue
                    outdir = os.path.join(TESTDIR, slug(m), s)
                    os.makedirs(os.path.join(outdir, "raw"), exist_ok=True)
                    log = os.path.join(LOGDIR, f"{s}__{slug(m)}.log")
                    cmd = [_rotation().opencode_bin(), "run", "--standalone", "--agent", "build", "--model", _rm, "--auto",
                           "--title", f"matrix {s} @ {m}", prompt_for(s, m, outdir)]
                    fh = open(log, "a")
                    fh.write(f"=== {now()} skill={s} model={m} ===\n")
                    fh.flush()
                    try:
                        p = subprocess.Popen(cmd, cwd=CAMP, stdout=fh, stderr=subprocess.STDOUT,
                                             start_new_session=True,
                                             env=dict(os.environ, AIYZEN_NO_FALLBACK="1"))
                    except OSError as exc:
                        fh.close()
                        row = d["matrix"][s][m]
                        row.update({"status": "failed", "ended": now(),
                                    "reason": f"launch failed: {exc}"})
                        _save(d)
                        print(f"LAUNCH-FAIL {s} @ {m}: {exc}", flush=True)
                        continue
                    procs[(s, m)] = {"proc": p, "model": m, "run_model": _rm, "started": time.time(), "log": log, "fh": fh}
                    counts[_rm] = counts.get(_rm, 0) + 1
                    row = d["matrix"][s][m]
                    row.update({"status": "running", "attempts": row.get("attempts", 0) + 1,
                                "started": now(), "owner": "runner", "pid": p.pid,
                                **({"ran_on": _rm} if _rm != m else {}),
                                "log": os.path.relpath(log, CAMP)})
                    _save(d)
                    print(f"LAUNCH {s} @ {m} pid={p.pid}", flush=True)
                if not procs:
                    unfinished = sum(1 for s2 in d.get("skills", []) for m2 in d.get("models", [])
                                     if d["matrix"].get(s2, {}).get(m2, {}).get("status") == "pending")
                    if not pending and unfinished:
                        # the live pool is empty (TTL expired, cooldowns) but work remains:
                        # refresh the pool once instead of lying "complete"
                        print(f"WAIT: {unfinished} cell(s) pending but no live model; probing", flush=True)
                        _probe_once(d)
                        lk.__exit__(None, None, None)
                        time.sleep(60)
                        continue
                    if not pending:
                        print("MATRIX COMPLETE", flush=True)
                        lk.__exit__(None, None, None)
                        break
                    lk.__exit__(None, None, None)
                    time.sleep(5)
                    continue
                lk.__exit__(None, None, None)
                time.sleep(5)
                lk = locked(); lk.__enter__()
                for key in list(procs):
                    c = procs[key]
                    p = c["proc"]
                    rc = p.poll()
                    timed_out = False
                    if rc is None and time.time() - c["started"] > TIMEOUT:
                        try:
                            os.killpg(p.pid, signal.SIGKILL)
                        except OSError:
                            p.kill()
                        timed_out = True
                        rc = -9
                    if rc is None:
                        continue
                    c["fh"].close()
                    s, m = key
                    d = load()
                    row = d["matrix"][s][m]
                    reason = ""
                    if timed_out:
                        reason = f"timeout after {TIMEOUT}s (process group killed)"
                    elif rc != 0:
                        try:
                            tail = " ".join(open(c["log"], errors="replace").read().splitlines()[-8:])
                        except OSError:
                            tail = ""
                        reason = f"rc={rc} {tail[-220:]}"
                    outdir = os.path.join(TESTDIR, slug(m), s)
                    artifact = fresh_artifact(outdir, row.get("started"))
                    ok = rc == 0 and artifact
                    if rc == 0 and not artifact:
                        reason = "exit 0 but no report artifact (report.md/report.json)"
                    # a trailing tool request the harness cannot answer is not a
                    # failed recon: the report exists and the work is on disk
                    benign = re.search(r"Cancelled a request for input", reason or "", re.I)
                    if rc != 0 and artifact and benign:
                        ok = True
                        reason = (reason + " [benign: unused tool request after a complete report]")[:400]
                    row.update({"status": "done" if ok else "failed", "rc": rc,
                                "ended": now(), "reason": reason,
                                "duration_s": int(time.time() - c["started"])})
                    # a cell that started before the corpus epoch is stale even if it succeeded
                    try:
                        _ep = json.load(open(EPOCH))
                        _started = str(row.get("started") or "")
                        _cut = max([t for t in (_ep.get("tools_ts", ""),
                                               (_ep.get("skill_ts") or {}).get(s, ""),
                                               _ep.get("ts", "")) if t] or [""])
                        if ok and _cut and _started < _cut:
                            row.update({"status": "pending", "superseded": row.get("ended"),
                                        "reason": "superseded: this skill or the tools changed after it started"})
                    except (OSError, ValueError):
                        pass
                    _save(d)
                    print(f"LAND {s} @ {m} rc={rc} ({row['status']}) {reason[:120]}", flush=True)
                    # next-owner dispatch: the skills this cell named as owners
                    # jump the queue so the follow-up runs next, not hours later
                    try:
                        lp = os.path.join(TESTDIR, slug(m), s, "leads.jsonl")
                        asked = set()
                        for ln in open(lp, errors="replace"):
                            try:
                                r = json.loads(ln)
                            except ValueError:
                                continue
                            ns = r.get("next_skill") or r.get("owner")
                            if isinstance(ns, str) and ns:
                                asked.add(ns)
                        recon_nxt = {x for x in asked if x in d.get("skills", [])}
                        deferred = sorted(asked - recon_nxt)
                        if not recon_nxt:
                            fb = _recon_fallback(d, s, m)
                            if fb:
                                recon_nxt = {fb}
                        if recon_nxt or deferred:
                            prio = d.setdefault("priority", {})
                            floor = min([v for v in prio.values()] or [0]) - 1
                            for ns in sorted(recon_nxt):
                                if prio.get(ns, 10 ** 6) > floor:
                                    prio[ns] = floor
                            _save(d)
                            with open(os.path.join(CAMP, "state", "handoff_queue.jsonl"), "a") as hq:
                                hq.write(json.dumps({"from": s, "model": m, "requested": sorted(asked),
                                                     "dispatched": sorted(recon_nxt),
                                                     "deferred_to_artex": deferred,
                                                     "ts": now()}) + "\n")
                            print(f"CHAIN {s} @ {m} -> {', '.join(sorted(recon_nxt)) or 'none'}"
                                  + (f" (deferred to ARTEX: {', '.join(deferred)})" if deferred else ""), flush=True)
                    except OSError:
                        pass
                    del procs[key]
                    # every 5 landings: sync the hub so nothing stays only in chat
                    landed = sum(1 for s2 in d["matrix"] for m2 in d["matrix"][s2]
                                 if d["matrix"][s2][m2].get("status") in ("done", "failed"))
                    if landed % 5 == 0:
                        pending_feed = True
                lk.__exit__(None, None, None)
    finally:
        if procs:
            with locked():
                d = load()
                for (s2, m2), c in procs.items():
                    try:
                        row = d["matrix"][s2][m2]
                        row.update({"status": "failed", "ended": now(),
                                    "reason": "runner stopped while this cell was running"})
                    except KeyError:
                        pass
                    try:
                        os.killpg(c["proc"].pid, signal.SIGKILL)
                    except OSError:
                        pass
                    try:
                        c["fh"].close()
                    except Exception:
                        pass
                _save(d)
        try:
            os.unlink(PIDFILE)
        except OSError:
            pass
        fcntl.flock(run_lock, fcntl.LOCK_UN); run_lock.close()


def cmd_run(a):
    d = load()
    if not d.get("skills"):
        print("run init first", file=sys.stderr)
        return 2
    if a.foreground:
        daemon_loop(d)
        return 0
    if _runner_alive():
        print(f"runner already alive pid={open(PIDFILE).read().strip()}")
        return 0
    log = os.path.join(LOGDIR, "runner.log")
    os.makedirs(LOGDIR, exist_ok=True)
    fh = open(log, "a")
    p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "run", "--foreground"],
                         cwd=CAMP, stdout=fh, stderr=subprocess.STDOUT, start_new_session=True)
    print(f"runner started pid={p.pid} log={log}")
    return 0


def cmd_ensure(a):
    d = load()
    if not d.get("skills"):
        return 0
    pending = any(d["matrix"][s][m]["status"] in ("pending", "running")
                  for s in d["skills"] for m in d["models"])
    if not pending:
        return 0
    if _runner_alive():
        return 0
    return cmd_run(argparse.Namespace(foreground=False))


BASELINE = os.path.join(CAMP, "state", "recon_matrix_baseline.json")
# The recon evidence surface the matrix is meant to expand. Engine runtime
# (hub DBs, feeder pids, logs, vault mirrors) is excluded so the diff shows
# recon output, not background noise.
SURFACE = ["state/tests", "urls", "recon", "osint", "identity", "deob", "disclosure",
           "mine", "findings", "evidence", "audit", "state/specs"]
SURFACE_FILES = ["state/leads.jsonl", "state/findings.jsonl", "state/asset_graph.json",
                 "state/rank.tsv", "state/tech.txt", "state/live.txt", "state/httpx.jsonl"]


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _surface_files():
    out = {}
    for rel in SURFACE:
        root = os.path.join(CAMP, rel)
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [x for x in dirnames if not os.path.islink(os.path.join(dirpath, x))]
            for fn in filenames:
                fp = os.path.join(dirpath, fn)
                if os.path.islink(fp) or not os.path.isfile(fp):
                    continue
                out[os.path.relpath(fp, CAMP)] = fp
    for rel in SURFACE_FILES:
        fp = os.path.join(CAMP, rel)
        if os.path.isfile(fp) and not os.path.islink(fp):
            out[rel] = fp
    return out


def _manifest():
    files = _surface_files()
    rows = {rel: {"sha256": _sha(fp), "bytes": os.path.getsize(fp)} for rel, fp in sorted(files.items())}
    root = hashlib.sha256("".join(f"{k}:{v['sha256']}\n" for k, v in sorted(rows.items())).encode()).hexdigest()
    return {"taken": now(), "root_sha256": root, "files": len(rows), "bytes": sum(v["bytes"] for v in rows.values()), "manifest": rows}


def cmd_baseline(a):
    data = _manifest()
    with open(BASELINE, "w") as fh:
        json.dump(data, fh, indent=2, sort_keys=True)
    print(f"baseline: files={data['files']} bytes={data['bytes']} root={data['root_sha256'][:16]}... -> {BASELINE}")
    return 0


def cmd_diff(a):
    try:
        base = json.load(open(BASELINE))
    except (OSError, ValueError):
        print("no baseline yet; run: recon_matrix.py baseline", file=sys.stderr)
        return 2
    cur = _manifest()
    b, c = base["manifest"], cur["manifest"]
    added = sorted(set(c) - set(b))
    removed = sorted(set(b) - set(c))
    changed = sorted(k for k in set(b) & set(c) if b[k]["sha256"] != c[k]["sha256"])
    out = {"baseline_root": base["root_sha256"], "current_root": cur["root_sha256"],
           "added": len(added), "changed": len(changed), "removed": len(removed),
           "added_bytes": sum(c[k]["bytes"] for k in added),
           "added_files": added, "changed_files": changed, "removed_files": removed}
    if a.json:
        print(json.dumps(out, indent=2))
    else:
        print(f"baseline root {base['root_sha256'][:16]}...  current root {cur['root_sha256'][:16]}...")
        print(f"added={out['added']} (+{out['added_bytes']} bytes)  changed={out['changed']}  removed={out['removed']}")
        for k in added[: a.limit]:
            print(f"  + {k}")
        if len(added) > a.limit:
            print(f"  ... {len(added)-a.limit} more (use --limit or --json)")
        for k in changed[:10]:
            print(f"  ~ {k}")
        for k in removed[:10]:
            print(f"  - {k}")
    return 0


def cmd_reorder(a):
    with locked():
        d = load()
        before = list(d.get("skills", []))
        d["skills"] = ordered(before)
        _save(d)
    print("order:", ", ".join(d["skills"][:8]), "...")
    print("changed:", before != d["skills"])
    return 0


EPOCH = os.path.join(CAMP, "state", "recon_epoch.json")


def _fingerprint():
    """What a recon cell's result depends on: per-skill mtimes plus the tool set.
    Returns (tools_hash, {skill: mtime})."""
    import glob
    h = hashlib.sha256()
    per_skill = {}
    skills = os.path.join(os.path.expanduser(os.environ.get("AIYZEN_HOME", "~/.aiyzen")), "skills")
    for name in sorted(os.listdir(skills)) if os.path.isdir(skills) else []:
        f = os.path.join(skills, name, "SKILL.md")
        if os.path.isfile(f):
            per_skill[name] = int(os.path.getmtime(f))
    for d in ("~/.local/bin", "~/go/bin", "/usr/bin"):
        for t in sorted(glob.glob(os.path.join(os.path.expanduser(d), "*"))):
            if os.path.basename(t) in ("dnsx", "subfinder", "httpx", "jsluice", "getJS", "waymore", "alterx",
                                      "puredns", "bbot", "anew", "interactsh-client", "sourcemapper",
                                      "apkleaks", "gotator", "certstream", "maigret", "holehe"):
                h.update(f"{os.path.basename(t)}:{int(os.path.getmtime(t))}\n".encode())
    for f in ("01_working/loop/source_fetch.py", "01_working/loop/estate_map.py"):
        fp = os.path.join(CAMP, f)
        if os.path.isfile(fp):
            h.update(f"{f}:{int(os.path.getmtime(fp))}\n".encode())
    return h.hexdigest(), per_skill


def cmd_epoch(a):
    """Record the corpus epoch. --auto revalidates when the fingerprint changed."""
    cur, per_skill = _fingerprint()
    try:
        old = json.load(open(EPOCH))
    except (OSError, ValueError):
        old = {}
    old_skills = old.get("skills") or {}
    changed_skills = {k for k, v in per_skill.items() if old_skills.get(k) != v}
    tools_changed = old.get("fingerprint") != cur
    if a.auto and not changed_skills and not tools_changed:
        print("epoch unchanged")
        return 0
    if not a.auto and old.get("fingerprint") == cur and not a.force:
        print(f"epoch unchanged ({cur[:12]})")
        return 0
    ts = now()
    skill_ts = dict(old.get("skill_ts") or {})
    for sk in changed_skills:
        skill_ts[sk] = ts
    tools_ts = ts if tools_changed else old.get("tools_ts", "")
    with locked():
        d = load()
        n = 0
        for sk in d.get("skills", []):
            if not a.force and sk not in changed_skills and not tools_changed:
                continue  # neither this skill nor the tools changed: result stays valid
            for m, row in d["matrix"].get(sk, {}).items():
                if row.get("status") == "done" and str(row.get("ended") or "") < ts:
                    row.update({"status": "pending", "superseded": row.get("ended"),
                                "reason": f"superseded: {sk} or the tools changed after this run"})
                    n += 1
        _save(d)
    json.dump({"fingerprint": cur, "skills": per_skill, "skill_ts": skill_ts,
               "tools_ts": tools_ts, "ts": ts, "revalidated": n}, open(EPOCH, "w"), indent=2)
    print(f"epoch {cur[:12]} at {ts}: {len(changed_skills)} skill(s) changed, {n} done cell(s) reset")
    return 0


def cmd_mark(a):
    with locked():
        d = load()
        row = d["matrix"].get(a.skill, {}).get(a.model)
        if not row:
            print(f"no cell {a.skill} @ {a.model}", file=sys.stderr)
            return 2
        if a.status == "running":
            row["attempts"] = int(row.get("attempts", 0)) + 1
            row["started"] = now()
            if a.owner:
                row["owner"] = a.owner
        else:
            row["ended"] = now()
            if a.rc is not None:
                row["rc"] = a.rc
        row.update({"status": a.status, "reason": a.reason or ""})
        _save(d)
    print(f"marked {a.skill} @ {a.model} -> {a.status}")
    return 0


def cmd_recover(a):
    with locked():
        return _recover(a)


def _recover(a):
    """After a crash or a closed session: put stuck 'running' cells back to pending.
    Only run this when no TUI subagent for those cells is alive, or it duplicates work."""
    d = load()
    n = 0
    for s in d.get("skills", []):
        for m, row in d["matrix"][s].items():
            if row.get("status") == "running" and (not a.skill or s == a.skill) \
                    and (a.force or row.get("owner") not in ("tui", "run_skill")):
                row.update({"status": "pending", "reason": "recovered from a stale running row"})
                n += 1
    save(d)
    print(f"recovered {n} stuck running cell(s) back to pending")
    return 0


def cmd_reset(a):
    d = load()
    n = 0
    for m, row in d["matrix"].get(a.skill, {}).items():
        if a.model and m != a.model:
            continue
        if row.get("status") == "failed":
            row["status"] = "pending"; n += 1
    save(d)
    print(f"reset {n} failed cell(s) of {a.skill}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init"); p.add_argument("--skills"); p.add_argument("--models")
    p.add_argument("--allow-paid", action="store_true", help="diagnostics only: accept non-allowlisted ids")
    p.add_argument("--force", action="store_true", help="init even while a runner is alive")
    p.set_defaults(fn=cmd_init)
    p = sub.add_parser("status"); p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_status)
    p = sub.add_parser("run"); p.add_argument("--foreground", action="store_true"); p.set_defaults(fn=cmd_run)
    p = sub.add_parser("ensure"); p.set_defaults(fn=cmd_ensure)
    p = sub.add_parser("reset"); p.add_argument("--skill", required=True); p.add_argument("--model"); p.set_defaults(fn=cmd_reset)
    p = sub.add_parser("baseline"); p.set_defaults(fn=cmd_baseline)
    p = sub.add_parser("diff"); p.add_argument("--json", action="store_true"); p.add_argument("--limit", type=int, default=30); p.set_defaults(fn=cmd_diff)
    p = sub.add_parser("audit"); p.add_argument("--round", type=int); p.set_defaults(fn=cmd_audit)
    p = sub.add_parser("verify"); p.add_argument("--out"); p.set_defaults(fn=cmd_verify)
    p = sub.add_parser("epoch"); p.add_argument("--auto", action="store_true"); p.add_argument("--force", action="store_true"); p.set_defaults(fn=cmd_epoch)
    p = sub.add_parser("reorder"); p.set_defaults(fn=cmd_reorder)
    p = sub.add_parser("recover"); p.add_argument("--skill"); p.add_argument("--force", action="store_true")
    p.set_defaults(fn=cmd_recover)
    p = sub.add_parser("mark"); p.add_argument("--skill", required=True); p.add_argument("--model", required=True)
    p.add_argument("--status", required=True, choices=["pending", "running", "done", "failed"])
    p.add_argument("--reason", default=""); p.add_argument("--rc", type=int)
    p.add_argument("--owner", default="", help="tui | run_skill | runner (set on running marks)")
    p.set_defaults(fn=cmd_mark)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())

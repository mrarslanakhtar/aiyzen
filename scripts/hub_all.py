#!/usr/bin/env python3
"""hub_all.py - synchronized hub feed for one campaign.

Steps: feeder ensure -> obsidian -> lead graph -> ai map/merge -> hub app -> hackmap
-> brain DB (feeder --once) -> neo4j ingest/paths (assets) -> silverbullet -> obsidian resync.
Idempotent; flock-guarded; safe with or without docker.
"""
import argparse
import os
import subprocess
import sys
import time
import fcntl

S = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, S)
import skill_sync as ss  # discover()


FAILED = []


def run(script, args):
    r = subprocess.run([sys.executable, os.path.join(S, script)] + args,
                       capture_output=True, text=True)
    out = (r.stdout + r.stderr).strip().splitlines()
    return r.returncode, (out[-3:] if out else [""])


def neo4j_container():
    name = os.environ.get("NEO4J_CONTAINER")
    if name:
        return name
    envf = os.path.join(os.path.dirname(S), "apps", "aiyzen-hub", ".env")
    try:
        for ln in open(envf, encoding="utf-8"):
            if ln.strip().startswith("NEO4J_CONTAINER="):
                return ln.split("=", 1)[1].strip()
    except OSError:
        pass
    return "aiyzen-neo4j"


def ensure_neo4j():
    try:
        subprocess.run(["docker", "start", neo4j_container()], capture_output=True)
        for _ in range(20):
            r = subprocess.run(["bash", "-c", "(echo > /dev/tcp/127.0.0.1/7687) 2>/dev/null"], capture_output=True)
            if r.returncode == 0:
                return True
            time.sleep(1)
    except FileNotFoundError:
        return False
    return False


def sync_campaign(target, camp, vault):
    print(f"[{target}]")
    global FAILED
    FAILED = []
    camp_base = camp.get("base") or os.path.join(os.path.expanduser("~"), "recon")
    run("hub_feeder.py", ["--target", target, "--base", camp_base, "--ensure"])
    try:
        subprocess.run(["docker", "start", "silverbullet"], capture_output=True)
    except FileNotFoundError:
        print("  silverbullet: docker not found (skipped)")
    except Exception as e:
        print(f"  silverbullet start warn: {e}")
    for name, script, extra in [
        ("obsidian", "skill_sync.py", ["--target", target, "--vault", vault, "--base", camp_base]),
        ("asset-graph", "asset_graph.py", ["--target", target, "--base", camp_base]),
        ("rot-ingest", "recon_rotate.py", ["--target", target, "--base", camp_base, "ingest"]),
        ("lead-graph", "hub_leads.py", ["--target", target, "--force", "--graph", "--base", camp_base]),
        ("hub-app", "hub_graph_app.py", ["--target", target, "--base", camp_base]),
        ("hackmap", "hackmap_export.py", ["--target", target, "--base", camp_base]),
        ("brain-db", "hub_feeder.py", ["--target", target, "--base", camp_base, "--once"]),
        ("trilium", "trilium_sync.py", ["--target", target, "--base", camp_base]),
        ("silverbullet", "silverbullet_sync.py", ["--target", target, "--base", camp_base]),
    ]:
        rc, last = run(script, extra)
        if name in ("siyuan", "trilium") and rc != 0:
            print(f"  {name}: skip (app not installed/running)")
        else:
            print(f"  {name}: rc={rc} " + " / ".join(x.strip()[:120] for x in last if x.strip())[:240])
            if rc != 0 and name != "trilium":
                FAILED.append(name)
    if "--neo4j" in sys.argv and ensure_neo4j():
        for name, script, extra in [("neo4j-ingest", "neo4j_ingest.py", ["--assets"]),
                                    ("neo4j-paths", "neo4j_paths.py", [])]:
            rc, last = run(script, ["--target", target, "--base", camp_base] + extra)
            print(f"  {name}: rc={rc} " + " / ".join(x.strip()[:120] for x in last if x.strip())[:240])
    else:
        print("  neo4j: skipped (pass --neo4j to ingest the server graph)")
    rc, _ = run("skill_sync.py", ["--target", target, "--vault", vault, "--base", camp_base])
    print(f"  obsidian-resync: rc={rc}")
    if rc != 0:
        FAILED.append("obsidian-resync")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target")
    ap.add_argument("--auto", action="store_true")
    ap.add_argument("--every", type=int, default=5)
    a = ap.parse_args()
    camps = ss.discover()
    if a.target:
        if a.target not in camps:
            print(f"no campaign/vault for {a.target}", file=sys.stderr)
            return 2
        camps = {a.target: camps[a.target]}
    elif a.auto:
        # feeds run every call; the plugin applies its own 10-minute throttle
        camps = dict(camps)
    any_failed = False
    all_fail = False
    for t, c in camps.items():
        _lockp = f"/tmp/aiyzen-hub-{os.getuid()}-{t}.lock"
        if os.path.islink(_lockp):
            os.remove(_lockp)
        lk = open(os.open(_lockp, os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW | os.O_WRONLY, 0o600), "a")
        try:
            fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(f"[{t}] feed already running (lock held) - skip concurrent feed")
            continue
        camp_failed = []
        all_fail = False
        try:
            sync_campaign(t, c, c["vault"])
            camp_failed = list(FAILED)
        except Exception as _e:
            camp_failed = [f"sync error: {_e}"]
            print(f"  [{t}] sync error: {_e}")
            all_fail = True
        finally:
            fcntl.flock(lk, fcntl.LOCK_UN); lk.close()
            try:
                if camp_failed:
                    open(os.path.join(c["campaign"], "state", "hub_all_failures.log"), "a").write(
                        f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} failed: {', '.join(camp_failed)}\n")
                else:
                    open(os.path.join(c["campaign"], "state", ".hub_all_stamp"), "w").write(
                        time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
            except OSError:
                pass
        if camp_failed:
            any_failed = True
            print(f"  [{t}] failed: {', '.join(camp_failed)}")
    if not camps:
        return 0
    if all_fail:
        return 1
    # rc reflects ANY campaign failure, not just the last one
    return 1 if any_failed else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""hub_all.py - synchronize ALL hub backends in one call.

Every skill handoff and the 5-round loop call this so Obsidian, the custom hub app,
HackMap and Neo4j are all updated together, never drifting apart.

Backends, in order:
  1. Obsidian vault mirror            (skill_sync)
  2. lead graph + Leads Hub + clusters (hub_leads --graph)
  3. custom browser hub app           (hub_graph_app -> lead_hub.html)
  4. HackMap offensive workspace      (hackmap_export)
  5. Neo4j ingest + attack paths      (neo4j_ingest / neo4j_paths; docker auto-start)
  6. Obsidian re-sync so lead nodes are mirrored

    python3 hub_all.py --target kraken
    python3 hub_all.py --auto            # every discovered campaign, only when due(5)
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


def run(script, args):
    r = subprocess.run([sys.executable, os.path.join(S, script)] + args,
                       capture_output=True, text=True)
    return r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1:] or [""]


def ensure_neo4j():
    try:
        subprocess.run(["docker", "start", "kraken-neo4j"], capture_output=True)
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
    run("hub_feeder.py", ["--target", target, "--base", camp["base"], "--ensure"])
    try:
        subprocess.run(["docker", "start", "silverbullet"], capture_output=True)
    except FileNotFoundError:
        print("  silverbullet: docker not found (skipped)")
    except Exception as e:
        print(f"  silverbullet start warn: {e}")
    for name, script, extra in [
        ("obsidian", "skill_sync.py", ["--target", target, "--vault", vault, "--base", camp["base"]]),
        ("lead-graph", "hub_leads.py", ["--target", target, "--force", "--graph"]),
        ("ai-map-a", "ai_mapper.py", ["--target", target, "--out", "state/lead_map_A.json", "--n", "40"]),
        ("ai-map-b", "ai_mapper.py", ["--target", target, "--provider", "crowllm",
                                      "--model", "nemotron-3-ultra-550b-a55b-uncensored:free",
                                      "--out", "state/lead_map_B.json", "--n", "40"]),
        ("ai-merge", "leads_mapper.py", ["--target", target, "--merge", "state/lead_map_A.json", "state/lead_map_B.json"]),
        ("lead-graph2", "hub_leads.py", ["--target", target, "--force", "--graph"]),
        ("hub-app", "hub_graph_app.py", ["--target", target]),
        ("hackmap", "hackmap_export.py", ["--target", target]),
        ("brain-db", "hub_feeder.py", ["--target", target, "--once"]),
        ("trilium", "trilium_sync.py", ["--target", target]),
        ("silverbullet", "silverbullet_sync.py", ["--target", target]),
    ]:
        rc, last = run(script, extra)
        if name in ("siyuan", "trilium") and rc != 0:
            print(f"  {name}: skip (app not installed/running)")
        else:
            print(f"  {name}: rc={rc} {last[0][:80]}")
    if ensure_neo4j():
        for name, script, extra in [("neo4j-ingest", "neo4j_ingest.py", ["--assets"]),
                                    ("neo4j-paths", "neo4j_paths.py", [])]:
            rc, last = run(script, ["--target", target] + extra)
            print(f"  {name}: rc={rc} {last[0][:80]}")
    else:
        print("  neo4j: skipped (docker/bolt down)")
    rc, _ = run("skill_sync.py", ["--target", target, "--vault", vault, "--base", camp["base"]])
    print(f"  obsidian-resync: rc={rc}")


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
        due = []
        for t, c in camps.items():
            rp = os.path.join(c["campaign"], "state", "rounds.json")
            try:
                import json
                n = int(json.load(open(rp)).get("rounds", 0))
            except Exception:
                n = 0
            if n % a.every == 0:
                due.append(t)
        camps = {t: camps[t] for t in due}
    for t, c in camps.items():
        lk = open(f"/tmp/aiyzen-hub-{t}.lock", "w")
        try:
            fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(f"[{t}] feed already running (lock held) - skip concurrent feed")
            continue
        try:
            sync_campaign(t, c, c["vault"])
        finally:
            fcntl.flock(lk, fcntl.LOCK_UN); lk.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())

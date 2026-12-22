#!/usr/bin/env python3
"""matrix_progress.py - MONITOR TICK for a campaign matrix run (read-only).

Prints the operator format (fixed presentation - do not restyle):

    MONITOR TICK (HH:MM):
    1. MATRIX: <done+failed>/<total> terminal (<done> done, <failed> failed-with-reason),
       <running> running, <workers> workers (<cap>). Lanes <working>/<total> primary
       working, <fresh> fresh probes. Sirf <pending> cells baqi.
    2. COMPARISON TABLE (checkpoint <sha16>, <cp time> -> now <HH:MM>):
       | Metric | Before | Now | Delta |
       ...
    Removed: <n> (nothing lost | vault files decreased - investigate)
    <verdict>

Usage: python3 matrix_progress.py [--campaign DIR] [--checkpoint FILE]
                                  [--hub-target NAME] [--no-brain]
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

HUB_STORE_CANDIDATES = (os.path.join(os.path.dirname(os.path.abspath(__file__)), "hub_store.py"),
                        os.path.expanduser("~/.aiyzen/scripts/hub_store.py"),
                        os.path.expanduser("~/arsenal-skills/scripts/hub_store.py"))


def sha16(p):
    try:
        return hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]
    except OSError:
        return "-"


def line_count(p):
    try:
        return sum(1 for _ in open(p, errors="ignore"))
    except OSError:
        return 0


def dir_files(p):
    return sum(len(fs) for _, _, fs in os.walk(p)) if os.path.isdir(p) else 0


def dir_size(p):
    n = 0
    for r, _, fs in os.walk(p):
        for f in fs:
            try:
                n += os.path.getsize(os.path.join(r, f))
            except OSError:
                pass
    return n


def fmt_n(n):
    return f"{n:,}"


def b(x):
    """bold a value for rendered markdown output"""
    x = str(x)
    return f"**{x}**" if x and x != "-" else x


def delta(before, now):
    if before is None:
        return "-"
    d = now - before
    return ("+" if d > 0 else "") + fmt_n(d)


def state_dir(campaign):
    cands = [os.path.join(campaign, s) for s in ("state", "01_recon/state", "07_state")]
    cands = [d for d in cands if os.path.isdir(d)]
    for marker in ("recon_matrix.json", "model_pool.json"):
        have = [d for d in cands if os.path.isfile(os.path.join(d, marker))]
        if have:
            return max(have, key=lambda d: os.path.getmtime(os.path.join(d, marker)))
    return os.path.join(campaign, "state")


def vault_dir(campaign, target):
    for v in (os.path.join(campaign, "03_vaults", target + "_obsidian_vault"),
              os.path.join(campaign, target + "_obsidian_vault"),
              os.path.join(campaign, "vault")):
        if os.path.isdir(v):
            return v
    return os.path.join(campaign, "03_vaults", target + "_obsidian_vault")


def newest_checkpoint(sdir):
    try:
        names = sorted((n for n in os.listdir(sdir) if n.startswith("CHECKPOINT") and n.endswith(".json")),
                       key=lambda n: os.path.getmtime(os.path.join(sdir, n)), reverse=True)
    except OSError:
        return None
    return os.path.join(sdir, names[0]) if names else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=os.environ.get("AIYZEN_CAMPAIGN") or os.getcwd())
    ap.add_argument("--checkpoint", default="")
    ap.add_argument("--hub-target", default="")
    ap.add_argument("--no-brain", action="store_true", help="skip the hub_store stats call (tests)")
    a = ap.parse_args()
    C = os.path.abspath(os.path.expanduser(a.campaign))
    T = a.hub_target or os.path.basename(C)
    S = state_dir(C)
    V = vault_dir(C, T)

    cp, cp_ts = {}, "-"
    cpp = a.checkpoint or newest_checkpoint(S)
    if cpp and os.path.isfile(cpp):
        try:
            c = json.load(open(cpp))
            cp = c.get("state_files", {})
            cp_ts = (c.get("ts") or "-")
        except (OSError, ValueError):
            pass

    # ---- MATRIX ----
    done = failed = running = pending = 0
    m_sha, cp_m_sha = "-", ((cp.get("recon_matrix.json") or {}).get("sha256") or "-")[:16]
    total = 210
    try:
        mp = os.path.join(S, "recon_matrix.json")
        m = json.load(open(mp))
        st = [str(c.get("status")) if isinstance(c, dict) else str(c)
              for mods in m["matrix"].values() for c in mods.values()]
        done, failed, running, pending = (st.count("done"), st.count("failed"),
                                          st.count("running"), st.count("pending"))
        m_sha = sha16(mp)
        total = len(st)
    except Exception:
        pass
    lanes_work, lanes_tot, fresh = 0, 0, 0
    try:
        pool = json.load(open(os.path.join(S, "model_pool.json")))
        models = pool.get("models") or {}
        lanes_tot = len(models)
        for _k, v in models.items():
            if isinstance(v, dict) and str(v.get("status")) == "working":
                lanes_work += 1
                if v.get("probed_at") or v.get("last_probe"):
                    fresh += 1
    except Exception:
        pass
    workers = running
    cap = "cap full" if workers >= 5 else "cap partial"

    # ---- BRAIN ----
    leads = edges = findings = gaps = blast = chains = 0
    hs = None if a.no_brain else next((p for p in HUB_STORE_CANDIDATES if os.path.isfile(p)), None)
    if hs:
        try:
            r = subprocess.run([sys.executable, hs, "--target", T, "--base", os.path.dirname(C), "--stats"],
                               capture_output=True, text=True, timeout=60)
            v = {}
            for ln in r.stdout.splitlines():
                parts = ln.split()
                if len(parts) >= 2:
                    v[parts[0]] = parts[1]
            leads = int(v.get("leads", 0) or 0)
            edges = int(v.get("edges", 0) or 0)
            findings = int(v.get("findings", 0) or 0)
            gaps = int(v.get("escalation_gaps", 0) or 0)
            blast = int(v.get("blast_radius", 0) or 0)
            chains = int(v.get("chain_candidates", 0) or 0)
        except Exception:
            pass
    leads_rows = line_count(os.path.join(S, "leads.jsonl"))
    live_hosts = (line_count(os.path.join(C, "01_recon", "hosts.txt"))
                  or line_count(os.path.join(C, "hosts.txt"))
                  or line_count(os.path.join(S, "..", "hosts.txt")))
    vnodes = vedges = 0
    try:
        g = json.load(open(os.path.join(S, "lead_graph.json")))
        vnodes, vedges = len(g.get("nodes", [])), len(g.get("edges", []))
    except Exception:
        pass

    now = datetime.datetime.now()
    lines = []
    lines.append(f"MONITOR TICK ({now.strftime('%H:%M')}):")
    lines.append("")
    lines.append(f"1. MATRIX: {b(f'{done+failed}/{total}')} terminal ({b(done)} done, {b(failed)} failed-with-reason), {b(running)} running, {b(workers)} workers ({cap}). "
                 f"Lanes {b(f'{lanes_work}/{lanes_tot or '?'}')} primary working, {b(fresh)} fresh probes. Sirf {b(pending)} cells baqi.")
    lines.append("")
    lines.append("")
    lines.append(f"2. COMPARISON TABLE (checkpoint {cp_m_sha}, {cp_ts[:16].replace('T',' ')}Z -> now {now.strftime('%H:%M')}):")
    lines.append("")
    files_now = dir_files(V)
    size_now = dir_size(V)
    leads_before = (cp.get("leads.jsonl") or {}).get("rows")
    find_before = (cp.get("findings.jsonl") or {}).get("rows")
    files_before = cp.get("vault_files")
    rows = [
        ("Leads (brain)", fmt_n(leads_before) if leads_before is not None else "-", fmt_n(leads), delta(leads_before, leads)),
        ("Edges (brain)", "-", fmt_n(edges), "-"),
        ("Findings", fmt_n(find_before) if find_before is not None else "-", str(findings), delta(find_before, findings)),
        ("Live hosts", "-", fmt_n(live_hosts), "-"),
        ("Vault graph nodes", "-", fmt_n(vnodes), "-"),
        ("Vault graph edges", "-", fmt_n(vedges), "-"),
        ("Files (vault)", fmt_n(files_before) if files_before is not None else "-", fmt_n(files_now),
         delta(files_before, files_now) if files_before is not None else "-"),
        ("Added size", "-", f"{size_now/1e6:.1f} MB", "-"),
        ("**Escalation gaps (key marker)**", "-", str(gaps), "-"),
    ]
    lines.append("| Metric | Before | Now | Delta |")
    lines.append("|---|---:|---:|---:|")
    for r in rows:
        lines.append(f"| {r[0]} | {r[1]} | {b(r[2])} | {b(r[3])} |")
    if files_before is not None:
        _removed = max(0, files_before - files_now)
        lines.append("")
        lines.append(f"Removed: {_removed}" + (" (nothing lost)" if _removed == 0
                                              else " (vault files decreased - investigate)"))
        lines.append("")
    try:
        pg = subprocess.run(["pgrep", "-f", "recon_loop.py run|recon_matrix.py run"],
                            capture_output=True, text=True).stdout.split()
    except Exception:
        pg = []
    if pg:
        verdict = "Koi stall ya backend mismatch nahi - runner alive, cells advance ho rahe hain."
    elif pending:
        verdict = "ATTENTION: runner band hai magar pending cells bache hain - bounded run relaunch karo."
    else:
        verdict = "Matrix complete - koi pending cell nahi."
    lines.append(verdict)
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())

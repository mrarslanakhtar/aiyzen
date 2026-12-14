#!/usr/bin/env python3
"""chain_merge.py - the deterministic consolidator the MAIN AGENT runs.

Model-independent worker notes are never authoritative. Layout:

  state/chain_candidates/<model>.jsonl   each worker writes ONLY its own file (independent)
  state/chain_candidates/_synthesis.jsonl subq synthesis note (second opinion), still not canonical
  state/chains.jsonl                      CANONICAL ledger: written only by this tool

Dedup key: normalized (from -> to + root cause). Rows from distinct models are merged:
  votes = distinct models, models = [...], evidence = union, confidence = max
  corroborated = votes >= 2; single-model rows are marked weak and kept, never silently dropped.

    python3 chain_merge.py --target kraken
    python3 chain_merge.py --target kraken --write   # update state/chains.jsonl (default: dry report)
"""
import argparse
import glob
import json
import os
import re
import sys
from datetime import datetime, timezone

HOME = os.path.expanduser("~")


def norm(x):
    return re.sub(r"\s+", " ", str(x or "").strip().lower())


def load(p):
    out = []
    if os.path.isfile(p):
        for ln in open(p, encoding="utf-8", errors="replace"):
            try:
                r = json.loads(ln)
            except Exception:
                continue
            if isinstance(r, dict):
                out.append(r)
    return out


def key(r):
    return "|".join([norm(r.get("from") or r.get("src") or r.get("a")),
                     norm(r.get("to") or r.get("dst") or r.get("b")),
                     norm(r.get("root_cause") or r.get("why") or "")])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.join(HOME, "recon"))
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    st = os.path.join(os.path.expanduser(a.base), a.target, "state")
    cdir = os.path.join(st, "chain_candidates")
    files = sorted(glob.glob(os.path.join(cdir, "*.jsonl")))
    rows = []
    for f in files:
        name = os.path.basename(f)[:-6]
        for r in load(f):
            r = dict(r)
            r.setdefault("model", "" if name.startswith("_") else name)
            r["_src_file"] = name
            rows.append(r)
    if not rows:
        print("chain_merge: no candidate files in", cdir)
        return 0
    merged = {}
    for r in rows:
        k = key(r)
        if not k.strip("|"):
            continue
        m = merged.get(k)
        rmodel = r.get("model") or r.get("_src_file") or "unknown"
        if not m:
            m = {"from": r.get("from") or r.get("src") or r.get("a") or "",
                 "to": r.get("to") or r.get("dst") or r.get("b") or "",
                 "root_cause": r.get("root_cause") or r.get("why") or "",
                 "models": [], "evidence": [], "needed_evidence": [], "confidence": 0.0,
                 "source_files": []}
            merged[k] = m
        if rmodel not in m["models"]:
            m["models"].append(rmodel)
        for fld, dst in (("evidence", "evidence"), ("needed_evidence", "needed_evidence"), ("missing_evidence", "needed_evidence")):
            v = r.get(fld)
            if isinstance(v, str) and v.strip():
                m[dst].append(v.strip())
            elif isinstance(v, list):
                m[dst] += [str(x).strip() for x in v if str(x).strip()]
        try:
            m["confidence"] = max(m["confidence"], float(r.get("confidence") or 0))
        except (TypeError, ValueError):
            pass
        m["source_files"].append(r["_src_file"])
    out = []
    for m in merged.values():
        m["votes"] = len([x for x in m["models"] if not x.startswith("_")])
        m["corroborated"] = m["votes"] >= 2
        m["evidence"] = sorted(set(m["evidence"]))
        m["needed_evidence"] = sorted(set(m["needed_evidence"]))
        m["strength"] = "corroborated" if m["corroborated"] else "weak-single-model"
        m["ts"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        out.append(m)
    out.sort(key=lambda m: (-m["votes"], -m["confidence"], m["strength"]))
    print(f"chain_merge[{a.target}]: {len(rows)} rows from {len(files)} files -> {len(out)} unique chains "
          f"({sum(1 for m in out if m['corroborated'])} corroborated, {sum(1 for m in out if not m['corroborated'])} weak)")
    for m in out[:20]:
        print(f"  [{m['votes']}v {m['strength']}] {m['from']} -> {m['to']}  ({m['root_cause'][:60]})")
    if a.write:
        p = os.path.join(st, "chains.jsonl")
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            for m in out:
                fh.write(json.dumps(m) + "\n")
        os.replace(tmp, p)
        print(f"wrote canonical {p} ({len(out)} rows)")
    else:
        print("dry report only; pass --write to update state/chains.jsonl")
    return 0


if __name__ == "__main__":
    sys.exit(main())

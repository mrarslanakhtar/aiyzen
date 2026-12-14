#!/usr/bin/env python3
"""direction_note.py - persist every directional verdict/next-step to disk + vault.

Anything written in chat as judgement (verdict, HIGH candidate, gate, next lever,
blocked/closed) must also live on disk so the direction is never lost:
  - <campaign>/00_memory/DIRECTION_LOG.md   (append-only)
  - <vault>/Targets/<t>/Direction.md        (readable, linked to hub)

    python3 direction_note.py --target kraken "DCR->consent HIGH candidate; gate: 1 account"
"""
import argparse
import os
import sys
from datetime import datetime, timezone

HOME = os.path.expanduser("~")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("note", nargs="+")
    ap.add_argument("--base", default=os.path.join(HOME, "recon"))
    ap.add_argument("--lead", action="append", default=[], help="lead id(s) this direction applies to")
    a = ap.parse_args()
    note = " ".join(a.note).strip()
    d = os.path.join(os.path.expanduser(a.base), a.target)
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    os.makedirs(os.path.join(d, "00_memory"), exist_ok=True)
    log = os.path.join(d, "00_memory", "DIRECTION_LOG.md")
    with open(log, "a", encoding="utf-8") as fh:
        if not os.path.getsize(log) if os.path.exists(log) else True:
            fh.write("# Direction log (chat verdicts persisted)\n\n")
        fh.write(f"- **{ts}** — {note}\n")
    try:
        import skill_sync as ss
        vault = ss.discover().get(a.target, {}).get("vault")
    except Exception:
        vault = None
    if not vault:
        vault = os.path.join(d, "03_vaults", f"{a.target}_obsidian_vault")
    V = os.path.join(vault, "Targets", a.target)
    os.makedirs(V, exist_ok=True)
    dv = os.path.join(V, "Direction.md")
    if not os.path.exists(dv):
        open(dv, "w", encoding="utf-8").write(
            f"---\ntarget: {a.target}\ntype: analysis\ntags: [direction, verdicts]\n---\n\n"
            f"# {a.target} Direction log\n\nTarget: [[Targets/{a.target}/Overview|Overview]] | [[Work Hub]]\n\n")
    with open(dv, "a", encoding="utf-8") as fh:
        fh.write(f"- **{ts}** — {note}\n")
    if a.lead:
        with open(os.path.join(d, "state", "lead_directions.jsonl"), "a", encoding="utf-8") as lf:
            for lid in a.lead:
                lf.write(__import__("json").dumps({"id": lid, "direction": note, "source": "direction_note"}) + "\n")
    print(f"direction noted -> {log} + vault Direction.md" + (f" (+{len(a.lead)} lead links)" if a.lead else ""))


if __name__ == "__main__":
    sys.exit(main())

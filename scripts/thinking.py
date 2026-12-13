#!/usr/bin/env python3
"""thinking.py - force the engine to THINK about weak findings again and again.

A weak finding (value below the bar) can usually be made strong by ITERATING
(variants), ESCALATING (capability / impact class) or CHAINING (with another
finding). But that needs thinking, and the thinking must repeat until the finding
is strong or provably exhausted. This is the ledger and the gap report that make
the engine do that thinking every round instead of once.

Lenses (the three ways a weak finding becomes strong):
  iterate   same class, other variants: identity, sibling endpoint, parameter,
            version, method, encoding, batch/bulk, pagination, export, filter.
  escalate  raise the capability or impact class: read->write, self->other,
            single->bulk, user->admin, tenant->cross-tenant, info->PII,
            xss->account takeover, ssrf->cloud metadata, conditional->unconditional.
  chain     use this finding as the input to another, unlocking a stronger one.

A finding is "thought out" only when every lens has at least one recorded test
(or a recorded reason it is impossible). Until then it stays in the thinking gap
and the audit re-surfaces it every round.

Usage:
  python3 scripts/thinking.py --target acme                 # status + gap
  python3 scripts/thinking.py --target acme --json
  python3 scripts/thinking.py --target acme --append --id xss-001 \
      --lens escalate --hypothesis "self-xss -> stored via profile" \
      --test "POST /profile bio=<payload>" --result "stored, renders for others"
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finding_value as fv  # noqa: E402

LENSES = ["iterate", "escalate", "chain"]
LEDGER = "thinking.jsonl"


def load_thinking(d):
    return fv.load_jsonl(os.path.join(d, "state", LEDGER))


def lens_status(d):
    """Per weak finding: value, lenses done, lenses pending, thought_out flag."""
    findings = fv.load_jsonl(os.path.join(d, "state", "findings.jsonl"))
    chains = fv.load_jsonl(os.path.join(d, "state", "chains.jsonl"))
    contract = fv.load_contract(os.path.join(d, "state", "scope.json"))
    bar = contract.get("min_value") or fv.BAR
    thinking = load_thinking(d)

    done = {}
    for row in thinking:
        fid = row.get("id")
        lens = row.get("lens")
        if fid and lens in LENSES:
            done.setdefault(fid, set()).add(lens)

    status = []
    for f in findings:
        if f.get("status") not in ("confirmed", "candidate"):
            continue
        value, cls, _ = fv.value_of(f, chains, contract)
        if value >= bar:
            continue  # already strong; thinking not required
        got = done.get(f.get("id"), set())
        pending = [l for l in LENSES if l not in got]
        status.append({
            "id": f.get("id"), "class": cls, "value": value, "severity": f.get("severity"),
            "lenses_done": sorted(got), "lenses_pending": pending,
            "thought_out": not pending,
        })
    status.sort(key=lambda r: -r["value"])
    return status, bar


def main():
    ap = argparse.ArgumentParser(description="forced thinking ledger for weak findings")
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default="~/recon")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--append", action="store_true", help="record one thinking pass")
    ap.add_argument("--id")
    ap.add_argument("--lens", choices=LENSES)
    ap.add_argument("--hypothesis")
    ap.add_argument("--test")
    ap.add_argument("--result")
    args = ap.parse_args()

    d = os.path.join(os.path.expanduser(args.base), args.target)
    if not os.path.isdir(d):
        print(f"target dir not found: {d}", file=sys.stderr)
        return 3

    if args.append:
        if not (args.id and args.lens):
            print("append needs --id and --lens", file=sys.stderr)
            return 2
        row = {"id": args.id, "lens": args.lens, "hypothesis": args.hypothesis or "",
               "test": args.test or "", "result": args.result or "", "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        path = os.path.join(d, "state", LEDGER)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
        print(json.dumps(row, sort_keys=True))
        return 0

    status, bar = lens_status(d)
    gap = [s for s in status if not s["thought_out"]]
    if args.json:
        print(json.dumps({"bar": bar, "weak": len(status), "thinking_gap": len(gap), "status": status}, indent=2, sort_keys=True))
        return 0
    print(f"weak findings below bar {bar}: {len(status)}   thinking gap: {len(gap)}")
    for s in status:
        flag = "THOUGHT-OUT" if s["thought_out"] else "GAP"
        print(f"  [{flag}] {s['id']} value={s['value']} {s['class']} | done={s['lenses_done']} pending={s['lenses_pending']}")
    if gap:
        print("\nFORCED THINKING REQUIRED: for each gap finding, run the missing lenses "
              "(iterate / escalate / chain) and record each with --append. Do not close it until every lens has a test.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
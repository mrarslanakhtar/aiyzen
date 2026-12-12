#!/usr/bin/env python3
"""Build a starter business model from the campaign's own artifacts.

Business logic cannot be hunted from a payload list. It needs the model: who the
actors are, what the plans and prices are, where the limits sit, which flows move
money, and which invariants must hold. This script gathers the raw material from
the state files, the vault and the JS corpus, and writes a model with every field
marked found or unknown, so the tester knows exactly what is still missing.

Read-only. No network.

    python3 business_model.py --dir <target_dir> [--vault <vault>]
"""
import argparse
import json
import os
import re
import sys

TERMS = {
    "price": r"price|amount|subtotal|total|cost|fee",
    "currency": r"currency|usd|eur|gbp|inr|pkr",
    "plan": r"plan|tier|package|edition|subscription|product_id|sku",
    "seat": r"seat|quantity|qty|units|licen[cs]e",
    "limit": r"limit|quota|max|cap|allowance|rate",
    "coupon": r"coupon|promo|discount|voucher|referral|credit_code",
    "money": r"refund|credit|balance|wallet|payout|transfer|invoice|billing|charge",
    "trial": r"trial|free|grace|expire|renew|cancel|downgrade|upgrade",
    "entitlement": r"entitle|feature|access|permission|role|admin",
    "flow": r"checkout|subscribe|order|payment|confirm|verify|invite|redeem|withdraw",
}
FIELDS = ["actors", "plans", "prices", "limits", "flows", "state_machine", "invariants"]


def read(path, limit=400_000):
    try:
        return open(path, encoding="utf-8", errors="replace").read()[:limit]
    except OSError:
        return ""


def walk(root, suffixes=(".js", ".json", ".md", ".txt", ".ts")):
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if not d.startswith(".") and d not in ("node_modules", "__pycache__")]
        for f in fn:
            if f.endswith(suffixes):
                yield os.path.join(dp, f)


def scan(text, terms):
    hits = {}
    for name, pat in terms.items():
        found = re.findall(r"[A-Za-z0-9_./:-]*(" + pat + r")[A-Za-z0-9_./:-]*", text, re.I)
        if found:
            hits[name] = found
    return hits


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="target work dir (contains state/)")
    ap.add_argument("--vault", default=None, help="engagement vault path")
    a = ap.parse_args()

    d = os.path.abspath(a.dir)
    if not os.path.isdir(d):
        print(f"no such dir: {d}", file=sys.stderr)
        return 2

    sources = []
    for rel in ("state", "mine", "urls", "findings", "audit", "disclosure", "10_reports"):
        p = os.path.join(d, rel)
        if os.path.isdir(p):
            sources.append(p)
    if a.vault and os.path.isdir(a.vault):
        sources.append(os.path.abspath(a.vault))
    if not sources:
        # a task dir may keep its corpus in a subdir (task/wrike/recon). Fall back
        # to the whole tree, capped, instead of returning an empty model.
        sources.append(d)

    per_term = {k: {"count": 0, "samples": [], "files": set()} for k in TERMS}
    files = 0
    for root in sources:
        for f in walk(root):
            files += 1
            text = read(f)
            if not text:
                continue
            hits = scan(text, TERMS)
            for name, found in hits.items():
                per_term[name]["count"] += len(found)
                per_term[name]["files"].add(os.path.relpath(f, d))
                for tok in found[:3]:
                    if len(per_term[name]["samples"]) < 40 and tok not in per_term[name]["samples"]:
                        per_term[name]["samples"].append(tok)

    model = {
        "target": os.path.basename(d.rstrip("/")),
        "sources_scanned": [os.path.relpath(s, d) for s in sources],
        "files_scanned": files,
        "fields": {},
        "terms": {k: {"count": v["count"], "files": len(v["files"]), "samples": v["samples"]}
                  for k, v in per_term.items()},
        "questions": [],
    }

    # which model fields do we have material for?
    have = {
        "actors": per_term["entitlement"]["count"] > 0,
        "plans": per_term["plan"]["count"] > 0,
        "prices": per_term["price"]["count"] > 0,
        "limits": per_term["limit"]["count"] > 0,
        "flows": per_term["flow"]["count"] > 0,
        "state_machine": per_term["trial"]["count"] > 0,
        "invariants": per_term["money"]["count"] > 0 and per_term["price"]["count"] > 0,
    }
    model["fields"] = {k: ("material" if have[k] else "unknown") for k in FIELDS}

    q = {
        "actors": "list every role that can act on money or entitlement (anon, user, admin, support, partner) and what each can do",
        "plans": "list every plan, tier and product id, and the exact fields that identify them",
        "prices": "record price per plan, currency, and where the number comes from (server, client, provider)",
        "limits": "record every limit: seats, quota, rate, trial days, file size, invite count",
        "flows": "walk and name every money or entitlement flow: signup, upgrade, downgrade, cancel, refund, invite, redeem, withdraw",
        "state_machine": "write the states an order or subscription passes through, and the guard on each transition",
        "invariants": "write the rules that must always hold (price x qty = total, refund <= paid, seats <= plan, a coupon redeems once)",
    }
    for k in FIELDS:
        if not have[k]:
            model["questions"].append({"field": k, "question": q[k]})

    outdir = os.path.join(d, "state", "business")
    os.makedirs(outdir, exist_ok=True)
    json_path = os.path.join(outdir, "model.json")
    md_path = os.path.join(outdir, "model.md")
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(model, fh, indent=2)

    lines = [f"# Business model: {model['target']}", "",
             f"Scanned {files} files across {len(sources)} roots. Machine copy: `state/business/model.json`.", "",
             "A field marked **unknown** is a blocker: do not test money until it is filled.", "",
             "| Field | State |", "|---|---|"]
    for k in FIELDS:
        lines.append(f"| {k} | **{model['fields'][k]}** |")
    lines += ["", "## Term hits", "", "| Term | Hits | Files | Samples |", "|---|---|---|---|"]
    for k, v in model["terms"].items():
        samp = ", ".join(f"`{s}`" for s in v["samples"][:6])
        lines.append(f"| {k} | {v['count']} | {v['files']} | {samp} |")
    if model["questions"]:
        lines += ["", "## Open questions (fill before testing)", ""]
        for qq in model["questions"]:
            lines.append(f"- **{qq['field']}**: {qq['question']}")
    lines += ["", "## Invariants to test once the model is filled", "",
              "- price x quantity equals total, in one currency, after rounding",
              "- refund never exceeds the amount paid, and is only possible once",
              "- seats and quota never exceed the plan, including after downgrade",
              "- a coupon, gift or referral redeems exactly once",
              "- a trial runs once per identity, not per session or device",
              "- a cancelled or downgraded state cannot be replayed into the paid state",
              "- every server decision uses a server-side value, never a client-supplied one"]
    open(md_path, "w", encoding="utf-8").write("\n".join(lines) + "\n")

    material = sum(1 for v in model["fields"].values() if v == "material")
    print(f"model: {md_path}")
    print(f"files={files} roots={len(sources)} fields_material={material}/{len(FIELDS)} open_questions={len(model['questions'])}")
    for k, v in model["fields"].items():
        if v != "material":
            print(f"  unknown: {k}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

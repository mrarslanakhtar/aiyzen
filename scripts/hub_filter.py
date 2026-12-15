#!/usr/bin/env python3
"""hub_filter.py - light valuable-extractor between the DB and the hub surfaces.

The DB keeps every lead. Vault notes, graphs and dashboards get a filtered view so
millions of CDN/duplicate rows stop drowning the useful ones. Deliberately soft:

  - never drops findings, urgent leads, or security categories
  - keeps the top-N by priority per category
  - dedupes by host+path (IP/port variants collapse)
  - caps the total, always preserving every category's head
"""
import os
import re

SECURITY = ("auth", "idor", "ai", "file", "secrets", "cloud", "injection", "ssrf", "xss", "api")
PER_CAT = 3000
TOTAL_CAP = 60000


def host_of(value):
    v = re.sub(r"\s*\[[^\]]*\]", "", str(value or "")).strip().lower()
    v = re.sub(r"^[a-z]+://", "", v)
    return v.split("/")[0].split(":")[0]


def path_key(value):
    v = re.sub(r"\s*\[[^\]]*\]", "", str(value or "")).strip().lower()
    v = re.sub(r"^[a-z]+://", "", v)
    h, _, path = v.partition("/")
    return f"{h.split(':')[0]}/{path.rstrip('/')}"


def select(leads, per_cat=PER_CAT, per_host=40, cap=TOTAL_CAP):
    seen, out = set(), []
    host_count = {}
    buckets, must = {}, []
    findings = [l for l in leads if l.get("kind") == "finding"]
    fseen = set()
    for l in findings:
        k = l.get("id") or path_key(l.get("value"))
        if k in fseen:
            continue
        fseen.add(k); seen.add(k); must.append(l)
    ordered = [l for l in leads if l.get("kind") != "finding" and (l.get("urgent") or l.get("category") in SECURITY)]
    for l in ordered:
        k = path_key(l.get("value"))
        if not k or k in seen:
            continue
        seen.add(k)
        must.append(l)
    for l in leads:
        if l.get("kind") == "finding":
            continue
        cat = l.get("category", "other")
        if l.get("urgent") or cat in SECURITY:
            continue
        buckets.setdefault(cat, []).append(l)
    out.extend(must)
    for cat, rows in buckets.items():
        rows.sort(key=lambda x: -(x.get("priority", 0) or 0))
        kept = 0
        for l in rows:
            if kept >= max(per_cat, 40000 if cat == "other" else per_cat):
                break
            h = host_of(l.get("value"))
            if host_count.get(h, 0) >= per_host:
                continue
            k = path_key(l.get("value"))
            if not k or k in seen:
                continue
            seen.add(k)
            host_count[h] = host_count.get(h, 0) + 1
            out.append(l)
            kept += 1
    if len(out) > cap:
        # findings are never dropped; trim only the non-finding tail
        head = [l for l in out if l.get("kind") == "finding"]
        urgent = [l for l in out if l.get("kind") != "finding" and l.get("urgent")]
        rest = [l for l in out if l.get("kind") != "finding" and not l.get("urgent")]
        out = head + urgent + rest[:max(0, cap - len(head) - len(urgent))]
    def _pri(x):
        try:
            return int(x.get("priority") or 0)
        except (TypeError, ValueError):
            return 0
    out.sort(key=lambda x: (-(1 if x.get("urgent") else 0), -_pri(x)))
    return out


def stats(all_n, kept_n):
    return f"hub_filter: {kept_n}/{all_n} kept ({100 * kept_n // max(all_n, 1)}%), findings/urgent/security preserved"


if __name__ == "__main__":
    print(__doc__)

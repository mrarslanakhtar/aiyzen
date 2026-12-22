#!/usr/bin/env python3
"""graphql_ops.py - reconstruct GraphQL operations from JS bundles (backlog C17).

Introspection is often disabled, but the client still contains every operation
it can run: gql/graphql tagged templates, plain "query Name {...}" strings,
Apollo/urql/Relay documents and persisted-query hashes. Offline.

    python3 graphql_ops.py --campaign ~/work/example-campaign

Output:
  state/graphql_ops.tsv   file  kind(template|string|persisted|typename)  op_type  op_name  fields  vars
  state/graphql_ops.json  {operations: [...], persisted: [...], by_name: {}}
"""
import argparse
import glob
import json
import os
import re
import sys

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
TAGGED = re.compile(r"\b(?:gql|graphql)\s*`(.*?)`", re.S)
OP = re.compile(r"\b(query|mutation|subscription)\s+([A-Za-z_][A-Za-z0-9_]*)\s*(\([^)]*\))?\s*\{([^}]*)\}", re.S)
# a real operation is followed by a selection set, not by prose
STR_OP = re.compile(r"""["']\s*(query|mutation|subscription)\s+([A-Za-z_][A-Za-z0-9_]*)[^"']{0,200}?\{""")
PERSISTED = re.compile(r"""["'](sha256:[0-9a-f]{32,}|[0-9a-f]{40,64})["']""")
TYPENAME = re.compile(r"__typename")


def balanced_body(doc, brace_at):
    depth, i = 0, brace_at
    while i < len(doc):
        if doc[i] == "{":
            depth += 1
        elif doc[i] == "}":
            depth -= 1
            if depth == 0:
                return doc[brace_at + 1:i]
        i += 1
    return ""


def parse_doc(doc):
    out = []
    for m in OP.finditer(doc):
        typ, name, args = m.group(1), m.group(2), m.group(3) or ""
        body = balanced_body(doc, m.start(4) - 1) or m.group(4)
        fields = sorted({f.split("(")[0].strip() for f in body.split() if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", f)})[:20]
        vars_ = sorted(set(re.findall(r"\$([A-Za-z_][A-Za-z0-9_]*)", (args or "") + doc[: m.start()][-400:] + body)))
        out.append((typ, name, fields, vars_))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    files = []
    for sub in ("live", "hist"):
        files += glob.glob(os.path.join(camp, "state", "js-diff", sub, "*.js"))
    if not files:
        files = glob.glob(os.path.join(camp, "state", "tests", "**", "raw", "**", "*.js"), recursive=True)
    json_files = [f for f in glob.glob(os.path.join(camp, "state", "tests", "**", "*.json"), recursive=True)
                  if re.search(r"(?i)manifest|persisted|graphql|apollo", os.path.basename(f))
                  and os.path.getsize(f) < 5_000_000]
    rows, by_name, persisted = [], {}, set()
    typename_hits = 0
    for fp in files:
        try:
            if os.path.getsize(fp) > 12_000_000:
                continue
            text = open(fp, errors="replace").read()
        except OSError:
            continue
        short = os.path.basename(fp)
        for m in TAGGED.finditer(text):
            for typ, name, fields, vars_ in parse_doc(m.group(1)):
                rows.append((short, "template", typ, name, ",".join(fields), ",".join(vars_)))
                by_name.setdefault(name, {"type": typ, "fields": fields, "vars": vars_, "kind": "template"})
        for m in STR_OP.finditer(text):
            body = balanced_body(text, m.end() - 1)
            fields = sorted({f.split("(")[0].strip() for f in body.split() if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", f)})[:20]
            rows.append((short, "string", m.group(1), m.group(2), ",".join(fields), ""))
            by_name.setdefault(m.group(2), {"type": m.group(1), "fields": fields, "vars": [], "kind": "string"})
        for m in PERSISTED.finditer(text):
            ctx = text[max(0, m.start() - 240): m.end() + 240]
            if re.search(r"(?i)persisted|sha256hash|operationName|extensions", ctx):
                persisted.add(m.group(1))
        typename_hits += len(TYPENAME.findall(text))
    for fp in json_files:
        try:
            blob = open(fp, errors="replace").read()
        except OSError:
            continue
        for m in re.finditer(r'"operationName"\s*:\s*"([A-Za-z_][A-Za-z0-9_]*)"', blob):
            by_name.setdefault(m.group(1), {"type": "persisted", "fields": [], "vars": [], "kind": "json"})
            rows.append((os.path.basename(fp), "json", "persisted", m.group(1), "", ""))
        for m in re.finditer(r'"id"\s*:\s*"(sha256:[0-9a-f]+|[0-9a-f]{40,64})"', blob):
            persisted.add(m.group(1))
    if typename_hits:
        rows.append((".", "typename", "", "", "", f"{typename_hits} occurrences"))
    st = os.path.join(camp, "state")
    os.makedirs(st, exist_ok=True)
    with open(os.path.join(st, "graphql_ops.tsv"), "w") as fh:
        fh.write("file\tkind\top_type\top_name\tfields\tvars\n")
        for r in rows:
            fh.write("\t".join(r) + "\n")
    json.dump({"operations": len(by_name), "persisted": sorted(persisted)[:200],
               "typename_hits": typename_hits, "by_name": by_name},
              open(os.path.join(st, "graphql_ops.json"), "w"), indent=2)
    print(f"{len(files)} bundles, {len(by_name)} operation(s), {len(persisted)} persisted id(s), {typename_hits} __typename hits")
    for name, v in list(by_name.items())[:8]:
        print(f"  {v['type']:10s} {name:30s} fields={v['fields'][:4]}")


if __name__ == "__main__":
    main()

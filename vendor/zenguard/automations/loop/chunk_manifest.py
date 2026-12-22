#!/usr/bin/env python3
"""chunk_manifest.py - Next.js / webpack chunk-manifest reconstruction (backlog C15).

A lazy-loaded chunk that no page links is still uploaded to the CDN. The webpack
runtime carries the id -> filename map; reconstruct it from the bundles already on
disk and you get every chunk name without fuzzing.

    python3 chunk_manifest.py --campaign ~/work/example-campaign

Offline: reads state/js-diff/{live,hist}/*.js only.
Output:
  state/chunks_manifest.tsv  source_sha  kind(runtime|literal|buildManifest)  chunk_path
  state/chunks_candidates.txt  unique /_next/static/chunks/... paths
"""
import argparse
import glob
import os
import re

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
RUNTIME_HINT = re.compile(r"__webpack_require__\.u|webpackChunk|__BUILD_MANIFEST|static/chunks")
MAP_ENTRY = re.compile(r'(\d{1,4})\s*:\s*"([0-9a-f]{6,20})"')
LITERAL = re.compile(r'["\']((?:\.\./)*static/chunks/[A-Za-z0-9_./~-]+\.js)["\']')
PREFIX = re.compile(r'static/chunks/["\']\s*\+|["\']static/chunks/["\']')
BUILD_MANIFEST = re.compile(r'__BUILD_MANIFEST\s*=\s*(\{.*?\});', re.S)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    files = []
    for sub in ("live", "hist"):
        files += glob.glob(os.path.join(camp, "state", "js-diff", sub, "*.js"))
    rows, cands = [], set()
    for fp in files:
        try:
            if os.path.getsize(fp) > 12_000_000:
                continue
            text = open(fp, errors="replace").read()
        except OSError:
            continue
        if not RUNTIME_HINT.search(text):
            continue
        sha = os.path.basename(fp)[:-3]
        # 1. direct literals
        for m in LITERAL.finditer(text):
            path = "/_next/" + m.group(1).lstrip("./")
            rows.append((sha, "literal", path))
            cands.add(path)
        # 2. runtime id -> hash map
        if "__webpack_require__.u" in text:
            for cid, h in MAP_ENTRY.findall(text):
                path = f"/_next/static/chunks/{cid}.{h}.js"
                rows.append((sha, "runtime", path))
                cands.add(path)
        # 3. build manifest
        m = BUILD_MANIFEST.search(text)
        if m:
            for path in re.findall(r'"(/[^"]+\.js)"', m.group(1)):
                rows.append((sha, "buildManifest", path))
                cands.add(path)
    st = os.path.join(camp, "state")
    os.makedirs(st, exist_ok=True)
    seen, uniq = set(), []
    for r in rows:
        if r in seen:
            continue
        seen.add(r)
        uniq.append(r)
    with open(os.path.join(st, "chunks_manifest.tsv"), "w") as fh:
        fh.write("source_sha\tkind\tchunk_path\n")
        for r in uniq:
            fh.write("\t".join(r) + "\n")
    open(os.path.join(st, "chunks_candidates.txt"), "w").write("\n".join(sorted(cands)) + ("\n" if cands else ""))
    kinds = {}
    for r in uniq:
        kinds[r[1]] = kinds.get(r[1], 0) + 1
    print(f"{len(files)} bundle(s) read, {len(uniq)} manifest row(s) {kinds}, {len(cands)} unique chunk path(s)")
    for c in sorted(cands)[:8]:
        print("  ", c)


if __name__ == "__main__":
    main()

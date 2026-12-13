#!/usr/bin/env python3
"""Deterministic language scan for client reports.

Checks the directives that can be detected mechanically:
  dashes, arrows, ellipses, section signs, emoji
  hedge words
  AI-tell phrases
  meta talk ("this report", "this section")
  duplicated sentences
  sentence-length outliers

Usage:
    python3 scripts/report_semantic_scan.py --report <path>
    python3 scripts/report_semantic_scan.py --root <reports dir> [--json]

Exit code 0 when no hard violation (symbols, hedges, emoji) exists, 1 otherwise.
Long sentences, meta talk and duplicate sentences are reported as warnings.
"""
import argparse
import json
import pathlib
import re
import statistics
import sys

SYMBOLS = {"em dash": "\u2014", "en dash": "\u2013", "arrow": "\u2192",
           "left arrow": "\u2190", "ellipsis": "\u2026", "section": "\u00a7",
           "bullet dot": "\u2022"}
HEDGES = ["could", "might", "possibly", "probably", "seems", "appears",
          "conditional", "arguably", "presumably"]
AI_TELLS = ["it is important to note", "it is worth noting", "delve",
            "moreover", "furthermore", "in conclusion", "comprehensive",
            "robust", "leverage", "seamless", "holistic", "landscape",
            "tapestry", "navigate the", "underscore", "pivotal", "crucial",
            "in today's", "plays a vital role", "a testament to"]
META = ["this report", "this document", "this section", "in this write-up",
        "below, we", "we will now", "as mentioned above"]


def sentences(text):
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"^\|.*\|$", " ", text, flags=re.M)
    return [p.strip() for p in re.split(r"(?<=[.!?])\s+", text) if len(p.strip()) > 25]


def audit(path):
    body = path.read_text()
    low = body.lower()
    out = {"report": str(path), "symbols": {}, "emoji": 0, "hedges": {},
           "ai_tells": {}, "meta": {}, "duplicate_sentences": [],
           "sentences": 0, "avg_words": 0, "long_sentences": 0}
    out["symbols"] = {k: body.count(v) for k, v in SYMBOLS.items() if body.count(v)}
    out["emoji"] = len(re.findall(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", body))
    out["hedges"] = {w: len(re.findall(rf"\b{w}\b", low)) for w in HEDGES
                     if re.search(rf"\b{w}\b", low)}
    out["ai_tells"] = {p: low.count(p) for p in AI_TELLS if p in low}
    out["meta"] = {p: low.count(p) for p in META if p in low}

    sents = sentences(body)
    out["sentences"] = len(sents)
    if sents:
        lens = [len(s.split()) for s in sents]
        out["avg_words"] = round(statistics.mean(lens), 1)
        out["long_sentences"] = sum(1 for n in lens if n > 45)

    seen, dupes = set(), []
    for s in sents:
        key = re.sub(r"\W+", " ", s.lower()).strip()[:120]
        if key in seen and len(key) > 40:
            dupes.append(s[:90])
        seen.add(key)
    out["duplicate_sentences"] = dupes[:5]

    out["hard"] = (sum(out["symbols"].values()) + out["emoji"]
                   + sum(out["hedges"].values()))
    out["soft"] = sum(out["ai_tells"].values()) + sum(out["meta"].values()) + len(dupes)
    return out


def main():
    ap = argparse.ArgumentParser()
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--report")
    group.add_argument("--root")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.report:
        paths = [pathlib.Path(args.report)]
    else:
        paths = [p for p in sorted(pathlib.Path(args.root).glob("*/*.md"))
                 if re.search(r"_p[1-5]\.md$", p.name)]
    rows = [audit(p) for p in paths if p.is_file()]
    if args.json:
        print(json.dumps(rows, indent=1))
    else:
        print(f"{'report':44s} {'hard':>4s} {'soft':>4s} {'hed':>3s} {'ai':>3s} {'meta':>4s} {'dup':>3s}")
        for r in rows:
            print(f"{r['report'][:44]:44s} {r['hard']:4d} {r['soft']:4d} "
                  f"{sum(r['hedges'].values()):3d} {sum(r['ai_tells'].values()):3d} "
                  f"{sum(r['meta'].values()):4d} {len(r['duplicate_sentences']):3d}")
        bad = [r for r in rows if r["hard"]]
        if bad:
            print("\nhard violations:")
            for r in bad:
                print(f"  {r['report']}: symbols={r['symbols']} hedges={r['hedges']} emoji={r['emoji']}")
    return 1 if any(r["hard"] for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())

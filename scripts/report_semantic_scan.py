#!/usr/bin/env python3
"""Deterministic language scan for client reports.

Checks the directives that can be detected mechanically:
  dashes, arrows, ellipses, section signs, emoji
  hedge words
  AI-tell phrases
  meta talk ("this report", "this section")
  AI-work signals (bold-lead openers, repeated "verbatim", meta disclaimers,
  hedged intent inference, reproducible-from-here phrasing) - HARD violation
  duplicated sentences
  sentence-length outliers
  voice: first-person singular (I/my/mine/me) versus plural (we/our/us)
  internal references (state/tests/, 01_recon/, /home/..., evidence/, F123, finding #123,
  PoE, binding N, ARTEX, AIYZEN, hostile gate, ready_for_operator_review, task N)

Usage:
    python3 scripts/report_semantic_scan.py --report <path>
    python3 scripts/report_semantic_scan.py --root <reports dir> [--json]

Exit code 0 when no hard violation (symbols, hedges, emoji, first-person singular,
AI-work signals) exists, 1 otherwise. Long sentences, meta talk, AI tells, internal
references and duplicate sentences are reported as warnings.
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
HEDGES = ["could", "might", "may", "possibly", "probably", "seems", "appears",
          "conditional", "arguably", "presumably", "likely", "maybe", "perhaps",
          "potentially", "somewhat", "generally", "typically"]
AI_TELLS = ["it is important to note", "it is worth noting", "delve",
            "moreover", "furthermore", "in conclusion", "comprehensive",
            "robust", "leverage", "seamless", "holistic", "landscape",
            "tapestry", "navigate the", "underscore", "pivotal", "crucial",
            "in today's", "plays a vital role", "a testament to"]
META = ["this report", "this document", "this section", "in this write-up",
        "below, we", "we will now", "as mentioned above"]
# "AI-work signals": wording that makes a report read like machine-generated work product
# even when the word lists above pass. Reported as warnings (soft), never hard violations.
AI_WORK_SIGNALS = {
    "bold-lead opener": r"(?m)^\*\*(?:[^*\n]+\s+){2,}[^*\n]*\.\*\*\s+\S",
    "verbatim label": r"(?i)\bverbatim\b",
    "meta disclaimer": (r"(?i)\b(?:not a condition (?:for|of) disclosure|not a hypothetical exposure"
                         r"|included here|these pages|shown in these pages)\b"),
    "hedged intent inference": r"(?i)\bconsistent with an intended\b",
    "reproducible-from-here": r"(?i)\breproducible from the commands\b",
    "harness label": r"(?i)\bharness\b",
    "expected observation": r"(?i)\bexpected observations?\b",
}

FIRST_SINGULAR = re.compile(r"\b(I|I'm|I've|I'll|I'd|my|mine|me|myself)\b")
FIRST_PLURAL = re.compile(r"\b(we|we're|we've|we'll|we'd|our|ours|us|ourselves)\b", re.I)
INTERNAL_REFS = {
    "state/tests/": r"state/tests/",
    "01_recon/": r"01_recon/",
    "home_path": r"/home/[A-Za-z0-9._-]+/",
    "evidence/": r"evidence/",
    "finding_Fnnn": r"\bF\d{3}\b",
    "finding_number": r"(?i)\bfinding\s*#?\s*\d+\b",
    "PoE": r"\bPoE\b",
    "binding_number": r"(?i)\bbinding\s+\d+\b",
    "ARTEX": r"\bARTEX\b",
    "AIYZEN": r"\bAIYZEN\b",
    "hostile_gate": r"(?i)hostile[\s-]?gate",
    "ready_for_operator_review": r"ready_for_operator_review",
    "task_number": r"(?i)\btask\s+\d+\b",
}


def sentences(text):
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"^\|.*\|$", " ", text, flags=re.M)
    return [p.strip() for p in re.split(r"(?<=[.!?])\s+", text) if len(p.strip()) > 25]


def prose_only(text):
    """Strip fenced code, inline code, table rows and CVSS vectors before voice checks."""
    t = re.sub(r"```.*?```", " ", text, flags=re.S)
    t = re.sub(r"`[^`\n]*`", " ", t)
    t = "\n".join(l for l in t.splitlines() if not l.lstrip().startswith("|"))
    t = re.sub(r"AV:[NALP]/AC:[LH]/PR:[NLH]/UI:[NR]/S:[UC]/C:[NLH]/I:[NLH]/A:[NLH]", " ", t)
    return t


def audit(path):
    body = path.read_text()
    # Verbatim policy/code quotes inside fenced code blocks are not our prose: ignore
    # their wording for hedge, AI-tell and meta-phrase checks.
    narrative_low = re.sub(r"```.*?```", " ", body, flags=re.S).lower()
    out = {"report": str(path), "symbols": {}, "emoji": 0, "hedges": {},
           "ai_tells": {}, "meta": {}, "ai_work_signals": {},
           "duplicate_sentences": [],
           "sentences": 0, "avg_words": 0, "long_sentences": 0,
           "voice": {}, "internal_refs": {}}
    out["symbols"] = {k: body.count(v) for k, v in SYMBOLS.items() if body.count(v)}
    out["emoji"] = len(re.findall(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]", body))
    out["hedges"] = {w: len(re.findall(rf"\b{w}\b", narrative_low)) for w in HEDGES
                     if re.search(rf"\b{w}\b", narrative_low)}
    out["ai_tells"] = {p: narrative_low.count(p) for p in AI_TELLS if p in narrative_low}
    out["meta"] = {p: narrative_low.count(p) for p in META if p in narrative_low}
    out["ai_work_signals"] = {k: len(re.findall(p, body))
                                for k, p in AI_WORK_SIGNALS.items() if re.search(p, body)}

    prose = prose_only(body)
    sing = [m.group(0) for m in FIRST_SINGULAR.finditer(prose)]
    plur = [m.group(0) for m in FIRST_PLURAL.finditer(prose)]
    out["voice"] = {"first_person_singular": len(sing), "first_person_plural": len(plur),
                     "singular_examples": sing[:10]}
    out["internal_refs"] = {k: len(re.findall(pat, body))
                             for k, pat in INTERNAL_REFS.items() if re.search(pat, body)}

    sents = sentences(body)
    out["sentences"] = len(sents)
    out["sentence_length_stdev"] = 0.0
    out["low_burstiness"] = False
    if sents:
        lens = [len(s.split()) for s in sents]
        out["avg_words"] = round(statistics.mean(lens), 1)
        out["long_sentences"] = sum(1 for n in lens if n > 45)
        out["sentence_length_stdev"] = round(statistics.pstdev(lens), 1)
        # style-level AI tell: 10+ sentences with almost identical length (flat "burstiness")
        out["low_burstiness"] = len(lens) >= 10 and out["sentence_length_stdev"] < 3.0

    seen, dupes = set(), []
    for s in sents:
        key = re.sub(r"\W+", " ", s.lower()).strip()[:120]
        if key in seen and len(key) > 40:
            dupes.append(s[:90])
        seen.add(key)
    out["duplicate_sentences"] = dupes[:5]

    out["hard"] = (sum(out["symbols"].values()) + out["emoji"]
                   + sum(out["hedges"].values()) + len(sing)
                   + sum(out["ai_work_signals"].values()))
    out["soft"] = (sum(out["ai_tells"].values()) + sum(out["meta"].values())
                   + len(dupes) + sum(out["internal_refs"].values())
                   + (1 if out["low_burstiness"] else 0))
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
        print(f"{'report':44s} {'hard':>4s} {'soft':>4s} {'hed':>3s} {'ai':>3s} {'meta':>4s} {'aws':>4s} {'dup':>3s} {'1st':>3s} {'int':>3s}")
        for r in rows:
            print(f"{r['report'][:44]:44s} {r['hard']:4d} {r['soft']:4d} "
                  f"{sum(r['hedges'].values()):3d} {sum(r['ai_tells'].values()):3d} "
                  f"{sum(r['meta'].values()):4d} {sum(r['ai_work_signals'].values()):4d} "
                  f"{len(r['duplicate_sentences']):3d} "
                  f"{r['voice'].get('first_person_singular',0):3d} {sum(r['internal_refs'].values()):3d}")
        bad = [r for r in rows if r["hard"]]
        if bad:
            print("\nhard violations:")
            for r in bad:
                print(f"  {r['report']}: symbols={r['symbols']} hedges={r['hedges']} emoji={r['emoji']} first_person_singular={r['voice'].get('first_person_singular',0)}")
        if any(r["ai_work_signals"] for r in rows):
            print("\nAI-work signals (hard violations; rewrite in human researcher voice):")
            for r in rows:
                if r["ai_work_signals"]:
                    print(f"  {r['report']}: {r['ai_work_signals']}")
        if any(r.get("low_burstiness") for r in rows):
            print("\nlow sentence-length variance (warnings; vary sentence length):")
            for r in rows:
                if r.get("low_burstiness"):
                    print(f"  {r['report']}: sentence_length_stdev={r.get('sentence_length_stdev')}")
        if any(r["internal_refs"] for r in rows):
            print("\ninternal references (warnings):")
            for r in rows:
                if r["internal_refs"]:
                    print(f"  {r['report']}: {r['internal_refs']}")
    return 1 if any(r["hard"] for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())

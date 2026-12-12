#!/usr/bin/env python3
"""Fail when two skills own the same job without saying how they differ.

Compares the job text (the "This skill owns" line plus the description), not the
body, so two skills about different attacks do not trip it. A pair is allowed
only when one is a pointer, or when at least one carries a BOUNDARY section that
names the other.
"""
import itertools, pathlib, re, sys

SK = pathlib.Path(__file__).resolve().parents[1] / "skills"
THRESHOLD = 0.42

def job_words(p):
    t = p.read_text(encoding="utf-8")
    t = t.split("<!-- upstream-body:start -->")[-1]
    owns = re.search(r"\*\*This skill owns:\*\* (.*)", t)
    desc = re.search(r'^description:\s*"?([^\n]*?)"?\s*$', t, re.M)
    text = ((owns.group(1) if owns else "") + " " + (desc.group(1) if desc else "")).lower()
    return set(re.sub(r"[^a-z0-9 ]+", " ", text).split())

def boundary_names(text, other):
    m = re.search(r"## (?:PLATFORM )?BOUNDARY\n(.*?)(?=\n## |\Z)", text, re.S)
    return bool(m and other in m.group(1))

def main():
    skills = {p.parent.name: p for p in SK.glob("*/SKILL.md")}
    words = {n: job_words(p) for n, p in skills.items()}
    text = {n: p.read_text(encoding="utf-8") for n, p in skills.items()}
    bad = []
    for a, b in itertools.combinations(sorted(skills), 2):
        inter = len(words[a] & words[b])
        if inter < 12:
            continue
        j = inter / len(words[a] | words[b])
        if j < THRESHOLD:
            continue
        if "superseded_by:" in text[a] or "superseded_by:" in text[b]:
            continue
        if boundary_names(text[a], b) or boundary_names(text[b], a):
            continue
        bad.append((round(j, 2), a, b))
    for j, a, b in sorted(bad, reverse=True):
        print(f"FAIL overlap {j} {a} <-> {b}: add a BOUNDARY naming the other, or make one a pointer")
    print(f"overlap check: skills={len(skills)} pairs_over={len(bad)}")
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())

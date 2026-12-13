#!/usr/bin/env python3
"""Canonical CVSS 3.1 base score calculator.

One implementation, so a checker, a pipeline and a report never disagree. The
1.08 multiplier applies only when Scope is Changed; applying it to Scope
Unchanged inflates every S:U score by one band step.

Reference values in REFERENCE are taken from the FIRST specification examples and
cross-checked against the `cvss` reference library. Run:

    python3 scripts/cvss31.py --self-test
    python3 scripts/cvss31.py AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N
"""
import math
import sys

AV = {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.2}
AC = {"L": 0.77, "H": 0.44}
UI = {"N": 0.85, "R": 0.62}
PR_UNCHANGED = {"N": 0.85, "L": 0.62, "H": 0.27}
PR_CHANGED = {"N": 0.85, "L": 0.68, "H": 0.5}
CIA = {"H": 0.56, "L": 0.22, "N": 0.0}

REFERENCE = [
    ("AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H", 9.8, "Critical"),
    ("AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N", 6.1, "Medium"),
    ("AV:N/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:N", 9.6, "Critical"),
    ("AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N", 6.5, "Medium"),
    ("AV:N/AC:H/PR:N/UI:N/S:C/C:L/I:N/A:N", 4.0, "Medium"),
    ("AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N", 7.5, "High"),
    ("AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H", 7.8, "High"),
    ("AV:N/AC:L/PR:H/UI:N/S:U/C:H/I:H/A:H", 7.2, "High"),
    ("AV:N/AC:L/PR:L/UI:N/S:C/C:L/I:N/A:N", 5.0, "Medium"),
    ("AV:N/AC:H/PR:L/UI:N/S:C/C:L/I:N/A:N", 3.5, "Low"),
]


def _roundup(x):
    return math.ceil(round(x * 10, 6)) / 10


def score(vector):
    """Return the CVSS 3.1 base score for a vector without the CVSS:3.1/ prefix."""
    v = vector.strip()
    if v.startswith("CVSS:3"):
        v = v.split("/", 1)[1]
    m = dict(part.split(":", 1) for part in v.split("/"))
    for key in ("AV", "AC", "PR", "UI", "S", "C", "I", "A"):
        if key not in m:
            raise ValueError(f"vector missing {key}: {vector}")
    scope = m["S"]
    pr = (PR_CHANGED if scope == "C" else PR_UNCHANGED)[m["PR"]]
    iss = 1 - (1 - CIA[m["C"]]) * (1 - CIA[m["I"]]) * (1 - CIA[m["A"]])
    if scope == "C":
        impact = 7.52 * (iss - 0.029) - 3.25 * (iss - 0.02) ** 15
        mult = 1.08
    else:
        impact = 6.42 * iss
        mult = 1.0
    exploitability = 8.22 * AV[m["AV"]] * AC[m["AC"]] * pr * UI[m["UI"]]
    if impact <= 0:
        return 0.0
    return _roundup(min(mult * (impact + exploitability), 10.0))


def severity(value):
    if value <= 0:
        return "None"
    if value < 4.0:
        return "Low"
    if value < 7.0:
        return "Medium"
    if value < 9.0:
        return "High"
    return "Critical"


def self_test():
    bad = []
    for vector, expected, band in REFERENCE:
        got = score(vector)
        if abs(got - expected) > 0.05 or severity(got) != band:
            bad.append((vector, expected, band, got, severity(got)))
    if bad:
        for row in bad:
            print("FAIL", row)
        return 1
    print(f"self-test ok: {len(REFERENCE)} reference vectors")
    return 0


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--self-test":
        return self_test()
    for vec in argv:
        s = score(vec)
        print(f"{s:.1f} {severity(s):<8} {vec}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

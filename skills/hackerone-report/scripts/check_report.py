#!/usr/bin/env python3
"""Lint a HackerOne report for structure, evidence discipline, and tone.

Usage:
    python3 check_report.py <slug>_p<sev>.md
    python3 check_report.py <slug>_p<sev>.md --package .
    python3 check_report.py <slug>_p<sev>.md --tier quick
    python3 check_report.py <slug>_p<sev>.md --strict

Exits 1 if any error is found. Warnings do not fail unless --strict is set.
No third-party dependencies.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

EXTERNAL_PREFIXES = ("evidence/", "logs/", "poc/", "screenshots/", "repro/", "reference/")
KNOWN_FILES = ("README.md", "SHA256SUMS.txt")

BASE_SECTIONS = [
    "tldr", "technical summary", "timeline", "affected scope", "attack path",
    "root cause", "impact", "business impact by exposure", "severity",
    "requirements", "evidence", "controls", "detection and monitoring",
    "remediation plan", "regression test specification",
    "indicators of compromise", "cleanup statement",
    "methodology and constraints", "glossary", "source",
]


def detect_kind(text: str) -> str:
    low = text.lower()
    if "## tldr" in low and "## technical summary" in low:
        return "base"
    return "submission"


REQUIRED_FULL = [
    "summary",
    "affected",
    "actor",
    "expected",
    "root cause",
    "proof of concept",
    "impact",
    "severity",
    "recommended fix",
]
REQUIRED_QUICK = ["summary", "root cause", "impact", "severity"]

STRONG_WORDS = [
    "comprehensive", "robust", "leverage", "delve", "seamless", "holistic",
    "tapestry", "moreover", "furthermore", "crucial", "pivotal", "testament",
    "utilize", "myriad", "plethora", "underscore", "showcase", "cutting-edge",
    "state-of-the-art", "game-changer", "in conclusion", "it is important to note",
    "as an ai", "as a language model", "this report will", "the following sections",
]
WEAK_WORDS = [
    "landscape", "realm", "navigate", "highlight", "vital", "significant",
    "facilitate", "numerous", "various", "effectively", "essentially",
    "ultimately", "notably", "particularly", "ensure",
]
# self-killers: content that gives a triager a reason to reject, downgrade or merge.
# Reported as warnings; the engine keeps negative checks, the report stays clean.
SELFKILLERS = [
    (r"\bnot a duplicate\b", "duplicate pre-emption"),
    (r"\bduplicate of\b", "duplicate pre-emption"),
    (r"\bnearest\b", "duplicate pre-emption"),
    (r"\b(differs|different) from\b", "comparison to another finding"),
    (r"\b(similar to|compared to|unlike)\b", "comparison to another finding"),
    (r"\bin[- ]scope because\b", "scope pre-emption"),
    (r"\bnot out of scope\b", "scope pre-emption"),
    (r"\b(what is not claimed|not claimed)\b", "'what is not claimed' caveat"),
    (r"\b(unfortunately|sorry|i could not|apolog)\b", "apology or defence"),
    (r"\b(low impact|minor|not severe|not critical|only a)\b", "self-deprecation"),
    (r"\b(might|could|possibly|probably|seems|appears|perhaps|maybe|likely)\b", "hedging"),
    (r"\bnot n/?a\b", "N/A pre-emption"),
]
WEAK_IMPACT = [
    "could potentially", "may lead", "might lead", "possibly", "potentially",
    "could result", "may result", "might result",
]

CVSS_RE = re.compile(
    r"AV:[NALP]/AC:[LH]/PR:[NLH]/UI:[NR]/S:[UC]/C:[NLH]/I:[NLH]/A:[NLH]"
)
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
FENCE_RE = re.compile(r"^```(.*)$")
BACKTICK_RE = re.compile(r"`([^`\n]+)`")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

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

class Report:
    def __init__(self, text: str, path: Path):
        self.text = text
        self.path = path
        self.lines = text.splitlines()
        self.in_code, self.fence_opens = self._code_mask()
        self.headings = self._headings()
        self.title = self._title()

    def _code_mask(self) -> tuple[list[bool], set[int]]:
        mask = []
        opens: set[int] = set()
        inside = False
        for i, line in enumerate(self.lines):
            if FENCE_RE.match(line):
                mask.append(True)
                if not inside:
                    opens.add(i)
                inside = not inside
            else:
                mask.append(inside)
        return mask, opens

    def _headings(self) -> list[tuple[int, int, str]]:
        out = []
        for i, line in enumerate(self.lines):
            if self.in_code[i]:
                continue
            m = HEADING_RE.match(line)
            if m:
                out.append((i + 1, len(m.group(1)), m.group(2).strip()))
        return out

    def _title(self) -> str:
        for i, line in enumerate(self.lines):
            if not line.strip():
                continue
            m = HEADING_RE.match(line)
            if m and len(m.group(1)) == 1:
                return m.group(2).strip()
            return ""
        return ""

    def top_sections(self) -> list[tuple[int, int, str]]:
        """Return (line, level, title) for top-level sections.

        Supports two layouts:
          - one H1 title, then H1 sections (canonical)
          - one H1 title, then H2 sections
        """
        h1 = [h for h in self.headings if h[1] == 1]
        if len(h1) > 1:
            return h1[1:]
        if len(h1) == 1:
            return [h for h in self.headings if h[1] == 2]
        return []

    def section(self, keyword: str):
        key = keyword.lower()
        tops = self.top_sections()
        for idx, (line, _level, title) in enumerate(tops):
            if key in title.lower():
                end = tops[idx + 1][0] - 1 if idx + 1 < len(tops) else len(self.lines)
                return line, end
        return None

    def prose(self, start: int, end: int) -> str:
        out = []
        for i in range(start, min(end, len(self.lines))):
            if self.in_code[i]:
                continue
            line = self.lines[i]
            if HEADING_RE.match(line) or line.strip().startswith("|"):
                out.append("")
                continue
            out.append(line)
        return "\n".join(out)


class Linter:
    def __init__(self, report: Report, package: Path, tier: str, strict: bool,
                 no_paths: bool = False, kind: str = "submission"):
        self.r = report
        self.kind = kind
        self.package = package
        self.tier = tier
        self.strict = strict
        self.no_paths = no_paths
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, code: str, msg: str) -> None:
        self.errors.append(f"{code}: {msg}")

    def warn(self, code: str, msg: str) -> None:
        self.warnings.append(f"{code}: {msg}")

    # -- structure ---------------------------------------------------------

    def check_title(self) -> None:
        title = self.r.title
        if not title:
            self.error("title", "no H1 title found")
            return
        n = len(title)
        if n > 150:
            self.error("title", f"{n} characters (max 150)")
        elif n < 40:
            self.warn("title", f"{n} characters; likely missing impact or worst case")
        if ">" in title:
            self.error("title", "contains '>' (breaks rendering in some clients)")
        if "?" in title:
            self.warn("title", "contains a question mark")
        if re.search(r"\b(Critical|High|Medium|Low)\b", title, re.I):
            self.warn("title", "contains a severity word")
        if re.search(r"\b(could|may|might|potentially|possibly)\b", title, re.I):
            self.warn("title", "contains hedging language")

    def check_headings(self) -> None:
        if not self.r.headings:
            self.error("headings", "no headings found")
            return
        levels = [h[1] for h in self.r.headings]
        for i in range(1, len(levels)):
            if levels[i] > levels[i - 1] + 1:
                self.error(
                    "headings",
                    f"line {self.r.headings[i][0]}: H{levels[i]} after H{levels[i-1]}",
                )
        seen = set()
        for line, _level, text in self.r.headings:
            if not text:
                self.error("headings", f"line {line}: empty heading")
            if re.match(r"^\d", text):
                self.error("headings", f"line {line}: heading starts with a digit: {text!r}")
            key = text.lower()
            if key in seen:
                self.warn("headings", f"line {line}: duplicate heading {text!r}")
            seen.add(key)

        tops = self.r.top_sections()
        for line, _level, title in tops:
            j = line - 2
            while j >= 0 and not self.r.lines[j].strip():
                j -= 1
            if j >= 0 and self.r.lines[j].strip() != "---":
                self.warn("headings", f"line {line}: no '---' before section {title!r}")

    def check_required(self) -> None:
        if self.kind == "base":
            names = " ".join(t.lower() for _l, _lv, t in self.r.top_sections())
            for item in BASE_SECTIONS:
                if item not in names:
                    self.error("sections", f"missing base section {item!r}")
            return
        required = REQUIRED_FULL if self.tier == "full" else REQUIRED_QUICK
        names = " ".join(t.lower() for _l, _lv, t in self.r.top_sections())
        for item in required:
            if item not in names:
                self.error("sections", f"missing required section containing {item!r}")

    def check_fences(self) -> None:
        fences = [i + 1 for i, line in enumerate(self.r.lines) if FENCE_RE.match(line)]
        if len(fences) % 2:
            self.error("fences", f"odd number of code fences ({len(fences)})")
        for i in self.r.fence_opens:
            m = FENCE_RE.match(self.r.lines[i])
            if m and not m.group(1).strip():
                self.warn("fences", f"line {i+1}: fence has no language tag")

    def check_tables(self) -> None:
        block: list[tuple[int, int]] = []
        for i, line in enumerate(self.r.lines):
            if self.r.in_code[i]:
                continue
            if line.strip().startswith("|"):
                block.append((i + 1, line.count("|") - line.count("\\|")))
            else:
                if len(block) > 1:
                    counts = {c for _l, c in block}
                    if len(counts) > 1:
                        self.error("tables", f"line {block[0][0]}: inconsistent pipe counts {sorted(counts)}")
                block = []
        if len(block) > 1:
            counts = {c for _l, c in block}
            if len(counts) > 1:
                self.error("tables", f"line {block[0][0]}: inconsistent pipe counts {sorted(counts)}")

    # -- paths -------------------------------------------------------------

    def resolve(self, token: str) -> bool:
        token = token.strip().rstrip(".,;:")
        token = re.sub(r":\d[\d,\-]*$", "", token)
        if not token or any(ch in token for ch in "*…<>=") or " " in token:
            return True
        if token in KNOWN_FILES or re.search(r"_p[1-5]\.md$", token):
            return True
        if not token.startswith(EXTERNAL_PREFIXES):
            return True
        return (self.package / token).exists()

    def check_paths(self) -> None:
        for i, line in enumerate(self.r.lines):
            if self.r.in_code[i]:
                continue
            for token in BACKTICK_RE.findall(line):
                if not self.resolve(token):
                    self.error("paths", f"line {i+1}: unresolved path `{token}`")

    # -- PoC ---------------------------------------------------------------

    def poc_bounds(self):
        for key in ("proof of concept", "reproduction", "poc"):
            found = self.r.section(key)
            if found:
                return found
        return None

    def check_poc(self) -> None:
        bounds = self.poc_bounds()
        if not bounds:
            return
        start, end = bounds
        body = "\n".join(
            self.r.lines[i] for i in range(start, end) if not self.r.in_code[i]
        )
        hits = [p for p in EXTERNAL_PREFIXES if p in body]
        for p in hits:
            self.error("poc", f"PoC references `{p}`; it must be self-contained")

        steps = [
            (line, text)
            for line, level, text in self.r.headings
            if level >= 3 and text.lower().startswith("step") and start <= line <= end
        ]
        if not steps:
            self.warn("poc", "no '### Step NN' headings found")
        for idx, (line, text) in enumerate(steps):
            stop = steps[idx + 1][0] if idx + 1 < len(steps) else end
            chunk = "\n".join(self.r.lines[line - 1:stop - 1])
            setup = bool(re.search(r"prepare|install|prerequisite|setup|environment", text, re.I))
            if "**Proves:**" not in chunk:
                if setup:
                    continue
                self.error("poc", f"line {line}: step {text!r} has no '**Proves:**'")
                continue
            proves = chunk.split("**Proves:**", 1)[1]
            proves = proves.split("\n\n", 1)[0]
            sentences = len(re.findall(r"[.!?](?:\s|$)", proves))
            if sentences < 2:
                self.warn("poc", f"line {line}: 'Proves:' has fewer than 2 sentences")
            if "```" not in chunk and not setup:
                self.warn("poc", f"line {line}: step {text!r} has no expected-output block")

        if not re.search(r"control|negative", body, re.I):
            self.warn("poc", "no negative control mentioned")

    # -- prose -------------------------------------------------------------

    def strip_inline(self, text: str) -> str:
        return re.sub(r"`[^`\n]*`", "", text)

    def check_words(self) -> None:
        for i, line in enumerate(self.r.lines):
            if self.r.in_code[i] or line.strip().startswith("|") or line.strip().startswith("#"):
                continue
            clean = self.strip_inline(line).lower()
            for word in STRONG_WORDS:
                if re.search(rf"\b{re.escape(word)}\b", clean):
                    self.error("voice", f"line {i+1}: replace {word!r}")
            for word in WEAK_WORDS:
                if re.search(rf"\b{re.escape(word)}\b", clean):
                    self.warn("voice", f"line {i+1}: consider replacing {word!r}")

    def check_selfkillers(self) -> None:
        for i, line in enumerate(self.r.lines):
            if self.r.in_code[i] or line.strip().startswith("|"):
                continue
            clean = self.strip_inline(line).lower()
            for pattern, label in SELFKILLERS:
                if re.search(pattern, clean):
                    if self.kind == "base" and label == "comparison to another finding":
                        continue
                    self.warn("self-killer", f"line {i+1}: {label}")

    def check_placeholders(self) -> None:
        for i, line in enumerate(self.r.lines):
            if self.r.in_code[i]:
                continue
            if re.search(r"\b(TODO|TBD|FIXME)\b|\[TBD\]", line):
                self.error("placeholder", f"line {i+1}: unresolved placeholder")
            if "§" in line:
                self.warn("render", f"line {i+1}: contains '§'")
            if re.search(r"</?(br|div|p|span|b|i|u|table|tr|td)\s*/?>", line, re.I):
                self.warn("render", f"line {i+1}: contains raw HTML")

    def check_ids(self) -> None:
        for i, line in enumerate(self.r.lines):
            if self.r.in_code[i] or line.strip().startswith("|"):
                continue
            clean = self.strip_inline(line)
            for m in re.finditer(r"(?<!/)\bF\d{3}\b", clean):
                self.warn("ids", f"line {i+1}: internal ID {m.group(0)!r}")
            for m in re.finditer(r"#\d{5,}", clean):
                self.warn("ids", f"line {i+1}: report/ticket reference {m.group(0)!r}")

    def check_summary(self) -> None:
        bounds = self.r.section("summary")
        if not bounds:
            return
        start, end = bounds
        for line, _level, _text in self.r.headings:
            if line > start and line < end and _level >= 2:
                end = line - 1
                break
        prose = self.r.prose(start, end)
        prose = self.strip_inline(prose)
        prose = "\n".join(l for l in prose.splitlines() if not l.strip().startswith("*"))
        sentences = len(re.findall(r"[.!?](?:\s|$)", prose))
        lo, hi = (4, 20) if self.tier == "full" else (3, 14)
        if sentences < lo or sentences > hi:
            self.warn("summary", f"{sentences} sentences; target {lo}-{hi}")

    def check_impact_language(self) -> None:
        bounds = self.r.section("impact")
        if not bounds:
            return
        start, end = bounds
        prose = self.strip_inline(self.r.prose(start, end)).lower()
        for phrase in WEAK_IMPACT:
            if phrase in prose:
                self.warn("impact", f"weak language {phrase!r} in Impact")

    SYMBOLS = [
        ("\u2014", "em dash"),
        ("\u2013", "en dash"),
        ("\u2192", "arrow"),
        ("\u2190", "arrow"),
        ("\u2022", "bullet symbol"),
        ("\u00a7", "section sign"),
        ("\u2705", "emoji"),
        ("\u274c", "emoji"),
        ("\u26a0", "warning sign"),
    ]

    def check_symbols(self) -> None:
        for i, line in enumerate(self.r.lines):
            if self.r.in_code[i] or line.strip().startswith("|"):
                continue
            for char, name in self.SYMBOLS:
                if char in line:
                    self.warn("style", f"line {i+1}: {name}; use plain punctuation")

    def check_ai_work_signals(self) -> None:
        text = getattr(self.r, "text", "")
        for label, pat in AI_WORK_SIGNALS.items():
            if re.search(pat, text):
                self.error("ai-work", f"AI-work signal ({label}); rewrite in plain human researcher voice")

    def check_caps(self) -> None:
        paragraph: list[str] = []
        def flush():
            if not paragraph:
                return
            text = " ".join(paragraph)
            sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])", text)
            if len(sentences) > 8:
                self.warn("prose", f"paragraph with {len(sentences)} sentences")
            paragraph.clear()

        for i, line in enumerate(self.r.lines):
            if self.r.in_code[i]:
                flush()
                continue
            s = line.strip()
            if (not s or HEADING_RE.match(s) or s.startswith("|") or s.startswith("*")
                    or s.startswith("- ") or s.startswith("---") or re.match(r"^\d+\.\s", s)):
                flush()
                continue
            paragraph.append(s)
            for sent in re.split(r"(?<=[.!?])\s+", s):
                if len(sent.split()) > 40:
                    self.warn("prose", f"line {i+1}: sentence over 40 words")
                    break
        flush()


    # -- severity ----------------------------------------------------------

    @staticmethod
    def cvss_score(vector: str) -> float:
        m = dict(part.split(":", 1) for part in vector.split("/"))
        av = {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.2}[m["AV"]]
        ac = {"L": 0.77, "H": 0.44}[m["AC"]]
        ui = {"N": 0.85, "R": 0.62}[m["UI"]]
        scope = m["S"]
        if scope == "C":
            pr = {"N": 0.85, "L": 0.68, "H": 0.5}[m["PR"]]
        else:
            pr = {"N": 0.85, "L": 0.62, "H": 0.27}[m["PR"]]
        c = {"H": 0.56, "L": 0.22, "N": 0.0}[m["C"]]
        i = {"H": 0.56, "L": 0.22, "N": 0.0}[m["I"]]
        a = {"H": 0.56, "L": 0.22, "N": 0.0}[m["A"]]
        iss = 1 - (1 - c) * (1 - i) * (1 - a)
        if iss <= 0:
            return 0.0
        if scope == "C":
            impact = 7.52 * (iss - 0.029) - 3.25 * (iss - 0.02) ** 15
        else:
            impact = 6.42 * iss
        exploitability = 8.22 * av * ac * pr * ui
        raw = impact + exploitability
        if scope == "C":
            raw *= 1.08
        raw = min(raw, 10.0)
        return math.ceil(raw * 10 - 1e-9) / 10

    def check_cvss(self) -> None:
        vectors = CVSS_RE.findall(self.r.text)
        if not vectors:
            if self.kind == "base" and (re.search(r"\*\*Engagement score:\*\*", self.r.text)
                                        or re.search(r"score\s+\d+(\.\d+)?\s*/\s*10", self.r.text)):
                return
            self.warn("cvss", "no CVSS 3.1 vector found")
            return
        for vec in vectors:
            score = self.cvss_score(vec)
            if f"{score:.1f}" not in self.r.text:
                self.warn("cvss", f"vector {vec} computes {score:.1f}, not found in report")

    # -- output ------------------------------------------------------------

    @staticmethod
    def _emit(items: list[str], label: str, limit: int = 6) -> None:
        seen: dict[str, int] = {}
        totals: dict[str, int] = {}
        for item in items:
            code = item.split(":", 1)[0]
            totals[code] = totals.get(code, 0) + 1
        for item in items:
            code = item.split(":", 1)[0]
            seen[code] = seen.get(code, 0) + 1
            if seen[code] <= limit:
                print(f"{label} {item}")
        for code, total in totals.items():
            if total > limit:
                print(f"       ... {total - limit} more {code}")

    # -- run ---------------------------------------------------------------

    def run(self) -> int:
        self.check_title()
        self.check_headings()
        self.check_required()
        self.check_fences()
        self.check_tables()
        if not self.no_paths:
            self.check_paths()
        self.check_poc()
        self.check_words()
        self.check_selfkillers()
        self.check_placeholders()
        self.check_ids()
        self.check_summary()
        self.check_impact_language()
        self.check_symbols()
        self.check_ai_work_signals()
        self.check_caps()
        self.check_cvss()

        self._emit(self.errors, "ERROR")
        self._emit(self.warnings, "WARN ")
        print(f"\n{len(self.errors)} errors, {len(self.warnings)} warnings")
        if self.errors or (self.strict and self.warnings):
            return 1
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Lint a HackerOne report.")
    parser.add_argument("report", type=Path)
    parser.add_argument("--package", type=Path, default=None)
    parser.add_argument("--tier", choices=("auto", "full", "quick"), default="auto")
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    parser.add_argument("--no-paths", action="store_true", help="skip path resolution (templates, examples)")
    parser.add_argument("--kind", choices=("auto", "base", "submission"), default="auto",
                        help="base = report-director source report; submission = derived HackerOne report")
    args = parser.parse_args()

    if not args.report.is_file():
        print(f"ERROR  report not found: {args.report}", file=sys.stderr)
        return 2
    text = args.report.read_text(encoding="utf-8")
    report = Report(text, args.report)
    package = args.package or args.report.parent

    kind = detect_kind(text) if args.kind == "auto" else args.kind
    if kind == "base":
        print(f"Linting {args.report} (base report, 20 sections)\n")
        return Linter(report, package, "full", args.strict, args.no_paths, kind=kind).run()

    tier = args.tier
    if tier == "auto":
        tier = "full" if report.section("proof of concept") else "quick"

    print(f"Linting {args.report} ({tier} tier)\n")
    return Linter(report, package, tier, args.strict, args.no_paths, kind=kind).run()


if __name__ == "__main__":
    sys.exit(main())

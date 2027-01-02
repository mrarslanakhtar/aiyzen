#!/usr/bin/env python3
"""Lint a Bugcrowd report for structure, VRT/priority, evidence, and tone.

Usage:
    python3 check_report.py <slug>_p<sev>.md
    python3 check_report.py <slug>_p<sev>.md --package .
    python3 check_report.py <slug>_p<sev>.md --tier quick
    python3 check_report.py <slug>_p<sev>.md --no-paths

Exits 1 on errors. Warnings do not fail unless --strict is set.
No third-party dependencies.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path

EXTERNAL_PREFIXES = ("evidence/", "logs/", "poc/", "screenshots/", "repro/", "reference/", "attachments/")
KNOWN_FILES = ("README.md", "SHA256SUMS.txt")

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

BASE_SECTIONS = [
    "tldr", "technical summary", "timeline", "affected scope", "attack path",
    "root cause", "impact", "business impact by exposure", "severity",
    "requirements", "evidence", "controls", "detection and monitoring",
    "remediation plan", "regression test specification",
    "indicators of compromise", "cleanup statement",
    "methodology and constraints", "glossary", "source",
]

# Metadata fields of a base report. Each one must be its own Markdown list item
# so every renderer keeps one field per line instead of collapsing them into one
# paragraph.
BASE_META_FIELDS = (
    "Finding", "Affected asset", "Class", "Severity",
    "CVSS 3.1", "Engagement score", "Verification", "Report date", "Prepared for",
)


def detect_kind(text: str) -> str:
    """A base report carries the TLDR and Technical summary headings; a derived
    Bugcrowd submission does not. The two shapes have different required sections."""
    low = text.lower()
    if "## tldr" in low and "## technical summary" in low:
        return "base"
    return "submission"


REQUIRED_FULL = [
    "summary", "target", "expected", "actual", "root cause", "steps to reproduce",
    "impact", "remediation",
]
REQUIRED_QUICK = ["summary", "target", "expected", "actual", "steps to reproduce", "impact", "remediation"]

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

CVSS_RE = re.compile(r"AV:[NALP]/AC:[LH]/PR:[NLH]/UI:[NR]/S:[UC]/C:[NLH]/I:[NLH]/A:[NLH]")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
FENCE_RE = re.compile(r"^```(.*)$")
BACKTICK_RE = re.compile(r"`([^`\n]+)`")


class Report:
    def __init__(self, text: str, path: Path):
        self.text = text
        self.path = path
        self.lines = text.splitlines()
        self.in_code, self.fence_opens = self._code_mask()
        self.headings = self._headings()
        self.title = self._title()

    def _code_mask(self):
        mask, opens, inside = [], set(), False
        for i, line in enumerate(self.lines):
            if FENCE_RE.match(line):
                mask.append(True)
                if not inside:
                    opens.add(i)
                inside = not inside
            else:
                mask.append(inside)
        return mask, opens

    def _headings(self):
        out = []
        for i, line in enumerate(self.lines):
            if self.in_code[i]:
                continue
            m = HEADING_RE.match(line)
            if m:
                out.append((i + 1, len(m.group(1)), m.group(2).strip()))
        return out

    def _title(self):
        for line in self.lines:
            if not line.strip():
                continue
            m = HEADING_RE.match(line)
            if m and len(m.group(1)) == 1:
                return m.group(2).strip()
            return ""
        return ""

    def top_sections(self):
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
                 no_paths: bool, kind: str = "submission"):
        self.r = report
        self.kind = kind
        self.package = package
        self.tier = tier
        self.strict = strict
        self.no_paths = no_paths
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, code, msg):
        self.errors.append(f"{code}: {msg}")

    def warn(self, code, msg):
        self.warnings.append(f"{code}: {msg}")

    # -- structure ---------------------------------------------------------

    def check_title(self):
        title = self.r.title
        if not title:
            self.error("title", "no H1 title found")
            return
        n = len(title)
        if n > 300:
            self.error("title", f"{n} characters (max 300)")
        elif n < 40:
            self.warn("title", f"{n} characters; likely missing impact or worst case")
        if ">" in title:
            self.error("title", "contains '>' (breaks rendering in some clients)")
        if "?" in title:
            self.warn("title", "contains a question mark")
        if re.search(r"\bP[1-5]\b", title):
            self.warn("title", "contains a P-level")
        if re.search(r"\b(Critical|High|Medium|Low)\b", title, re.I):
            self.warn("title", "contains a severity word")
        if re.search(r"\b(could|may|might|potentially|possibly)\b", title, re.I):
            self.warn("title", "contains hedging language")

    def check_headings(self):
        if not self.r.headings:
            self.error("headings", "no headings found")
            return
        levels = [h[1] for h in self.r.headings]
        for i in range(1, len(levels)):
            if levels[i] > levels[i - 1] + 1:
                self.error("headings", f"line {self.r.headings[i][0]}: H{levels[i]} after H{levels[i-1]}")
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
        for line, _level, title in self.r.top_sections():
            j = line - 2
            while j >= 0 and not self.r.lines[j].strip():
                j -= 1
            if j >= 0 and self.r.lines[j].strip() != "---":
                self.warn("headings", f"line {line}: no '---' before section {title!r}")

    def check_required(self):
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

    def check_metadata(self):
        text = self.r.text
        if self.kind == "base":
            if not re.search(r"\*\*Finding:\*\*", text):
                self.error("metadata", "missing **Finding:** line")
            if not re.search(r"\*\*Affected asset:\*\*", text):
                self.error("metadata", "missing **Affected asset:** line")
            if not re.search(r"\*\*Severity:\*\*", text):
                self.error("metadata", "missing **Severity:** line")
            scoring = (re.search(r"\*\*CVSS 3\.1:\*\*", text)
                       or re.search(r"\*\*Engagement score:\*\*", text)
                       or re.search(r"\*\*Severity:\*\*[^\n]*score\s+\d+(\.\d+)?\s*/\s*10", text))
            if not scoring:
                self.error("metadata", "missing a scoring line: CVSS 3.1, Engagement score, or 'score N / 10' in Severity")
            # One metadata field per line, as a Markdown list item: consecutive
            # plain lines collapse into one paragraph when rendered. Keep the
            # block to 6 bullets or fewer.
            meta_lines = 0
            for i, line in enumerate(self.r.lines, 1):
                if re.match(r"^##\s+", line):
                    break
                if self.r.in_code[i - 1]:
                    continue
                found = [f for f in BASE_META_FIELDS
                         if re.search(rf"\*\*{re.escape(f)}:\*\*", line)]
                if found:
                    meta_lines += 1
                if len(found) > 1:
                    self.error("metadata", f"line {i}: metadata fields share one line ({', '.join(found)}); put one field per line")
                elif found and not re.match(r"^\s*[-*+]\s+\*\*", line):
                    self.error("metadata", f"line {i}: **{found[0]}:** must be a Markdown list item on its own line")
            if meta_lines > 6:
                self.error("metadata", f"metadata block has {meta_lines} field lines; keep to at most 6 bullets (merge Class into Severity and Report date with Prepared for)")
            return
        target = re.search(r"\*\*Target:\*\*\s*([^\n]+)", text)
        vrt = re.search(r"\*\*VRT:\*\*\s*([^\n]+)", text)
        sev = re.search(r"\*\*Severity:\*\*\s*([^\n]+)", text)
        if not target:
            self.error("metadata", "missing **Target:** line")
        if not vrt:
            self.error("metadata", "missing **VRT:** line")
        if not sev:
            self.error("metadata", "missing **Severity:** line")
            return
        sev_level = re.search(r"\bP([1-5])\b", sev.group(1))
        if not sev_level:
            self.error("metadata", "Severity line has no P1-P5 level")
        if vrt:
            default = re.search(r"default\s+P([1-5])", vrt.group(1), re.I)
            if default and sev_level and default.group(1) != sev_level.group(1):
                names = " ".join(t.lower() for _l, _lv, t in self.r.top_sections())
                if "severity rationale" not in names:
                    self.error(
                        "vrt",
                        f"VRT default P{default.group(1)} differs from severity P{sev_level.group(1)}; add a Severity Rationale section",
                    )

    def check_fences(self):
        fences = [i + 1 for i, line in enumerate(self.r.lines) if FENCE_RE.match(line)]
        if len(fences) % 2:
            self.error("fences", f"odd number of code fences ({len(fences)})")
        for i in self.r.fence_opens:
            m = FENCE_RE.match(self.r.lines[i])
            if m and not m.group(1).strip():
                self.warn("fences", f"line {i+1}: fence has no language tag")

    def check_tables(self):
        block = []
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

    def resolve(self, token):
        token = token.strip().rstrip(".,;:")
        token = re.sub(r":\d[\d,\-]*$", "", token)
        if not token or any(ch in token for ch in "*…<>=") or " " in token:
            return True
        if token in KNOWN_FILES or re.search(r"_p[1-5]\.md$", token):
            return True
        if not token.startswith(EXTERNAL_PREFIXES):
            return True
        return (self.package / token).exists()

    def check_paths(self):
        for i, line in enumerate(self.r.lines):
            if self.r.in_code[i]:
                continue
            for token in BACKTICK_RE.findall(line):
                if not self.resolve(token):
                    self.error("paths", f"line {i+1}: unresolved path `{token}`")

    # -- steps -------------------------------------------------------------

    def steps_bounds(self):
        for key in ("steps to reproduce", "reproduction", "proof of concept"):
            found = self.r.section(key)
            if found:
                return found
        return None

    def check_steps(self):
        bounds = self.steps_bounds()
        if not bounds:
            return
        start, end = bounds
        body = "\n".join(self.r.lines[i] for i in range(start, end) if not self.r.in_code[i])
        for p in EXTERNAL_PREFIXES:
            if p in body:
                self.error("steps", f"steps reference `{p}`; they must be self-contained")
        steps = [
            (line, text)
            for line, level, text in self.r.headings
            if level >= 3 and text.lower().startswith("step") and start <= line <= end
        ]
        if not steps:
            self.warn("steps", "no '### Step NN' headings found")
        for idx, (line, text) in enumerate(steps):
            stop = steps[idx + 1][0] if idx + 1 < len(steps) else end
            chunk = "\n".join(self.r.lines[line - 1:stop - 1])
            setup = bool(re.search(r"prepare|install|prerequisite|setup|environment|login|login", text, re.I))
            if "**Proves:**" not in chunk:
                if setup:
                    continue
                self.error("steps", f"line {line}: step {text!r} has no '**Proves:**'")
                continue
            proves = chunk.split("**Proves:**", 1)[1].split("\n\n", 1)[0]
            if len(re.findall(r"[.!?](?:\s|$)", proves)) < 2:
                self.warn("steps", f"line {line}: 'Proves:' has fewer than 2 sentences")
            if "```" not in chunk and not setup:
                self.warn("steps", f"line {line}: step {text!r} has no expected-output block")
        if not re.search(r"control|negative", body, re.I):
            self.warn("steps", "no negative control mentioned")

    # -- prose -------------------------------------------------------------

    def strip_inline(self, text):
        return re.sub(r"`[^`\n]*`", "", text)

    def check_words(self):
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

    def check_forbidden_sections(self):
        # The standard forbids self-killer sections outright: a report must not
        # carry a "what is not claimed" or duplicate-differentiation section.
        # Phrase-level self-killers are warnings; a whole section is an error.
        import re as _re
        pat = _re.compile(r'^#{1,6}\s+.*(what is not claimed|not claimed|duplicate differentiation|duplicate differentiation|dedup differentiation).*$', _re.I)
        for i, line in enumerate(self.r.lines):
            if pat.match(line):
                self.error("sections", f"line {i+1}: forbidden self-killer section {line.strip()!r}; move the negative checks to the engine ledger")

    def check_selfkillers(self):
        for i, line in enumerate(self.r.lines):
            if self.r.in_code[i] or line.strip().startswith("|"):
                continue
            clean = self.strip_inline(line).lower()
            for pattern, label in SELFKILLERS:
                if re.search(pattern, clean):
                    if self.kind == "base" and label == "comparison to another finding":
                        continue
                    self.warn("self-killer", f"line {i+1}: {label}")

    def check_placeholders(self):
        for i, line in enumerate(self.r.lines):
            if self.r.in_code[i]:
                continue
            if re.search(r"\b(TODO|TBD|FIXME)\b|\[TBD\]", line):
                self.error("placeholder", f"line {i+1}: unresolved placeholder")
            if "§" in line:
                self.warn("render", f"line {i+1}: contains '§'")
            if re.search(r"</?(br|div|p|span|b|i|u|table|tr|td)\s*/?>", line, re.I):
                self.warn("render", f"line {i+1}: contains raw HTML")

    def check_ids(self):
        for i, line in enumerate(self.r.lines):
            if self.r.in_code[i] or line.strip().startswith("|"):
                continue
            clean = self.strip_inline(line)
            for m in re.finditer(r"(?<!/)\bF\d{3}\b", clean):
                self.warn("ids", f"line {i+1}: internal ID {m.group(0)!r}")
            for m in re.finditer(r"#\d{5,}", clean):
                self.warn("ids", f"line {i+1}: ticket reference {m.group(0)!r}")

    def check_summary(self):
        bounds = self.r.section("summary")
        if not bounds:
            return
        start, end = bounds
        for line, _level, _text in self.r.headings:
            if line > start and line < end and _level >= 2:
                end = line - 1
                break
        prose = self.strip_inline(self.r.prose(start, end))
        prose = "\n".join(l for l in prose.splitlines() if not l.strip().startswith("*"))
        sentences = len(re.findall(r"[.!?](?:\s|$)", prose))
        lo, hi = (4, 20) if self.tier == "full" else (3, 14)
        if sentences < lo or sentences > hi:
            self.warn("summary", f"{sentences} sentences; target {lo}-{hi}")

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

    def check_symbols(self):
        for i, line in enumerate(self.r.lines):
            if self.r.in_code[i] or line.strip().startswith("|"):
                continue
            for char, name in self.SYMBOLS:
                if char in line:
                    self.warn("style", f"line {i+1}: {name}; use plain punctuation")

    def check_impact_language(self):
        bounds = self.r.section("impact")
        if not bounds:
            return
        start, end = bounds
        prose = self.strip_inline(self.r.prose(start, end)).lower()
        for phrase in WEAK_IMPACT:
            if phrase in prose:
                self.warn("impact", f"weak language {phrase!r} in Impact")

    def check_caps(self):
        paragraph = []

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
    def cvss_score(vector):
        m = dict(part.split(":", 1) for part in vector.split("/"))
        av = {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.2}[m["AV"]]
        ac = {"L": 0.77, "H": 0.44}[m["AC"]]
        ui = {"N": 0.85, "R": 0.62}[m["UI"]]
        scope = m["S"]
        pr = {"N": 0.85, "L": 0.68, "H": 0.5}[m["PR"]] if scope == "C" else {"N": 0.85, "L": 0.62, "H": 0.27}[m["PR"]]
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

    def check_cvss(self):
        vectors = CVSS_RE.findall(self.r.text)
        if not vectors:
            # P-level only is the house format; CVSS is optional.
            return
        for vec in vectors:
            score = self.cvss_score(vec)
            if f"{score:.1f}" not in self.r.text:
                self.warn("cvss", f"vector {vec} computes {score:.1f}, not found in report")

    # -- description and semantic validity --------------------------------

    def check_description(self):
        """Validate the submission description (DESCRIPTION_25K.md) if present."""
        if getattr(self, "kind", "submission") == "base":
            return
        path = self.package / "DESCRIPTION_25K.md"
        if not path.is_file():
            self.warn("description", "DESCRIPTION_25K.md not found in package")
            return
        try:
            text = path.read_text(encoding="utf-8")
        except Exception as exc:
            self.error("description", f"cannot read DESCRIPTION_25K.md: {exc}")
            return
        n = len(text)
        if n > 25000:
            self.error("description", f"{n} characters; the Bugcrowd limit is 25000")
        elif n > 24800:
            self.warn("description", f"{n} characters; close to the 25000 limit")
        elif n < 3000:
            self.warn("description", f"{n} characters; unusually short for a submission")
        first = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
        if first and not first.lower().startswith("# summary"):
            self.warn("description", "should start at '# Summary'; the title and metadata are separate Bugcrowd fields")
        if re.search(r"\*\*(Target|VRT|Severity):\*\*", text):
            self.warn("description", "contains metadata lines; keep them in README.md, not the description")
        for line in text.splitlines():
            for token in BACKTICK_RE.findall(line):
                if any(token.startswith(p) for p in ("logs/", "poc/", "audit/", "evidence/", "attachments/", "screenshots/", "repro/")):
                    self.error("description", f"external path {token!r} in description; inline the value")
        low = text.lower()
        for phrase in ("here is", "picture", "the order matters", "read it top to bottom", "let me", "imagine"):
            if re.search(rf"\b{re.escape(phrase)}\b", low):
                self.warn("description", f"conversational opener {phrase!r}; start with the finding")
        for word in STRONG_WORDS:
            if re.search(rf"\b{re.escape(word)}\b", text, re.I):
                self.error("description", f"replace AI or filler word {word!r}")
        for char, name in self.SYMBOLS:
            if char in text:
                self.warn("description", f"contains {name}; use plain punctuation")
        from collections import Counter
        tallies = re.findall(r"\b\d+\s+of\s+\d+\b", text)
        for phrase, count in Counter(tallies).items():
            if count > 8:
                self.warn("description", f"tally {phrase!r} repeated {count} times; check duplication")

    def check_semantic_hints(self):
        """Heuristics from the validity gate; warn, never block."""
        text = self.r.text
        low = text.lower()
        if "original_amount" in text and re.search(r"original_amount[^.\n]{0,50}(requested|asked|what was asked|what we asked)", text, re.I):
            self.warn("semantics", "original_amount is the amount including fees or the initial amount before conversion, not the requested amount; quote the field definition")
        if re.search(r"Business Logic Errors", text):
            self.warn("semantics", "`Business Logic Errors` is not a category in the current VRT release; pick a real variant or state the closest parent")
        if re.search(r"\b\d+\.\d{3,}\b", text) and re.search(r"round|sub-cent|subcent", low):
            self.warn("semantics", "3-decimal amounts may be out of spec for a 2-decimal currency; confirm the input is valid before calling the rounding a defect")
        if re.search(r"immortal|expiry|expires|expired", low) and not re.search(r"fresh|minted|created in|newly created", low):
            self.warn("semantics", "lifecycle claim without a fresh-object test; confirm on a freshly created object, not a seeded demo fixture")
        if re.search(r"vary:\s*origin|access-control-allow-origin", low) and "vary" not in low:
            pass
        for label, pat in AI_WORK_SIGNALS.items():
            if re.search(pat, text):
                self.error("ai-work", f"AI-work signal ({label}); rewrite in plain human researcher voice")

    # -- output ------------------------------------------------------------

    @staticmethod
    def _emit(items, label, limit=6):
        totals = {}
        for item in items:
            code = item.split(":", 1)[0]
            totals[code] = totals.get(code, 0) + 1
        seen = {}
        for item in items:
            code = item.split(":", 1)[0]
            seen[code] = seen.get(code, 0) + 1
            if seen[code] <= limit:
                print(f"{label} {item}")
        for code, total in totals.items():
            if total > limit:
                print(f"       ... {total - limit} more {code}")

    def run(self):
        self.check_title()
        self.check_headings()
        self.check_required()
        self.check_metadata()
        self.check_fences()
        self.check_tables()
        if not self.no_paths:
            self.check_paths()
        self.check_steps()
        self.check_words()
        self.check_selfkillers()
        self.check_forbidden_sections()
        self.check_placeholders()
        self.check_ids()
        self.check_summary()
        self.check_impact_language()
        self.check_symbols()
        self.check_caps()
        self.check_cvss()
        self.check_description()
        self.check_semantic_hints()
        self._emit(self.errors, "ERROR")
        self._emit(self.warnings, "WARN ")
        print(f"\n{len(self.errors)} errors, {len(self.warnings)} warnings")
        if self.errors or (self.strict and self.warnings):
            return 1
        return 0


def main():
    parser = argparse.ArgumentParser(description="Lint a Bugcrowd report.")
    parser.add_argument("report", type=Path)
    parser.add_argument("--package", type=Path, default=None)
    parser.add_argument("--tier", choices=("auto", "full", "quick"), default="auto")
    parser.add_argument("--kind", choices=("auto", "base", "submission"), default="auto",
                        help="base = report-director source report (20 sections); submission = derived Bugcrowd report")
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    parser.add_argument("--no-paths", action="store_true", help="skip path resolution")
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
        tier = "full" if report.section("steps to reproduce") else "quick"
    print(f"Linting {args.report} ({tier} tier)\n")
    return Linter(report, package, tier, args.strict, args.no_paths, kind=kind).run()


if __name__ == "__main__":
    sys.exit(main())

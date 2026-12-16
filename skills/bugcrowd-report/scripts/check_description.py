#!/usr/bin/env python3
"""Lint the Bugcrowd description derived from a base report.

The base report is authored by `report-director` and has no length limit. This
linter checks the description paste body only:
`bugcrowd_description_<slug>_p<sev>.md`. The Bugcrowd form HARD LIMIT is 25,000
characters (error above it); the working band is 24,100-24,500, kept as a
cautionary buffer for manual pre-filing edits (outside the band is a warning,
not a blocker). Any body that starts at "# Summary" is also accepted.

Usage:
    python3 check_description.py 10_reports/03_x_p2/bugcrowd_description_x_p2.md
    python3 check_description.py 10_reports/03_x_p2/bugcrowd_description_x_p2.md --package 10_reports/03_x_p2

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
KNOWN_FILES = ("REPORT.md", "README.md", "SHA256SUMS.txt")

# The gold spine is the filed P1 report: a description body that starts at
# "# Summary". Required sections are the ones in that body. "# Bounty request"
# is optional. Negative checks (what is NOT claimed, duplicate differentiation)
# are self-killers and are FORBIDDEN in the body; they live in the engine ledger
# and the README filing notes, never in the report.
REQUIRED_FULL = [
    "summary", "target", "steps to reproduce", "impact", "remediation",
]
REQUIRED_QUICK = ["summary", "target", "steps to reproduce", "impact", "remediation"]

# Headings that must never appear in the report body (operator standard).
FORBIDDEN_SECTION_RE = re.compile(
    r"^#{1,6}\s+.*(what is not claimed|not claimed|duplicate differentiation|"
    r"dedup differentiation|duplicate analysis|oos rebuttal).*$",
    re.I,
)

# The description is the only capped file; the base report is unlimited.
DESCRIPTION_MAX = 25000  # platform hard cap
DESCRIPTION_TARGET = (24100, 24500)  # operator cautionary band, leaves headroom for manual edits
DESCRIPTION_CANDIDATES = (
    "DESCRIPTION.md",
    "description.md",
    "bugcrowd_description.md",
    "DESCRIPTION_25K.md",
    "description_25k.md",
)
DESCRIPTION_GLOB = "bugcrowd_description*.md"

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
    # hedge words — confidence: replace with assertive proof voice ("I proved / is"),
    # never hedge the finding. (Remediation suggestions are the one place a soft
    # "could" is acceptable; the warning is guidance, not a hard error.)
    "might", "could", "would", "seems", "arguably", "somewhat", "maybe",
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
        self.body_only = False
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
                text = m.group(2).strip()
                # A Bugcrowd description body starts at "# Summary". The title
                # and metadata are separate Bugcrowd fields, so no report title
                # is present in the body.
                if text.lower().startswith("summary"):
                    self.body_only = True
                    return ""
                return text
            return ""
        return ""

    def top_sections(self):
        h1 = [h for h in self.headings if h[1] == 1]
        if self.body_only:
            return h1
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
    def __init__(self, report: Report, package: Path, tier: str, strict: bool, no_paths: bool):
        self.r = report
        self.package = package
        self.tier = tier
        self.strict = strict
        self.no_paths = no_paths
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.flags: list[str] = []  # operator-only notes; never block, never demand an edit

    def error(self, code, msg):
        self.errors.append(f"{code}: {msg}")

    def warn(self, code, msg):
        self.warnings.append(f"{code}: {msg}")

    def flag(self, code, msg):
        # Operator-only observation. The writer agent does not act on it unless
        # the operator gives an explicit directive to adjust.
        self.flags.append(f"{code}: {msg}")

    # -- structure ---------------------------------------------------------

    def check_title(self):
        title = self.r.title
        if self.r.body_only:
            # Description body: the title is a separate Bugcrowd form field.
            return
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
                self.warn("headings", f"line {self.r.headings[i][0]}: H{levels[i]} after H{levels[i-1]}")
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
        required = REQUIRED_FULL if self.tier == "full" else REQUIRED_QUICK
        names = " ".join(t.lower() for _l, _lv, t in self.r.top_sections())
        for item in required:
            if item not in names:
                self.error("sections", f"missing required section containing {item!r}")

    def check_forbidden_sections(self):
        # The operator standard forbids self-killer sections outright: a report
        # must not carry "what is not claimed" or duplicate differentiation.
        # Those negative checks belong in the engine ledger and README notes.
        for i, line in enumerate(self.r.lines):
            if self.r.in_code[i]:
                continue
            if FORBIDDEN_SECTION_RE.match(line):
                self.error(
                    "sections",
                    f"line {i+1}: forbidden self-killer section {line.strip()!r}; "
                    "move negative and duplicate checks to the engine ledger and README",
                )

    def check_metadata(self):
        text = self.r.text
        target = re.search(r"\*\*Target:\*\*\s*([^\n]+)", text)
        vrt = re.search(r"\*\*VRT:\*\*\s*([^\n]+)", text)
        sev = re.search(r"\*\*Severity:\*\*\s*([^\n]+)", text)
        if self.r.body_only and not (target or vrt or sev):
            # Description body: metadata is a separate Bugcrowd form field.
            return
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
        if token in KNOWN_FILES:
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
        # Figure embeds are presentation, not reproduction dependencies.
        body = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", body)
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
            if self.r.in_code[i] or line.strip().startswith("|"):
                continue
            clean = self.strip_inline(line).lower()
            for word in STRONG_WORDS:
                if re.search(rf"\b{re.escape(word)}\b", clean):
                    self.error("voice", f"line {i+1}: replace {word!r}")
            for word in WEAK_WORDS:
                if re.search(rf"\b{re.escape(word)}\b", clean):
                    self.warn("voice", f"line {i+1}: consider replacing {word!r}")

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
        lo, hi = (8, 14) if self.tier == "full" else (6, 10)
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
            if not s or HEADING_RE.match(s) or s.startswith("|") or s.startswith("*") or s.startswith("---"):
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

    def _description_path(self):
        """Return the description file path, or the current file if it is one.

        The description is the capped file: it starts at "# Summary" (body-only)
        or uses an explicit DESCRIPTION name. A base-style report with a title
        and metadata is not the description. Only the description is capped.
        """
        if self.r.body_only:
            return self.r.path
        if self.r.path.name in DESCRIPTION_CANDIDATES or self.r.path.name.startswith("bugcrowd_description"):
            return self.r.path
        for name in DESCRIPTION_CANDIDATES:
            candidate = self.package / name
            if candidate.is_file():
                return candidate
        for candidate in sorted(self.package.glob(DESCRIPTION_GLOB)):
            if candidate.is_file():
                return candidate
        for candidate in sorted(self.package.glob("*submission_file*.md")):
            if candidate == self.r.path:
                continue
            try:
                first = next(
                    (ln.strip() for ln in candidate.read_text(encoding="utf-8").splitlines() if ln.strip()),
                    "",
                )
            except Exception:
                continue
            if first.lower().startswith("# summary"):
                return candidate
        return None

    def check_description(self):
        """Apply the Bugcrowd description cap to the DESCRIPTION file only."""
        path = self._description_path()
        if path is None:
            self.warn(
                "description",
                "no Bugcrowd description file (DESCRIPTION.md) found; "
                "the full report has no length cap",
            )
            return
        try:
            text = path.read_text(encoding="utf-8")
        except Exception as exc:
            self.error("description", f"cannot read {path.name}: {exc}")
            return
        n = len(text)
        if n > DESCRIPTION_MAX:
            self.error(
                "description",
                f"{n} characters; the Bugcrowd description cap is {DESCRIPTION_MAX}",
            )
        elif n < DESCRIPTION_TARGET[0]:
            self.flag(
                "length",
                f"{n} characters; below the {DESCRIPTION_TARGET[0]}-{DESCRIPTION_TARGET[1]} cautionary band, still under the {DESCRIPTION_MAX} hard cap. Operator note only: adjust if the operator directs, otherwise leave as is.",
            )
        elif n > DESCRIPTION_TARGET[1]:
            self.flag(
                "length",
                f"{n} characters; above the {DESCRIPTION_TARGET[1]} cautionary band, still under the {DESCRIPTION_MAX} hard cap. Operator note only: adjust if the operator directs, otherwise leave as is.",
            )
        first = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
        if first and not first.lower().startswith("# summary"):
            self.warn("description", "should start at '# Summary'; the title and metadata are separate Bugcrowd fields")
        if re.search(r"\*\*(Target|VRT|Severity):\*\*", text):
            self.warn("description", "contains metadata lines; keep them in the full report, not the description")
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
        self.check_forbidden_sections()
        self.check_metadata()
        self.check_fences()
        self.check_tables()
        if not self.no_paths:
            self.check_paths()
        self.check_steps()
        self.check_words()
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
        self._emit(self.flags, "FLAG ")
        print(
            f"\n{len(self.errors)} errors, {len(self.warnings)} warnings, "
            f"{len(self.flags)} operator flags"
        )
        if self.errors or (self.strict and self.warnings):
            return 1
        return 0


def main():
    parser = argparse.ArgumentParser(description="Lint a Bugcrowd report.")
    parser.add_argument("report", type=Path)
    parser.add_argument("--package", type=Path, default=None)
    parser.add_argument("--tier", choices=("auto", "full", "quick"), default="auto")
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    parser.add_argument("--no-paths", action="store_true", help="skip path resolution")
    args = parser.parse_args()

    if not args.report.is_file():
        print(f"ERROR  report not found: {args.report}", file=sys.stderr)
        return 2
    text = args.report.read_text(encoding="utf-8")
    report = Report(text, args.report)
    package = args.package or args.report.parent
    tier = args.tier
    if tier == "auto":
        tier = "full" if report.section("steps to reproduce") else "quick"
    print(f"Linting {args.report} ({tier} tier)\n")
    return Linter(report, package, tier, args.strict, args.no_paths).run()


if __name__ == "__main__":
    sys.exit(main())

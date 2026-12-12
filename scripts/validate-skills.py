#!/usr/bin/env python3
"""Validate AIYZEN skills: frontmatter, required sections, tool references, bash syntax.

Exit code 0 = all good. Run from repo root or anywhere.
"""
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

REQUIRED_SECTIONS = ["MISSION", "IRON RULES", "DEPTH CONTRACT", "OUTPUT"]
GATE_MARKERS = ("GATES", "SEVERITY")

# Tools that must be resolvable when a skill names them in a table/command.
KNOWN_TOOLS = """
theHarvester spiderfoot holehe maigret blackbird sherlock ghunt h8mail social-analyzer
dnstwist s3scanner cloud_enum socialscan nexfil instaloader censys photon metagoofil
recon-ng exiftool usufy.py mailfy.py searchfy.py phonefy.py
httpx dnsx tlsx asnmap cdncheck mapcidr naabu uncover urlfinder subfinder amass assetfinder
chaos findomain dnsgen alterx puredns shuffledns massdns
gau waybackurls waymore waybackpack subjs getJS katana hakrawler gospider cariddi meg
feroxbuster gobuster dirsearch
jsluice jsmine LinkFinder SecretFinder xnLinkFinder mantra JSA trufflehog gitleaks
gitjacker git-dumper apkleaks noseyparker shhgit
unwebpack-sourcemap sourcemapper js-beautify synchrony webcrack retire
uro anew qsreplace unfurl kxss nomore403 kr favirecon webanalyze ppfuzz
h2csmuggler smuggler sstimap ssrfmap oralyzer graphw00f corsy nuclei dalfox interactsh-client
""".split()


def skill_files():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return sorted(glob.glob(os.path.join(root, "skills", "*", "SKILL.md")))


def check_frontmatter(text, path, errors):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        errors.append(f"{path}: missing YAML frontmatter")
        return
    body = m.group(1)
    for key in ("name", "description"):
        if not re.search(rf"^{key}:", body, re.M):
            errors.append(f"{path}: frontmatter missing {key}")
    name = re.search(r"^name: (.+)$", body, re.M)
    if name and name.group(1).strip() != os.path.basename(os.path.dirname(path)):
        errors.append(f"{path}: name {name.group(1).strip()} != directory")


def is_imported(text):
    return "aiyzen-exhaustion-overlay:start" in text or "aiyzen: imported" in text


def check_sections(text, path, errors):
    if is_imported(text):
        checks = (
            ("## AIYZEN EXHAUSTION OVERLAY", text),
            ("### Evidence contract", text),
            ("<!-- upstream-body:start -->", text),
            ("exhaustion contract", text.lower()),
        )
        for marker, haystack in checks:
            if marker not in haystack:
                errors.append(f"{path}: imported skill missing {marker}")
        return
    for sec in REQUIRED_SECTIONS:
        if sec not in text:
            errors.append(f"{path}: missing section {sec}")
    if not any(g in text for g in GATE_MARKERS):
        errors.append(f"{path}: no GATES/SEVERITY block")


def check_tools(text, path, warnings):
    for tool in KNOWN_TOOLS:
        if re.search(rf"(?<![\w.-]){re.escape(tool)}(?![\w.-])", text):
            if shutil.which(tool) is None:
                warnings.append(f"{path}: references {tool} but it is not on PATH")


def check_bash(text, path, errors, warnings):
    imported = is_imported(text)
    for i, block in enumerate(re.findall(r"```bash\n(.*?)```", text, re.S)):
        with tempfile.NamedTemporaryFile("w", suffix=".sh", delete=False) as fh:
            fh.write(block)
            tmp = fh.name
        try:
            res = subprocess.run(["bash", "-n", tmp], capture_output=True, text=True)
            if res.returncode != 0:
                first = res.stderr.strip().splitlines()[0] if res.stderr.strip() else "?"
                msg = f"{path}: bash block #{i + 1} syntax error: {first}"
                # imported forwards keep upstream illustrative blocks; warn, do not fail CI
                (warnings if imported else errors).append(msg)
        finally:
            os.unlink(tmp)


def check_references(text, path, names, errors):
    """Every skill named in a routing table or a handoff must exist."""
    # routing rows: | gap | `skill` |
    for row in re.findall(r"^\|.*\|\s*`([a-z0-9][a-z0-9-]+)`\s*\|\s*$", text, re.M):
        if row not in names:
            errors.append(f"{path}: routing row names missing skill `{row}`")
    # any hunt-* token must exist, wherever it appears
    for tok in set(re.findall(r"`(hunt-[a-z0-9-]+)`", text)):
        if tok not in names:
            errors.append(f"{path}: references missing skill `{tok}`")


def check_planner(text, path, errors):
    if "ROUTING AND BOUNDARY" in text and "Planner output" not in text:
        errors.append(f"{path}: routing block without a Planner output line")


def check_description(fm_desc, path, seen, errors):
    if not fm_desc:
        errors.append(f"{path}: empty description")
        return
    if len(fm_desc) > 1024:
        errors.append(f"{path}: description longer than 1024 chars")
    if "\n" in fm_desc:
        errors.append(f"{path}: description contains a newline")
    if fm_desc in seen:
        errors.append(f"{path}: duplicate description (also {seen[fm_desc]})")
    else:
        seen[fm_desc] = path


def description_of(text):
    m = re.search(r'^description:\s*"?(.*?)"?\s*$', text, re.M)
    return m.group(1) if m else ""


def main():
    errors, warnings = [], []
    files = skill_files()
    if not files:
        print("no skills found", file=sys.stderr)
        return 2
    names = {os.path.basename(os.path.dirname(p)) for p in files}
    seen_desc = {}
    for path in files:
        text = open(path).read()
        check_frontmatter(text, path, errors)
        check_sections(text, path, errors)
        check_tools(text, path, warnings)
        check_bash(text, path, errors, warnings)
        check_references(text, path, names, errors)
        check_planner(text, path, errors)
        check_description(description_of(text), path, seen_desc, errors)
    imported = sum(1 for p in files if is_imported(open(p).read()))
    for w in warnings:
        print("WARN", w)
    for e in errors:
        print("FAIL", e)
    print(
        f"skills={len(files)} native={len(files) - imported} imported={imported} "
        f"errors={len(errors)} warnings={len(warnings)}"
    )
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Import selected skills from uphiago/recon-skills into the arsenal.

Usage:
  python3 scripts/import_recon_skills.py --src /path/to/recon-skills

Adds a provenance frontmatter, an exhaustion overlay and the filing rule.
Re-running refreshes the overlay and keeps the upstream body.
"""
import argparse
import os
import re
import subprocess

MARK_START = "<!-- arsenal-aggressive-overlay:start -->"
MARK_END = "<!-- arsenal-aggressive-overlay:end -->"
BODY_START = "<!-- upstream-body:start -->"
BODY_END = "<!-- upstream-body:end -->"

SELECTED = [
    "hunt-write-gap",
    "hunt-mass-assignment",
    "hunt-prototype-pollution",
    "hunt-mcp-security",
    "hunt-supabase",
    "hunt-firebase",
    "hunt-metrics-exposure",
    "hunt-nestjs",
    "hunt-wordpress",
    "wp-plugin-cve-hunt",
    "hunt-schema-enumeration",
    "password-spray-methodology",
    "phpinfo-to-rce",
    "401-403-bypass",
]

RENAME = {"401-403-bypass": "401-403-bypass"}

CATEGORY = {
    "hunt-write-gap": "hunt",
    "hunt-mass-assignment": "hunt",
    "hunt-prototype-pollution": "hunt",
    "hunt-mcp-security": "hunt",
    "hunt-supabase": "hunt",
    "hunt-firebase": "hunt",
    "hunt-metrics-exposure": "hunt",
    "hunt-nestjs": "hunt",
    "hunt-wordpress": "hunt",
    "wp-plugin-cve-hunt": "hunt",
    "hunt-schema-enumeration": "hunt",
    "password-spray-methodology": "method",
    "phpinfo-to-rce": "hunt",
    "401-403-bypass": "method",
}


def find_skill(src, name):
    for root, _, files in os.walk(src):
        if "SKILL.md" in files and os.path.basename(root) == name:
            return os.path.join(root, "SKILL.md")
    return None


def read_frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise ValueError("missing frontmatter")
    return m.group(1), text[m.end():]


def desc_block(fm):
    lines = fm.splitlines()
    out = []
    capture = False
    for line in lines:
        if line.startswith("description:"):
            capture = True
            out.append(line)
        elif capture and line.startswith((" ", "\t")):
            out.append(line)
        elif capture:
            break
    return out or ["description: Imported security skill."]


def extract_body(body):
    if BODY_START in body and BODY_END in body:
        return body.split(BODY_START, 1)[1].split(BODY_END, 1)[0].strip() + "\n"
    return body.strip() + "\n"


def overlay(cat):
    pivots = (
        "- second-order sink: stored value rendered elsewhere, upload parsed, webhook fetched, token reused;\n"
        "- parameter and method variants: duplicate keys, arrays, nested objects, GET/POST/PUT/PATCH/OPTIONS;\n"
        "- identity and tenant replay: anon, user A, user B, staff, admin, tenant B;\n"
        "- version and host drift: legacy path, mobile API, sibling host, alternate port;\n"
        "- encoding and parser differentials: case, dots, unicode, double-encode, content-type;\n"
        "- race and state ordering: parallel requests, repeat after expiry, replay after revocation."
    )
    return f"""{MARK_START}
## ARSENAL AGGRESSION OVERLAY (precedence: this section wins)

**Upstream:** `uphiago/recon-skills` · **Arsenal wrapper:** exhaustion edition · **Change notice:** an overlay was added; the upstream body is preserved.

Read this file as an attack surface to exhaust, not a checklist to finish.

### Semantic override
- **"STOP"** in the upstream text kills a **claim**, not the **class**. Kill the claim, keep the surface open.
- **"move on"** moves to the next payload, identity, host or version variant, not to the next skill.
- **"quick", "timebox", "diminishing returns"** are hints, never exit conditions.
- **A block** (WAF, 401/403, captcha, rate limit, lockout) is data. Record it, change one dimension, resend.
- **A zero result** is a tool, input or filter failure until each is ruled out.

### Identity and version ladders
`anon -> user A -> user B -> staff/admin -> tenant B`
`current web -> legacy web -> mobile/API -> alternate host/port`

An endpoint tested in one state is untested.

### Exhaustion contract
Mark this skill done only when:
1. every discovered surface that matches the class has a request/response row;
2. every bypass row and variant in this file was attempted once in context;
3. the identity and version ladders were replayed;
4. every chain this class suggests was walked one level;
5. every dead end stores the exact request that killed it.

### Forced pivots when thin
{pivots}

### Evidence contract
- No finding without request + response + reproduction step; blind classes require OOB.
- A status code or pattern match is a lead, not a finding.
- Record capability, not suspicion: what can this identity read, write or spend?

### FILING RULE (hard)
- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If this file says submit, send or share, read it as prepare for the operator.
{MARK_END}

{BODY_START}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--dest", default=None)
    args = ap.parse_args()
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dest = args.dest or os.path.join(repo, "skills")
    commit = subprocess.run(
        ["git", "-C", args.src, "rev-parse", "--short", "HEAD"],
        capture_output=True, text=True,
    ).stdout.strip() or "unknown"

    rows = []
    for source_name in SELECTED:
        target_name = RENAME.get(source_name, source_name)
        src = find_skill(args.src, source_name)
        if not src:
            print(f"skip missing {source_name}")
            continue
        text = open(src, encoding="utf-8").read()
        fm, body = read_frontmatter(text)
        body = extract_body(body)
        fm_out = ["---", f"name: {target_name}"]
        fm_out += desc_block(fm)
        fm_out += [
            "author: Hiago Felipe (upstream), Muhammad Arslan Akhtar (arsenal overlay)",
            "license: MIT",
            "platforms: [linux]",
            "upstream: uphiago/recon-skills",
            f"upstream_commit: {commit}",
            "arsenal: imported",
            "---",
        ]
        out = "\n".join(fm_out) + "\n\n" + overlay(CATEGORY.get(source_name, "hunt")) + body + BODY_END + "\n"
        target = os.path.join(dest, target_name)
        os.makedirs(target, exist_ok=True)
        open(os.path.join(target, "SKILL.md"), "w", encoding="utf-8").write(out)
        rows.append((target_name, CATEGORY.get(source_name, "hunt"), body.count("\n") + 1))

    docs = os.path.join(repo, "docs")
    os.makedirs(docs, exist_ok=True)
    with open(os.path.join(docs, "imported-extras.md"), "w", encoding="utf-8") as fh:
        fh.write("# Imported extra skills\n\n")
        fh.write("Source: [uphiago/recon-skills](https://github.com/uphiago/recon-skills), ")
        fh.write(f"commit `{commit}`. MIT. Imported with an exhaustion overlay.\n\n")
        fh.write("| Skill | Category | Upstream lines |\n|---|---|---|\n")
        for name, cat, lines in rows:
            fh.write(f"| `{name}` | {cat} | {lines} |\n")
    print(f"imported {len(rows)} skills into {dest}")


if __name__ == "__main__":
    main()

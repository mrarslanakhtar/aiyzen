#!/usr/bin/env python3
"""Import upstream Claude-BugHunter skills into arsenal with an aggressive overlay.

Usage:
    python3 scripts/import_claude_bughunter.py --src /path/to/Claude-BugHunter

Each generated SKILL.md is:
    frontmatter (upstream metadata + arsenal provenance)
    ARSENAL AGGRESSION OVERLAY (category-specific exhaustion contract)
    upstream body, verbatim, wrapped in stable markers for idempotent re-import

Re-running the script updates the overlay and keeps the latest upstream body.
"""
import argparse
import json
import os
import re
import subprocess
import textwrap

MARK_START = "<!-- arsenal-aggressive-overlay:start -->"
MARK_END = "<!-- arsenal-aggressive-overlay:end -->"
BODY_START = "<!-- upstream-body:start -->"
BODY_END = "<!-- upstream-body:end -->"

PLATFORM = {
    "m365-entra-attack", "okta-attack", "vmware-vcenter-attack",
    "enterprise-vpn-attack", "cloud-iam-deep", "supply-chain-attack-recon",
}
RECON = {"web2-recon", "offensive-osint", "osint-methodology", "recon-scope-triage"}
MOBILE = {"apk-redteam-pipeline", "ios-redteam-pipeline"}
WEB3 = {"web3-audit", "meme-coin-audit"}

# Superseded by a native skill or merged into one. One job, one skill.
EXCLUDE = {
    "bug-bounty",             # superseded by campaign-autopilot + bb-local-toolkit
    "bb-methodology",         # superseded by campaign-autopilot
    "hunt-dispatch",          # superseded by campaign-autopilot
    "web2-recon",             # superseded by asset-harvest + url-js-harvest
    "offensive-osint",        # superseded by osint-footprint
    "osint-methodology",      # superseded by osint-footprint
    "report-writing",         # superseded by report-director + platform standards
    "bugcrowd-reporting",     # superseded by bugcrowd-report
    "hunt-source-leak",       # superseded by info-disclosure
    "hunt-spa-api",           # superseded by js-endpoint-mining
    "hunt-misc",              # catch-all duplicate
}


def category(name):
    if name.startswith("hunt-"):
        return "hunt"
    if name in PLATFORM:
        return "platform"
    if name in RECON:
        return "recon"
    if name in MOBILE:
        return "mobile"
    if name in WEB3:
        return "web3"
    return "method"


OVERLAYS = {
    "hunt": """
### Class exhaustion contract
Mark this skill done only when:
1. every discovered endpoint that matches the class has at least one request/response row;
2. every bypass row in this file was attempted once with a context-adapted payload;
3. the identity ladder was replayed: `anon -> user A -> user B -> staff/admin -> tenant B`;
4. the version ladder was checked: current web, legacy web, mobile/API, alternate host/port;
5. every chain this file names was walked one level deeper;
6. every dead end stores the exact request that killed it.

### Forced pivots when the class looks thin
1. second-order sink: stored value rendered in admin/PDF/email, upload parsed by a worker, webhook fetched later;
2. parameter pollution: duplicate keys, array syntax, nested objects, `__proto__`;
3. encoding and WAF: double-encode, unicode, case, chunked, multipart vs JSON;
4. method/content-type swap: GET/POST/PUT/PATCH/OPTIONS, form vs JSON vs text/plain;
5. sibling host/port and legacy path for the same feature;
6. race: parallel identical requests on redeem, transfer, invite, OTP;
7. chain the class with an auth, info-leak or IDOR primitive.

### Handoff
Feed confirmed paths to `expansion-loop` for identity/tenant replay, `what-did-imiss` for the post-hunt audit, and `report-director` only after the evidence gate.
""",
    "platform": """
### Platform exhaustion contract
Mark this skill done only when:
1. the product version is fingerprinted and mapped to every CVE that can still apply in 2026;
2. every exposed management, auth, metadata and API endpoint has a request/response row;
3. default, leaked and post-credential identities were tried and their capability recorded;
4. every trust boundary was tested: IdP, tenant, role, device, network zone;
5. post-credential escalation was walked one level (read -> write -> admin -> control plane);
6. every dead end stores the exact request that killed it.

### Forced pivots when the platform looks patched
1. version differential: adjacent patch levels and sibling deployments;
2. configuration disclosure before exploitation: metadata, debug, backup, setup pages;
3. token/credential replay across every plane and service in the tenant;
4. trust-policy abuse: federation, guest, device, cross-tenant, delegated admin;
5. management port vs application port; internal name vs external name;
6. offline artifact: installer, container image, mobile app, docs bundle;
7. identity chain from the platform into SaaS apps it federates.

### Handoff
Feed identities to `identity-impersonation`, credentials to `cloud-iam-deep`, hosts to `asset-harvest`, and capability statements to `expansion-loop`.
""",
    "recon": """
### Recon exhaustion contract
Mark this skill done only when:
1. every source in its table ran and its yield is recorded (a zero is a broken source until proven otherwise);
2. every discovered host, name, identity or document was fed back into the graph;
3. coverage closes: `tested + queued + excluded + wildcard + dead + parked == total`;
4. the newest artifact (cert, repo, document, host) was processed, not just counted;
5. every attribution has two independent signals or is marked `maybe`;
6. two consecutive passes add no new node.

### Forced pivots when the surface looks small
1. certificate transparency per label, including expired and old certificates;
2. ASN/CIDR, PTR and vhost sweeps on origin IPs;
3. archives: Wayback, CommonCrawl, urlscan, cached docs;
4. subsidiary, acquisition and country-TLD domains from MX/NS/SPF;
5. document metadata: authors, software, internal paths, printers;
6. code and cloud: repos, package registries, buckets, CI files;
7. mobile and partner surfaces absent from the web app.

### Handoff
Hosts -> `asset-harvest` and `host-coverage`; URLs/JS -> `url-js-harvest`; identities -> `osint-footprint` and `identity-impersonation`; gaps -> `what-did-imiss`.
""",
    "mobile": """
### Mobile exhaustion contract
Mark this skill done only when:
1. static analysis covered manifest/plist, entitlements, exported components, deeplinks, native libs;
2. runtime instrumentation defeated pinning and captured every API host and auth header;
3. the API parity matrix was run: mobile vs web, old app vs new app;
4. storage was checked: keychain/keystore, shared prefs, files, logs, backups;
5. every exported component and deeplink was invoked with hostile input;
6. every secret found was verified or demoted.

### Forced pivots when the app looks clean
1. older APK/IPA versions from mirrors and archives;
2. web parity: endpoints hidden from web but present in the app;
3. WebView bridges, JS interfaces, file chooser and intent redirection;
4. deep link and universal link hijack, including OAuth redirect paths;
5. native library strings and JNI boundaries;
6. backend trust: device attestation, API keys, certificate pinning scope.

### Handoff
API hosts -> `asset-harvest`; endpoints -> `js-endpoint-mining` and `expansion-loop`; secrets -> `info-disclosure`; identity flows -> `identity-impersonation`.
""",
    "web3": """
### Protocol exhaustion contract
Mark this skill done only when:
1. every externally reachable function has an access-control and state-transition note;
2. every invariant was attacked with a concrete sequence, not a code-reading opinion;
3. accounting, rounding, decimals and share math were tested at boundaries;
4. oracle, flash-loan and MEV assumptions were challenged;
5. a fork or local PoC exists for every claimed exploit path;
6. economic viability was computed, not assumed.

### Forced pivots when the contract looks safe
1. accounting desync between shares, balances and totalSupply;
2. first-depositor, donation and inflation attacks;
3. proxy/storage-layout collisions and upgrade authorization;
4. signature replay, domain separation and nonce reuse;
5. oracle staleness, decimal mismatch and manipulation cost;
6. cross-contract and cross-chain message trust;
7. governance timelock and emergency-role abuse.

### Handoff
Findings -> `report-director` with a runnable PoC; economic models -> `meme-coin-audit`; identity/ops keys -> `identity-impersonation`.
""",
    "method": """
### Method exhaustion contract
Mark this skill done only when:
1. every claim has an evidence tier and an anchor (file, row, request);
2. every rejected finding has the exact request that killed it;
3. coverage axes are marked: breadth (hosts), depth (levels), identity, version, chain;
4. killing a finding is never recorded as killing the engagement;
5. every open question has an owner skill and a next command;
6. the output is usable by another operator without asking a follow-up question.

### Forced pivots when the method feels complete
1. re-read the least-visited artifact class;
2. replay the highest-value endpoint in one new identity or tenant;
3. walk every "next step" sentence and check whether a node exists;
4. compare earliest and latest state rows for drift;
5. re-open every `n/a` and ask what request would decide it;
6. ask what an independent hunter would test first, then check it was tested.

### Handoff
Unresolved coverage -> `what-did-imiss`; open cells -> `expansion-loop`; evidence-ready findings -> `report-director`.
""",
}


def read_frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise ValueError("missing frontmatter")
    return m.group(1), text[m.end():]


def build_frontmatter(orig_fm, name, commit):
    keep = []
    for line in orig_fm.splitlines():
        key = line.split(":", 1)[0]
        if key in {"description", "sources", "report_count", "curation", "triggers"}:
            keep.append(line)
    out = ["---", f"name: {name}"]
    out += keep
    out += [
        "author: Sachin Sharma (upstream), Muhammad Arslan Akhtar (arsenal overlay)",
        "license: CC-BY-4.0",
        "platforms: [linux]",
        "upstream: elementalsouls/Claude-BugHunter",
        f"upstream_commit: {commit}",
        "arsenal: imported",
        "---",
    ]
    return "\n".join(out)


def extract_body(body):
    if BODY_START in body and BODY_END in body:
        return body.split(BODY_START, 1)[1].split(BODY_END, 1)[0].strip() + "\n"
    # drop a previous overlay if markers are absent but the heading exists
    idx = body.find("## ARSENAL AGGRESSION OVERLAY")
    if idx != -1:
        after = body.find("\n## ", idx + 10)
        if after != -1:
            return body[after:].strip() + "\n"
    return body.strip() + "\n"


def overlay(name, cat):
    return f"""{MARK_START}
## ARSENAL AGGRESSION OVERLAY (precedence: this section wins)

**Upstream:** `elementalsouls/Claude-BugHunter` · **Arsenal wrapper:** aggressive exhaustion edition · **Change notice:** an overlay was added; the upstream body below is preserved.

Read this file as an attack surface to exhaust, not a checklist to finish.

### Semantic override
- **"STOP"** in the upstream text kills a **claim**, not the **class**. Kill the claim, keep the surface open.
- **"move on"** moves to the next payload, identity, host or version variant, not to the next skill.
- **"quick", "5-minute", "diminishing returns", "good enough"** and any timebox are diagnostic hints, never exit conditions.
- **A block** (WAF, 401/403, captcha, rate limit, lockout) is data. Record it, change one dimension, resend.
- **A zero result** is a tool, input or filter failure until each is ruled out.

### Identity and version ladders (always)
`anon -> user A -> user B -> staff/admin -> tenant B`
`current web -> legacy web -> mobile/API -> alternate host/port`

An endpoint tested in one state is untested. A finding proven in one state is unproven in the others.
{OVERLAYS[cat]}### Evidence contract
- No finding without request + response + reproduction step; blind classes require OOB.
- A pattern match, a status code or a single observation is a lead, not a finding.
- Record capability, not suspicion: what can this identity read, write or spend?
- A dead end without the killing request is an unfinished test.

### FILING RULE (hard)
- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If this file says submit, send or share, read it as prepare for the operator. Test actions such as registration or receiving mail in a mailbox you control are not filing.
{MARK_END}

{BODY_START}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="path to Claude-BugHunter clone")
    ap.add_argument("--dest", default=None, help="skills directory (default: repo/skills)")
    args = ap.parse_args()

    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dest = args.dest or os.path.join(repo, "skills")
    src_skills = os.path.join(args.src, "skills")
    if not os.path.isdir(src_skills):
        raise SystemExit(f"no skills dir under {args.src}")

    commit = subprocess.run(
        ["git", "-C", args.src, "rev-parse", "--short", "HEAD"],
        capture_output=True, text=True,
    ).stdout.strip() or "unknown"

    rows = []
    for name in sorted(os.listdir(src_skills)):
        if name in EXCLUDE:
            continue
        path = os.path.join(src_skills, name, "SKILL.md")
        if not os.path.isfile(path):
            continue
        text = open(path, encoding="utf-8").read()
        orig_fm, body = read_frontmatter(text)
        body = extract_body(body)
        cat = category(name)
        out = build_frontmatter(orig_fm, name, commit) + "\n\n" + overlay(name, cat) + body + BODY_END + "\n"
        target = os.path.join(dest, name)
        os.makedirs(target, exist_ok=True)
        open(os.path.join(target, "SKILL.md"), "w", encoding="utf-8").write(out)
        rows.append((name, cat, body.count("\n") + 1))

    docs = os.path.join(repo, "docs")
    os.makedirs(docs, exist_ok=True)
    with open(os.path.join(docs, "imported-skills.md"), "w", encoding="utf-8") as fh:
        fh.write("# Imported skills\n\n")
        fh.write("Source: [elementalsouls/Claude-BugHunter](https://github.com/elementalsouls/Claude-BugHunter), ")
        fh.write(f"commit `{commit}`. Content licensed CC BY 4.0; overlay by arsenal-skills.\n\n")
        fh.write("| Skill | Category | Upstream lines | Aggressive contract |\n|---|---|---|---|\n")
        for name, cat, lines in rows:
            fh.write(f"| `{name}` | {cat} | {lines} | identity + version ladders, forced pivots, evidence gate |\n")
    print(f"imported {len(rows)} skills into {dest}")
    print(f"wrote docs/imported-skills.md")


if __name__ == "__main__":
    main()

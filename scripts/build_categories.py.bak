#!/usr/bin/env python3
"""Define skill categories and generate the launch surfaces.

A category is a launch shortcut: "run the hostile skills" loads the whole hostile
set, "testing" loads the test set. The category is not a skill and does not
replace one; it names a set and an entry point.

Writes:
    categories.json                    machine map (id, label, triggers, entry, skills)
    docs/CATEGORIES.md                 human table
    ~/.config/opencode/commands/<id>.md  one slash command per category
"""
import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SK = ROOT / "skills"
CMDS = pathlib.Path(os.path.expanduser("~/.config/opencode/commands"))

HOSTILE = ["hostile-gate-runner", "hostile-gate-judge", "sandbox-triager-mock-run",
           "hostile-triager", "hostile-triager-mock"]
ESCALATION = ["escalation-on-landing", "escalation-attempts", "escalation-thinking",
              "escalation-ladders"]
KILL = ["total-kill", "kill-shot"]
CHAINING = ["chain-hunt", "hunt-variant", "exploit-completion"]
VERIFICATION = ["verification-gate", "impact-first"]
REPORTING = ["report-director", "report-lifecycle", "bugcrowd-report", "bugcrowd_report_template", "hackerone-report",
             "redteam-report-template", "zendesk-report", "evidence-pack", "evidence-hygiene"]
AUDIT = ["what-did-imiss", "triage-audit", "triage-validation", "advisor-consult",
         "mid-engagement-ir-detection", "state-log", "expansion-loop", "steering-gate", "lead-watchdog"]
MEMORY = ["obsidian-memory", "lead-file"]
ORCHESTRATION = ["category-loop", "campaign-autopilot", "agent-roles", "route-skills", "directory-organizer"]
TOOLING = ["security-arsenal", "test-matrix", "burp-mcp", "jsmax", "web2-vuln-classes"]

INJECTION = ["hunt-sqli", "hunt-nosqli", "hunt-ssti", "hunt-crlf", "hunt-lfi", "hunt-xxe",
             "hunt-ldap", "hunt-xpath", "hunt-rce", "hunt-deserialization", "hunt-file-upload",
             "hunt-csv-injection", "hunt-html-injection", "hunt-css-injection",
             "hunt-email-injection", "phpinfo-to-rce"]
AUTH = ["hunt-auth-bypass", "hunt-ato", "hunt-mfa-bypass", "hunt-jwt-crypto", "hunt-oauth",
        "hunt-saml", "hunt-session", "hunt-forgot-password", "hunt-brute-force",
        "hunt-captcha-bypass", "hunt-csrf", "hunt-cors", "password-spray-methodology",
        "identity-impersonation", "401-403-bypass"]
ACCESS = ["hunt-idor", "hunt-api-misconfig", "hunt-mass-assignment", "hunt-write-gap"]
CLIENT = ["hunt-xss", "hunt-dom", "hunt-xs-leak", "hunt-clickjacking"]
INFRA = ["hunt-http-smuggling", "hunt-client-desync", "hunt-cache-poison", "hunt-cache-deception",
         "hunt-host-header", "hunt-hpp", "hunt-websocket", "hunt-grpc", "hunt-graphql",
         "hunt-fintech-graphql", "hunt-shadow-api", "hunt-schema-enumeration",
         "hunt-metrics-exposure", "hunt-exceptional-conditions", "hunt-tls-network",
         "hunt-ntlm-info", "hunt-subdomain", "hunt-webhook", "client-reverse"]
CLOUD = ["hunt-cloud-misconfig", "hunt-firebase", "hunt-supabase", "hunt-k8s", "hunt-cicd",
         "cloud-iam-deep", "cloud-pentest", "m365-entra-attack", "okta-attack",
         "enterprise-vpn-attack", "vmware-vcenter-attack", "hunt-sharepoint",
         "supply-chain-attack-recon"]
PLATFORM = ["hunt-wordpress", "hunt-laravel", "hunt-aspnet", "hunt-springboot", "hunt-nextjs",
            "hunt-nestjs", "hunt-nodejs", "wp-plugin-cve-hunt"]
MOBILE = ["apk-redteam-pipeline", "ios-redteam-pipeline", "mobile-pentest"]
AI = ["hunt-llm-ai", "hunt-mcp-security", "hunt-rag-vector", "llm-redteam", "mcp-server-audit"]
WEB3 = ["web3-audit", "meme-coin-audit"]
BUSINESS = ["hunt-business-logic"]

CATS = [
    ("recon", "Recon and surface", "recon surface discovery assets", "asset-harvest",
     "Map the estate before testing: hosts, URLs, JS, endpoints, ownership.", "part:01"),
    ("testing", "All testing", "testing test hunt", "test-matrix",
     "The full class set. Prefer a sub-category when you know the class.", "part:02"),
    ("injection", "Injection and execution", "injection rce execution sqli ssti xxe", "hunt-rce",
     "Input to an executing sink: SQL, NoSQL, templates, commands, files, XML, archives.", "set"),
    ("auth", "Authentication and identity", "auth authz login session ato sso jwt mfa", "hunt-auth-bypass",
     "Bypass the door, then the session: SAML, OAuth, JWT, MFA, reset, session.", "set"),
    ("access", "Access control", "access idor authorization bola bfla", "hunt-idor",
     "Object and function authorization: IDOR, BOLA, misconfig, mass assignment, write-gap.", "set"),
    ("client", "Client-side", "client xss dom browser", "hunt-xss",
     "Script execution in a browser context, and what it reaches.", "set"),
    ("infra", "Web infrastructure and protocols", "infra protocol cache smuggling graphql", "hunt-graphql",
     "Cache, smuggling, host header, GraphQL, gRPC, WebSocket, takeover, headers.", "set"),
    ("cloud", "Cloud and enterprise", "cloud iam kubernetes entra okta vpn", "hunt-cloud-misconfig",
     "Cloud exposure, IAM, containers, CI/CD, identity providers, VPN appliances.", "set"),
    ("platform", "Frameworks and CMS", "platform framework wordpress laravel nextjs", "hunt-wordpress",
     "Framework-specific bugs where the version gate and the path both hold.", "set"),
    ("mobile", "Mobile", "mobile android ios apk ipa", "apk-redteam-pipeline",
     "APK/IPA acquisition, unpack, runtime instrumentation and API replay.", "set"),
    ("ai", "AI and MCP", "ai llm mcp agent rag prompt", "hunt-llm-ai",
     "Prompt injection, tool abuse, RAG poisoning, MCP authorization.", "set"),
    ("web3", "Web3", "web3 contract chain", "web3-audit",
     "Smart contracts and token mechanics.", "set"),
    ("business", "Business logic and money", "business logic money price billing", "hunt-business-logic",
     "Price, seat, credit, refund, coupon, rounding and entitlement.", "set"),
    ("escalation", "Escalation", "escalation escalate", "escalation-on-landing",
     "Turn a Medium or Low into the strongest reachable impact, or a bounded ceiling.", "set"),
    ("kill", "Kill sequencing", "kill total kill asset", "total-kill",
     "Choose one path to a terminal asset and prove all seven criteria.", "set"),
    ("chaining", "Chaining", "chain chaining compose combine", "chain-hunt",
     "Join findings, prove each transition, score the compound impact.", "set"),
    ("verification", "Verification", "verification proof prove", "verification-gate",
     "The formal proof gate and the worth-it doctrine.", "set"),
    ("reporting", "Reporting", "report reporting write submission", "report-director",
     "Base report, platform fields, evidence package.", "set"),
    ("hostile", "Hostile gate", "hostile gate triager judge", "hostile-gate-runner",
     "Run the gate, execute the reproduction in isolation, judge the bundle.", "set"),
    ("audit", "Audit", "audit fact auditor miss coverage", "what-did-imiss",
     "What did we miss: coverage, evidence, graph and readiness.", "set"),
    ("memory", "Memory and hub", "memory obsidian vault hub notes", "obsidian-memory",
     "Nodes with provenance, the graph, and the handoff to the next session.", "set"),
    ("orchestration", "Orchestration", "orchestration campaign loop roles", "campaign-autopilot",
     "The campaign loop, role split and the dispatch map.", "set"),
    ("tooling", "Tooling and reference", "tooling arsenal matrix burp", "security-arsenal",
     "Payloads, wordlists, matrices and capture tooling.", "set"),
]

SETS = {
    "injection": INJECTION, "auth": AUTH, "access": ACCESS, "client": CLIENT, "infra": INFRA,
    "cloud": CLOUD, "platform": PLATFORM, "mobile": MOBILE, "ai": AI, "web3": WEB3,
    "business": BUSINESS, "escalation": ESCALATION, "kill": KILL, "chaining": CHAINING,
    "verification": VERIFICATION, "reporting": REPORTING, "hostile": HOSTILE, "audit": AUDIT,
    "memory": MEMORY, "orchestration": ORCHESTRATION, "tooling": TOOLING,
}


def parts():
    text = (ROOT / "PARTS.md").read_text(encoding="utf-8")
    out = {}
    for sec in ["01 - RECON", "02 - TEST", "03 - ESCALATION", "04 - VERIFICATION",
                "05 - REPORT", "06 - TRIAGER-AUDIT", "07 - NOTES"]:
        m = re.search(rf"### {re.escape(sec)}\n(.*?)\n\n", text, re.S)
        out[sec] = sorted(set(re.findall(r"`([a-z0-9-]+)`", m.group(1))))
    return out


def main():
    have = {p.parent.name for p in SK.glob("*/SKILL.md")}
    p = parts()
    assigned = {}
    for cid, label, trig, entry, desc, kind in CATS:
        if kind.startswith("part:"):
            names = [n for n in p["01 - RECON"] if n in have] if kind == "part:01" else [
                n for sec in p for n in p[sec] if n in have]
        elif kind == "set":
            names = [n for n in SETS[cid] if n in have]
        else:
            names = []
        assigned[cid] = names

    # testing = every part-02 skill, then sub-categories narrow it
    assigned["testing"] = [n for n in p["02 - TEST"] if n in have]

    seen = set().union(*assigned.values()) if assigned else set()
    missing = sorted(have - seen)
    if missing:
        print("UNASSIGNED:", missing)
        return 1

    cats = []
    for cid, label, trig, entry, desc, kind in CATS:
        names = assigned[cid]
        if not names:
            continue
        cats.append({
            "id": cid, "label": label, "triggers": trig.split(), "entry": entry,
            "description": desc, "count": len(names), "skills": sorted(names),
        })

    out = {"version": 1, "generated_by": "scripts/build_categories.py", "categories": cats}
    (ROOT / "categories.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    lines = ["# Skill categories", "",
             "A category is a launch shortcut, not a skill. It names a set and an entry point, so",
             "\"run the hostile skills\" or \"testing\" loads the right set instead of one guess.", "",
             "| Category | Entry | Count | Triggers |", "|---|---|---|---|"]
    for c in cats:
        lines.append(f"| `{c['id']}` | `{c['entry']}` | {c['count']} | {', '.join(c['triggers'])} |")
    lines += ["", "## Skill membership", ""]
    for c in cats:
        lines.append(f"### {c['label']} (`{c['id']}`)")
        lines.append("")
        lines.append(", ".join(f"`{s}`" for s in c["skills"]))
        lines.append("")
    (ROOT / "docs" / "CATEGORIES.md").write_text("\n".join(lines), encoding="utf-8")

    # OpenCode slash commands, one per category
    CMDS.mkdir(parents=True, exist_ok=True)
    for c in cats:
        body = f"""---
description: "Launch the {c['label']} category ({c['count']} skills). Usage: /{c['id']} <target>"
---

# /{c['id']} - {c['label']}

{c['description']}

Load `route-skills` first. Then load the category entry **`{c['entry']}`** and follow its router.
This category contains {c['count']} skills:

{', '.join('`'+s+'`' for s in c['skills'])}

Rules for this run:
- Load at most three skill bodies per round; drop one once its route is taken.
- A confirmed result leaves a skill by name: escalate, chain, prove or route. Never stop dead.
- Category membership is in `docs/CATEGORIES.md`; the machine map is `categories.json`.
- Arguments: $ARGUMENTS
"""
        (CMDS / f"{c['id']}.md").write_text(body, encoding="utf-8")

    listing = ["---", 'description: "List every skill category and its entry skill."', "---", "",
               "# /categories", "", "| Category | Entry | Count |", "|---|---|---|"]
    for c in cats:
        listing.append(f"| `{c['id']}` | `{c['entry']}` | {c['count']} |")
    (CMDS / "categories.md").write_text("\n".join(listing) + "\n", encoding="utf-8")

    print(f"categories={len(cats)} skills={len(have)} commands={len(cats)+1}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

# AIYZEN

An offensive security engine for AI coding agents. Give it a scope file and it runs the campaign: discovery, surface mapping, class testing, validation, chaining, audit, evidence and reporting, with the scope enforced before every request.

```bash
curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/aiyzen/master/install.sh | bash
```

One command installs the CLI, the rules, the plugins, the keepers and the skill catalogue; you add model keys afterwards.

**Doctrine:** every finding escalates to Critical/P1, Medium and Low are unfinished, only Critical and High are reported, and the rule is enforced in code.

## What it does

- **Scope first.** The scope file becomes a default-deny contract; an out-of-scope host is rejected before a request is sent.
- **It keeps moving.** A controller sequences rounds and resumes from state, never from zero.
- **Coverage is measured.** Every round ends with a deterministic audit and an owned worklist.
- **Findings arrive with proof.** Request, response, redaction, hashes and a reproduction that runs without your machine.
- **The agent drafts, the operator files.** Every skill stops at `READY_FOR_OPERATOR_REVIEW`.

> After install, restart your harness once so MCP servers and plugins load.

## Quick start

```bash
aiyzen doctor
aiyzen init --scope scope.md --target acme
aiyzen run --target acme
aiyzen status --target acme
aiyzen gate --target acme
```

`scope.md`:

```markdown
# Scope - acme
## In scope
- *.acme.com
## Out of scope
- status.acme.com
## Seeds
- https://app.acme.com
## Excluded classes
- self-xss
```

## Campaign loop

| Phase | Owner |
|---|---|
| scope | `scope-policy` |
| recon | `asset-harvest` -> `host-coverage` -> `url-js-harvest` |
| surface | `url-normalization` -> `js-endpoint-mining` |
| hunt | matching `hunt-*` skills, identity and version ladders |
| validate | `triage-validation` -> `verification-gate` |
| escalate | `escalation-on-landing` -> `total-kill` until P1 |
| chain | `chain-hunt` |
| audit | `what-did-imiss` -> next-round worklist |
| report | `report-director` -> `hackerone-report` / `bugcrowd-report` |

## Skill categories

AIYZEN ships **187 skills** in **6 categories**. Full list with a one-line purpose for every skill: [`docs/SKILL-CATEGORIES.md`](docs/SKILL-CATEGORIES.md).

| Category | Skills | List |
|---|---|---|
| **Recon and surface** (`recon`) | 28 | `api-spec-recon`, `asset-harvest`, `bb-local-toolkit`, `historical-sweep`, `host-coverage`, `hub-lead-nodes`, `hunt-metrics-exposure`, `hunt-shadow-api`, `info-disclosure`, `js-deobfuscation`, `js-endpoint-mining`, `mobile-recon`, `osint-footprint`, `recon-ai-llm`, `recon-binary-apps`, `recon-injection-mapping`, `recon-ledger`, `recon-oauth-dcr`, `recon-push-notifications`, `recon-scope-triage`, `recon-secrets-config`, `redteam-mindset`, `regression-hunting`, `scope-policy`, `supply-chain-attack-recon`, `url-js-harvest`, `url-normalization`, `visual-tech-recon` |
| **Testing** (`testing`) | 96 | `401-403-bypass`, `hunt-ai-surface`, `hunt-api-misconfig`, `hunt-aspnet`, `hunt-ato`, `hunt-auth-bypass`, `hunt-binary-apps`, `hunt-brute-force`, `hunt-business-logic`, `hunt-cache-deception`, `hunt-cache-poison`, `hunt-captcha-bypass`, `hunt-cicd`, `hunt-clickjacking`, `hunt-client-desync`, `hunt-cloud-misconfig`, `hunt-cors`, `hunt-crlf`, `hunt-csrf`, `hunt-css-injection`, `hunt-csv-injection`, `hunt-dependency-confusion`, `hunt-deserialization`, `hunt-desktop-app`, `hunt-dom`, `hunt-email-injection`, `hunt-exceptional-conditions`, `hunt-file-upload`, `hunt-fintech-graphql`, `hunt-firebase`, `hunt-forgot-password`, `hunt-graphql`, `hunt-grpc`, `hunt-host-header`, `hunt-hpp`, `hunt-html-injection`, `hunt-http-smuggling`, `hunt-idor`, `hunt-jwt-crypto`, `hunt-k8s`, `hunt-laravel`, `hunt-ldap`, `hunt-lfi`, `hunt-llm-ai`, `hunt-mass-assignment`, `hunt-mcp-security`, `hunt-mfa-bypass`, `hunt-mobile-api`, `hunt-nestjs`, `hunt-nextjs`, `hunt-nodejs`, `hunt-nosqli`, `hunt-ntlm-info`, `hunt-oauth`, `hunt-oauth-dcr`, `hunt-open-redirect`, `hunt-padding-oracle`, `hunt-prototype-pollution`, `hunt-push-notifications`, `hunt-race-condition`, `hunt-rag-vector`, `hunt-rce`, `hunt-saml`, `hunt-schema-enumeration`, `hunt-secrets-config`, `hunt-session`, `hunt-sharepoint`, `hunt-springboot`, `hunt-sqli`, `hunt-ssrf`, `hunt-ssti`, `hunt-subdomain`, `hunt-supabase`, `hunt-tls-network`, `hunt-variant`, `hunt-webhook`, `hunt-websocket`, `hunt-wordpress`, `hunt-write-gap`, `hunt-xpath`, `hunt-xs-leak`, `hunt-xss`, `hunt-xxe`, `llm-redteam`, `mcp-server-audit`, `security-arsenal`, `web2-vuln-classes`, `agentic-app-audit`, `argus`, `bug-chaining`, `cicd-security`, `credential-attack`, `graphql-audit`, `johnwick`, `omni-killchain`, `pii-hunter` |
| **Findings, escalation, chain, kill** (`findings`) | 13 | `chain-hunt`, `escalation-attempts`, `escalation-ladders`, `escalation-on-landing`, `escalation-thinking`, `expansion-loop`, `impact-first`, `kill-shot`, `total-kill`, `triage-audit`, `triage-validation`, `verification-gate`, `what-did-imiss` |
| **Reporting and hostile gate** (`reporting`) | 13 | `bugcrowd-report`, `bugcrowd_report_template`, `evidence-hygiene`, `evidence-pack`, `hackerone-report`, `hostile-gate-judge`, `hostile-gate-runner`, `hostile-triager`, `hostile-triager-mock`, `redteam-report-template`, `report-director`, `report-lifecycle`, `zendesk-report` |
| **Orchestration** (`orchestration`) | 11 | `advisor-consult`, `agent-roles`, `burp-mcp`, `campaign-autopilot`, `category-loop`, `lead-file`, `lead-watchdog`, `route-skills`, `state-log`, `steering-gate`, `test-matrix` |
| **Hub, memory and tooling** (`hub-tooling`) | 23 | `apk-redteam-pipeline`, `client-reverse`, `cloud-iam-deep`, `cloud-pentest`, `directory-organizer`, `enterprise-vpn-attack`, `exploit-completion`, `identity-impersonation`, `ios-redteam-pipeline`, `jsmax`, `m365-entra-attack`, `meme-coin-audit`, `mid-engagement-ir-detection`, `mobile-pentest`, `obsidian-memory`, `okta-attack`, `password-spray-methodology`, `phpinfo-to-rce`, `sandbox-triager-mock-run`, `vmware-vcenter-attack`, `web3-audit`, `wp-plugin-cve-hunt`, `zendesk-hunt` |
| **Total** | **184** | |


## Reports

Summary and Impact share one order: a C-level paragraph, a technical paragraph, then a navigable remainder. Severity follows proof, not label. Internals: [`docs/REPORT-STANDARDS.md`](docs/REPORT-STANDARDS.md).

## Install and keys

```bash
git clone https://github.com/mrarslanakhtar/aiyzen.git && cd aiyzen && ./install.sh   # or the curl one-liner above
cp ~/.aiyzen/env.example ~/.aiyzen/env     # only manual step: add your model keys (or: opencode auth login)
python3 ~/.aiyzen/scripts/verify_install.py
```

Flags, platform notes, skill-only install and troubleshooting: [`docs/INSTALL.md`](docs/INSTALL.md). API keys, campaign data and Caido binaries never enter git.

## Use it

```bash
aiyzen run --target acme          # full campaign
aiyzen obsidian --target acme     # build the work hub
aiyzen status --target acme       # phase, rounds, open findings
```

Harness prompt: [`docs/START-PROMPT.md`](docs/START-PROMPT.md). Command reference and recipes: [`docs/USAGE.md`](docs/USAGE.md), [`docs/RECIPES.md`](docs/RECIPES.md).

## Doctrine

Never stop below Critical/P1. A finding closes only with two different-premise loops, a named hard gate and a reopen condition, recorded in `state/escalations.jsonl`. A finding without ledger rows has not been escalated. `category_loop next` returns the escalation action first and `report_gate.py` blocks promotion.

## Safety

Authorized scope only. The harness never sends, files or publishes; it prepares the package and the exact submission fields. Scope is default-deny and deny wins.

## License

MIT (engine). Imported skills keep their upstream licence and provenance, see [`PUBLIC_CONTENT.md`](PUBLIC_CONTENT.md).

## Documentation

[Install](docs/INSTALL.md) · [Usage](docs/USAGE.md) · [Recipes](docs/RECIPES.md) · [Skills](docs/SKILL-MAP.md) · [Categories](docs/SKILL-CATEGORIES.md) · [Engine](docs/ENGINE.md) · [State contract](docs/state-contract.md) · [Obsidian](docs/OBSIDIAN.md) · [Advisor](docs/ADVISOR.md) · [Report standards](docs/REPORT-STANDARDS.md)

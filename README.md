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

## Skills

184 skills: the engine lifecycle above, plus 101 imported class skills (76 vulnerability classes, method, platform, mobile, web3) with upstream provenance. The skill catalogue, entry points and the routing index live in [`docs/SKILL-MAP.md`](docs/SKILL-MAP.md) and [`PARTS.md`](PARTS.md).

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

[Install](docs/INSTALL.md) · [Usage](docs/USAGE.md) · [Recipes](docs/RECIPES.md) · [Skills](docs/SKILL-MAP.md) · [Engine](docs/ENGINE.md) · [State contract](docs/state-contract.md) · [Obsidian](docs/OBSIDIAN.md) · [Advisor](docs/ADVISOR.md) · [Report standards](docs/REPORT-STANDARDS.md)

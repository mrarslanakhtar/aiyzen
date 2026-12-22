# AIYZEN

An offensive security engine for AI coding agents. Give it a scope file and it runs the campaign: discovery, surface mapping, class testing, validation, chaining, audit, evidence and reporting, with the scope enforced before every request.

## Install on a fresh machine

Requirements: Linux or WSL, OpenCode installed, and one model set in OpenCode.

### Option A - let OpenCode install it (recommended)

Copy this short prompt into OpenCode and send it:

```text
Install AIYZEN on this machine and stop.

1. If curl or git is missing, install them with the system package manager (for example: sudo apt-get update && sudo apt-get install -y curl git).
2. Run: curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/aiyzen/master/install.sh | bash
3. Run: python3 ~/.aiyzen/scripts/ready.py Its exit code and output decide success, not install.sh's own messages.
4. If ready.py lists defects, fix every one using the FIX hint printed beside it and run ready.py again. After two identical failures, stop and report the exact defect text plus what you already tried.
5. If ready.py says no keys are set and I have not already configured a model in OpenCode, ask me once for my model key, then put it in ~/.aiyzen/env (or run `opencode auth login`). Never echo or commit the key.
6. Only when ready.py itself prints `AIYZEN IS CONFIGURED AND READY TO USE`, tell me to open a new terminal and restart OpenCode once so PATH, AIYZEN_ROOT, the MCP servers and the plugin load.
7. Do not start a campaign, do not file anything. Stop at READY.
```

The same block lives in [`INSTALL-PROMPT.md`](INSTALL-PROMPT.md); the full failure rules and longer prompt are in [`docs/START-PROMPT.md`](docs/START-PROMPT.md).

### Option B - manual install command

Needs `curl` and `git`; if either is missing: `sudo apt-get update && sudo apt-get install -y curl git`.

```bash
git clone https://github.com/mrarslanakhtar/aiyzen.git ~/aiyzen && cd ~/aiyzen && ./install.sh
python3 ~/.aiyzen/scripts/ready.py
```

Non-interactive equivalent:

```bash
curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/aiyzen/master/install.sh | bash
python3 ~/.aiyzen/scripts/ready.py
```

One command installs the CLI, rules, plugins, keepers, skill catalogue, commands and the recon toolchain (subfinder, dnsx, httpx, naabu, katana, tlsx, asnmap, mapcidr, gau, waybackurls, cdncheck, uncover, nuclei, urlfinder, chaos, gospider, subjs, unfurl, findomain, gowitness, amass); `ready.py` must print `AIYZEN IS CONFIGURED AND READY TO USE`. You add model keys afterwards (`cp ~/.aiyzen/env.example ~/.aiyzen/env`, or `opencode auth login`) and restart OpenCode once.

**Doctrine:** `DOCTRINE.md` loads first in every session and wins on conflict. Anything owned, operated, affiliated or connected to the target is in scope (an out-of-scope label opens a scope question, never closes a lead); every finding escalates to Critical/P1; heavy compute runs on the GPU; browser work runs through `browse`. The escalation rule is enforced in code.

## What it does

- **Scope first, but connected assets are pursued.** Anything the target owns, operates, is affiliated with or is connected to stays in play; only infrastructure owned by an unrelated third party waits for that party's authorization, and even then it stays an open lead, never a dropped one.
- **It keeps moving.** A controller sequences rounds and resumes from state, never from zero.
- **Coverage is measured.** Every round ends with a deterministic audit and an owned worklist.
- **Findings arrive with proof.** Request, response, redaction, hashes and a reproduction that runs without your machine.
- **It drives a real browser.** `browse` (MCP) walks SPA routes, logged-in flows, clicks and downloads in the operator's own Chrome; pairing is the only human step.
- **It records and replays every request.** A headless Caido instance (`127.0.0.1:8081`) captures what the engine sends and exposes history, replay and race tools through the `caido` MCP server, with no UI and no human.
- **Two SubQ models counsel the engine.** `subq/subq-savant-1.4` (4M context) reads the whole campaign snapshot and proposes candidates; `subq/subq-snap-1.3` (decision model) picks the next move from the top 10 with calibrated probabilities. Unchanged state = no model call.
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

AIYZEN ships **206 skills** in **6 categories**. Full list with a one-line purpose for every skill: [`docs/SKILL-CATEGORIES.md`](docs/SKILL-CATEGORIES.md).

| Category | Skills |
|---|---|
| **Recon and surface** (`recon`) | 42 |
| **Testing** (`testing`) | 93 |
| **Findings, escalation, chain, kill** (`findings`) | 13 |
| **Reporting and hostile gate** (`reporting`) | 13 |
| **Orchestration** (`orchestration`) | 10 |
| **Hub, memory and tooling** (`hub-tooling`) | 35 |
| **Total** | **206** |

The per-category list, entry point and one-line purpose for every skill live in [`docs/SKILL-CATEGORIES.md`](docs/SKILL-CATEGORIES.md), generated from `categories.json`. `categories.json` is the machine view the loop dispatches from.

## Adding or importing a skill

A skill is integrated only when every derived surface matches its `SKILL.md`. One command does the whole wiring and one command proves it:

```bash
python3 scripts/harmonize_skills.py --apply    # regenerate every derived surface + commands
python3 scripts/harmonize_skills.py --check    # prove zero drift in a throwaway copy
```

`--apply` regenerates `PARTS.md` and `parts/*.md`, `categories.json`, `docs/CATEGORIES.md`, `docs/routing-index*.md`, `route-skills`, `docs/SKILL-CATEGORIES.md`, README counts, the mandatory `HANDOFF` block and all OpenCode commands. If `part:` is missing or invalid in frontmatter, `--apply` stops and names the skill and allowed parts instead of guessing.

`--check` fails with the exact file on any drift (including missing or stale commands and stale `N-skill` counts). CI and `scripts/pre_push_check.sh` run it on every push, so a new or imported skill cannot be committed half-wired.

## Reports

Summary and Impact share one order: a C-level paragraph, a technical paragraph, then a navigable remainder. Severity follows proof, not label. The Bugcrowd description has a 25,000-character hard cap (24,100 to 24,500 is the working band, kept as headroom); CVSS lives in the base report only, never in the platform copy. Internals: [`docs/REPORT-STANDARDS.md`](docs/REPORT-STANDARDS.md).

## Install flags and keys

After the install above (`ready.py` prints READY):

```bash
cp ~/.aiyzen/env.example ~/.aiyzen/env     # only manual step: add your model keys (or: opencode auth login)
python3 ~/.aiyzen/scripts/verify_install.py
```

Flags (`--with-browse` for browser automation, `--no-docker`, `--artex-url`), platform notes, skill-only install and troubleshooting: [`docs/INSTALL.md`](docs/INSTALL.md). API keys, campaign data and Caido binaries never enter git.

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

Authorized targets only. The harness never sends, files or publishes; it prepares the package and the exact submission fields. Scope is default-deny only for infrastructure owned by an unrelated third party; anything the target owns, operates, is affiliated with or is connected to is pursued, per `DOCTRINE.md` section 1.

## License

MIT (engine). Imported skills keep their upstream licence and provenance, see [`PUBLIC_CONTENT.md`](PUBLIC_CONTENT.md).

## Documentation

[Doctrine](../deploy/config/DOCTRINE.md) · [Install](docs/INSTALL.md) · [Usage](docs/USAGE.md) · [Recipes](docs/RECIPES.md) · [Skills](docs/SKILL-MAP.md) · [Categories](docs/SKILL-CATEGORIES.md) · [Engine](docs/ENGINE.md) · [State contract](docs/state-contract.md) · [Obsidian](docs/OBSIDIAN.md) · [Advisor](docs/ADVISOR.md) · [Report standards](docs/REPORT-STANDARDS.md)

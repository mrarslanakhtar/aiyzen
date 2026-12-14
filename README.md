# AIYZEN

AIYZEN is an offensive security engine for AI coding agents. Give it a scope file and it runs the campaign: discovery, surface mapping, class testing, validation, chaining, audit, evidence and reporting, with the scope enforced before every request.

```bash
curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/aiyzen/master/install.sh | bash
```

One command installs the CLI, the rule set, the plugins, the keepers, cron, the skill catalogue and the verifier. You add model keys afterwards, nothing else.

AIYZEN ships as a CLI. Install it once, then drive the whole engine with `aiyzen init`, `aiyzen run`, `aiyzen status` and `aiyzen gate`.

**Doctrine:** every finding escalates to Critical/P1 (total-kill standard); Medium and Low are unfinished; only Critical and High are reported; quality over quantity. It is enforced in code (`escalation_log.py`, `report_gate.py`, `category_loop next`) not just prose. See [Doctrine](#doctrine).

Hand it to some HARNESS, i.e., OpenCode, in one prompt: [`docs/START-PROMPT.md`](docs/START-PROMPT.md) has the copy-paste prompt any OpenCode user can drop in after the one-line install, and it syncs, fetches the scope, runs the autopilot and builds the Obsidian hub.

The repository ships **184 skills** with one clear entry point for each part of the work:

- **44 engine skills** organized into seven lifecycle parts: recon, test, escalation, verification, report, triager-audit and notes. See `PARTS.md`.
- **88 vulnerability and platform skills**, imported from [Claude-BugHunter](https://github.com/elementalsouls/Claude-BugHunter) and [recon-skills](https://github.com/uphiago/recon-skills), and hardened for exhaustive testing. They cover 76 vulnerability classes, 11 method skills, 6 platform matrices, 1 recon skill, 2 mobile pipelines and 2 web3 audits.
- **Two report standards**, HackerOne and Bugcrowd, built around a fixed Summary and Impact backbone.

The skills are grounded in **97 local tools** and written to be safe for public use. Native content is anonymized: no client names, private report ids, personal data, passwords or local paths. Imported skills keep public upstream references with provenance.

Start here: [Quick start](#quick-start) · [Campaign loop](#the-campaign-loop) · [Report standards](#report-engine) · [Install AIYZEN](#install-aiyzen). Obsidian setup and troubleshooting: [`docs/OBSIDIAN.md`](docs/OBSIDIAN.md). Deeper references: [`docs/AIYZEN.md`](docs/AIYZEN.md), [`docs/ENGINE.md`](docs/ENGINE.md), [`docs/ENGINE-LANDSCAPE.md`](docs/ENGINE-LANDSCAPE.md), [`docs/imported-skills.md`](docs/imported-skills.md), [`docs/imported-extras.md`](docs/imported-extras.md), [`PUBLIC_CONTENT.md`](PUBLIC_CONTENT.md).

## Why use this engine

- **You start with a scope file, not a blank prompt.** The scope becomes an explicit contract with default-deny matching, so an out-of-scope host is rejected before a request is sent.
- **The hunt keeps moving.** A campaign controller sequences the phases, tracks rounds and budgets, checkpoints when needed, and resumes from state instead of from memory.
- **Coverage is measured.** Each round ends with a deterministic audit that turns state files into a coverage report and an owned worklist. The next round works from that ledger, not from a summary.
- **Findings arrive with proof.** Every test is recorded in one shared ledger, and every finding is packaged with the request, response, redaction, hashes and a reproduction that runs without your machine.
- **Findings compose into paths.** `chain-hunt` tests whether one finding's output is another's input under the same root cause, scores the compound impact, and keeps inferred steps separate from confirmed ones.
- **The plan gets challenged.** `advisor-consult` brings an independent subagent at checkpoints to ask what was missed, which edge is forced, and what the strongest total-kill path is.
- **The engine argues back.** `reality_check.py` flags claims with no counter-hypothesis, chains with no transition, and audits where every claim is accepted. A pass that never disagrees is treated as an unfinished pass.
- **Reports are written for the people who decide.** Summary and Impact keep one order: a C-level explanation, a technical explanation, then a navigable remainder. The pattern inside that order changes with the finding. The voice stays neutral and evidence-led.
- **The agent drafts. The operator files.** No report, email, message, comment or link is sent by the harness. Every skill stops at READY_FOR_OPERATOR_REVIEW and hands the package to the operator.
- **The work becomes a connected hub.** `aiyzen obsidian` turns the campaign into an Obsidian work hub: a Work Hub map of content, one note per target, finding, identity, evidence index, session, part and skill, with wikilinks and a colored graph view. Read back by link, so context does not fill the chat.
- **Nothing is lost between sessions.** Campaign state remains authoritative in `~/recon`, and a readable mirror is written to Obsidian so a new session or a different operator can continue.
- **Impact over count.** The engine hunts for a few reproducible Critical and High findings with huge proven impact (fund loss, PII leak, auth bypass, gated data leak, production tampering, privilege escalation), not many questionable Lows and Mediums. `impact-first` is a standing bias, and `reality_check.py` flags a set with no high-impact finding.
- **There is one clear skill per job.** No duplicate choices, no overlapping owners, no guessing which skill to load.

## Architecture

```text
scope.md / policy.md
        |
        v
  scope-policy  -->  engagement.json  (default deny, deny wins)
        |
        v
  campaign-autopilot
        |
        +--> recon      asset-harvest -> host-coverage -> url-js-harvest
        +--> rank       expansion-loop scoring
        +--> surface    url-normalization -> js-endpoint-mining -> js-deobfuscation
        +--> hunt       matching hunt-* skills, identity and version ladders
        +--> validate   triage-validation -> evidence-hygiene
        +--> chain      chain-hunt -> state/chains.jsonl
        +--> audit      what-did-imiss (per-round mode) -> followups.jsonl
        |                    |
        |                    +--> next round worklist
        |
        +--> advisor    advisor-consult -> state/advisor (checkpoint)
        +--> report     report-director -> hackerone-report | bugcrowd-report
        +--> hostile    hostile-gate-runner -> PASS | defects -> owner -> re-gate
        |
        +--> memory     obsidian-memory (mirror, not source of truth)
```

One controller, many specialists: the phases stay consistent while the class skills do the deep work.

## Quick start

Create a scope file:

```markdown
# Scope - acme

## In scope
- acme.com
- *.acme.com
- 10.0.0.0/24

## Out of scope
- staging.acme.com
- acme.com/admin/*
- partners.acme.com

## Seeds
- https://acme.com
- https://api.acme.com

## Excluded classes
- clickjacking
- self-xss
```

Or, for a Bugcrowd program, fetch the live scope and brief straight from the Hacker API instead of writing a scope file by hand (needs `BUGCROWD_API_TOKEN`, the token from https://bugcrowd.com/settings/api_credentials):

```bash
aiyzen fetch-scope --target acme --bugcrowd <engagement-code>
# e.g. aiyzen fetch-scope --target optus --bugcrowd optus-mbb-og
```

This writes `state/scope.json` and `scope.md` (backing up any existing ones) and keeps the campaign's scope snapshot in sync. List your engagements with `python3 scripts/bugcrowd_fetch.py --list`.

Then run:

```bash
aiyzen doctor
aiyzen init --scope scope.md --target acme --platform hackerone
aiyzen run --target acme
aiyzen status --target acme
aiyzen gate --target acme
```

The scripts remain available for manual control; the command reference is in [`docs/ENGINE.md`](docs/ENGINE.md).

In a harness with the skills installed, the same flow is one prompt:

```text
Read scope.md, build the scope contract, initialize a campaign, then run it end to end.
After every round run the audit, route the follow-ups to their owners, and continue until
the audit is covered and no P1 gap is open. Then draft the reports and package them.
```

## The campaign loop

| Phase | Work | Exit condition |
|---|---|---|
| recon | estate expansion, coverage algebra, URL and JS harvest | sources saturated, hosts dispositioned |
| rank | score surface by impact, reachability, identity delta, chain potential | top worklist written |
| surface | endpoint, parameter, GraphQL, socket and secret mining, source recovery | artifacts and proofs written |
| hunt | class skills with identity and version ladders | every ranked item has a state row |
| validate | 7-Question Gate and evidence contract | candidates pass or die with a request |
| chain | verified transitions between findings | every edge has evidence or is labeled inferred |
| audit | per-round coverage and gap ledger | every follow-up has an owner |
| advisor | independent challenge at a checkpoint | anchored advice merged or closed |
| report | platform standard, lint, package | package reproduces and lints |
| hostile | zero-context sandbox reproduction and claim attack | PASS, PASS WITH NOTES, or owner defects |

A round is one hunt pass, one validation pass, one chain pass, one audit. The advisor runs at a checkpoint, not every round. `campaign_loop.py run` handles the transitions. The controller stops on rounds, minutes, scope change, a P1 that needs confirmation, or two rounds with no new evidence.

Every audit writes `audit/round-N.md`, `audit/round-N.json` and `audit/followups.jsonl`. The next round reads the ledger, not the chat.

## Engine skill catalogue

| Skill | Role |
|---|---|
| `scope-policy` | parse scope and policy, default-deny contract |
| `campaign-autopilot` | phases, rounds, budget, checkpoints, resume |
| `state-log` | shared test and finding ledger |
| `asset-harvest` | whole-estate host acquisition |
| `host-coverage` | disposition algebra and gap queue |
| `url-js-harvest` | URL, JS, form and socket discovery |
| `url-normalization` | canonicalization and parameter surface |
| `js-endpoint-mining` | endpoints, parameters, secrets, proof matrix |
| `js-deobfuscation` | map ladder, unpack, chunk graph, dependency triage |
| `info-disclosure` | sensitive-data exposure and blast radius |
| `osint-footprint` | company, people, documents, breach, credentials |
| `identity-impersonation` | helpdesk, SSO, mail, token, brand identity |
| `zendesk-hunt` | identity trust and ticket exposure in Zendesk portals |
| `chain-hunt` | verified compound paths and chain scoring |
| `expansion-loop` | 21-cell matrix, priority scoring, forced pivots |
| `advisor-consult` | independent checkpoint challenge and total-kill review |
| `hostile-gate-runner` | final hostile gate and orchestrator of the triage pair |
| `sandbox-triager-mock-run` | isolated sandbox reproduction engine and evidence bundle |
| `hostile-gate-judge` | hostile mock-triager judgment persona and hard-question battery |
| `what-did-imiss` | per-round and final adversarial audit |
| `evidence-pack` | capture, redact, hash, clean-sandbox package |
| `report-director` | route, enforce backbone, lint, package |
| `hackerone-report` | HackerOne report standard |
| `bugcrowd-report` | Bugcrowd VRT and P-level report standard |
| `obsidian-memory` | durable target notes and session mirror |

Native class skills added for coverage gaps: `hunt-crlf`, `hunt-xpath`, `hunt-csv-injection`, `hunt-email-injection`, `hunt-hpp`, `hunt-xs-leak`, `hunt-css-injection`, `hunt-cache-deception`, `hunt-webhook`, `hunt-client-desync`.

Imported skills are catalogued in [`docs/imported-skills.md`](docs/imported-skills.md) and [`docs/imported-extras.md`](docs/imported-extras.md). Each carries an AIYZEN EXHAUSTION OVERLAY with identity and version ladders, an exhaustion contract, forced pivots and an evidence contract.

### Entry points

Each part of the work has one owner. Load the owner, not a duplicate.

| Job | Entry point |
|---|---|
| Scope and policy | `scope-policy` |
| Campaign control | `campaign-autopilot` |
| Test and finding ledger | `state-log` |
| Estate discovery | `asset-harvest` |
| Coverage audit | `host-coverage` |
| URL and JS discovery | `url-js-harvest` |
| Canonicalization and parameters | `url-normalization` |
| Endpoint and secret mining | `js-endpoint-mining` |
| Source recovery | `js-deobfuscation` |
| Data exposure | `info-disclosure` |
| People and breach intelligence | `osint-footprint` |
| Identity and SSO abuse | `identity-impersonation` |
| Zendesk ticket exposure | `zendesk-hunt` |
| Compound paths | `chain-hunt` |
| Depth matrix and pivots | `expansion-loop` |
| Per-round and final audit | `what-did-imiss` |
| Independent challenge | `advisor-consult` |
| Final draft gate | `hostile-gate-runner` |
| Evidence and packaging | `evidence-pack` |
| Report routing | `report-director` |
| HackerOne report | `hackerone-report` |
| Bugcrowd report | `bugcrowd-report` |
| Durable notes | `obsidian-memory` |

Upstream skills that duplicated an owner are not shipped. The maintenance record is in [`docs/MAINTENANCE.md`](docs/MAINTENANCE.md).

## Report engine

Two standards, one backbone.

### HackerOne

`hackerone-report` covers title, severity, evidence, reproduction, duplicate differentiation, field mapping, lint and package. It keeps the C-level, technical, remainder order and a neutral voice.

### Bugcrowd

`bugcrowd-report` adds VRT selection, P1 to P5 severity rationale, override rules, OOS pre-emption and submission mapping without changing the backbone.

### The one question

Every chain, audit and final gate ends with one question:

> **Is this total kill?**

A confirmed path from an external start to total control, total data, or total money is the strongest result. If the answer is no, the report names the cap and the strongest missing edge. A sample is not total kill.

### Formal proof

Every chain and report must also answer:

> **Are all attack-chains and reports formally proven end to end?**

Every node has evidence, every edge has a transition and a negative control, the final impact is demonstrated, and inferred steps are labeled. If not, the defects go back to the tester skills and return to the gate.

### The backbone

Summary and Impact decide the submission. Every report keeps the order **C-level paragraph, technical paragraph, remainder**. They are not one fixed paragraph count and not one template forced onto every finding. Choose one Summary pattern and one Impact pattern, then keep the invariants.

| Finding | Summary | Impact |
|---|---|---|
| IDOR, data exposure, missing auth | Evidence-led or Standard | Quantified table or Consequence stack |
| Auth bypass, SSO, identity | Standard | Consequence stack |
| Chain or multi-step abuse | Path-led | Chain delta |
| Business logic, payments | Decision-led | Scenario walkthrough or Quantified table |
| Privacy, PCI, regulatory | Decision-led | Compliance map |
| Cloud, infrastructure | Evidence-led | Consequence stack |
| Simple low or medium | Minimal | Consequence stack |

Summary patterns: Standard, Evidence-led, Path-led, Decision-led, Minimal. Impact patterns: Consequence stack, Scenario walkthrough, Quantified table, Chain delta, Compliance map. The order stays C-level, technical, remainder.

Invariants:

- order: C-level paragraph, technical paragraph, remainder;
- verdict in the first two sentences;
- at least one number, count or concrete scope;
- actor, amount or scope, repeatability and precondition;
- worst case explicit;
- navigable consequence chain;
- no paragraph over 6 sentences;
- neutral voice, no emojis, em dashes, en dashes, arrows, ellipses, section signs or decorative symbols;
- no filler vocabulary.

The pattern must fit the finding. If it does not, change the pattern, not the evidence.

### Voice rules

- Neutral. Not aggressive, not defensive.
- Humanized. Short sentences, active voice, concrete nouns, numbers.
- No emojis, no em dashes, no en dashes, no arrows, no ellipses, no section signs, no decorative symbols.
- No filler vocabulary: comprehensive, robust, leverage, seamless, holistic, crucial, utilize.
- The verdict appears in the first sentence of the Summary.
- No paragraph longer than 6 sentences.

### Package

```text
REPORT.md
README.md
poc/
logs/
evidence/
screenshots/
attachments/
SHA256SUMS.txt
```

`report_pack.py pack` builds the bundle and hashes every file. `report_pack.py lint` runs the platform checker. A report is ready for operator review when the claim fits one sentence, every claim has a level and an artifact, the package reproduces in a clean sandbox, severity has a vector and a floor, the nearest duplicate is addressed, and the linter passes.

**Hostile gate.** Before handoff, `hostile-gate-runner` orchestrates the hostile triage pair: `sandbox-triager-mock-run` builds a clean isolated sandbox and produces the evidence bundle by running the reproduction twice with the negative control, then `hostile-gate-judge` answers the hard-question battery in a skeptical first-person voice and returns the two headline verdicts (accept as valid, reproduce exactly) plus PASS or a defect list with an owning skill. A failed gate loops back, then returns to the gate before delivery.

**Compound impact.** When two or more findings combine, `chain-hunt` records the ordered nodes and the verified transition. The report shows standalone impact first, then the confirmed compound path, and labels any inferred step separately.

**Filing rule.** The agent drafts. The operator files. The agent never submits a report, sends an email or message, posts a comment, or shares a link. It prepares the package and the exact submission fields, then stops at READY_FOR_OPERATOR_REVIEW.

## Memory and context

`obsidian-memory` mirrors the campaign into:

```text
Vault/Targets/<target>/Overview.md
Vault/Targets/<target>/Sessions/YYYY-MM-DD.md
Vault/Targets/<target>/Findings/
Vault/Targets/<target>/Dead-Ends.md
Vault/Targets/<target>/Decisions.md
```

Run it after every audit:

```bash
python3 ~/.aiyzen/scripts/obsidian_sync.py --target acme
```

The machine state in `~/recon/acme/` remains authoritative. The vault is the readable mirror for a new session, a handoff, or a human reviewer. Obsidian is local Markdown, so it survives session resets, compaction and vendor changes. NotebookLM or another research tool can summarize external sources, but it is not the operational memory.

## State contract

```text
state/scope.json           scope contract
state/campaign.json        phase, round, history, stop reason
state/loop.jsonl           every test row
state/findings.jsonl       every candidate
state/gaps.tsv             pending matrix cells
state/params.txt           parameter surface
state/deob.tsv             bundle status
urls/                      URL, JS and socket corpora
mine/                      endpoints, proof matrix, verified secrets
findings/                  one evidence folder per finding
audit/                     per-round reports and followups
dist/                      packaged reports
```

Resume from state, never from zero. A new session reads `state/campaign.json`, `audit/followups.jsonl` and the vault overview, then continues.

## Live advisor package

`apps/advisor-live/` is the standing advisor: daemon + prompt plugin + targets config + tests, MIT. It ships with its own installer (`apps/advisor-live/install.sh`) and is wired into bootstrap via `deploy/bin/advisor_ensure.sh` and cron. Cores: state-gated (no change, no call), UNCHANGED never wipes last advice, pre_sync keeps gates fresh.

## Never shipped

Three things stay local, never in git: **API keys** (`env`, `.env`, `~/.aiyzen/env`), **project/campaign data** (`state/`, `Targets/`, `*.duckdb|kuzu|sqlite|db`, vaults), and **Caido binaries** (`tools/caido/`). They are all in `.gitignore`.

## Install AIYZEN

### One command (preferred)

```bash
curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/aiyzen/master/install.sh | bash
```

From a clone, the same thing:

```bash
git clone https://github.com/mrarslanakhtar/aiyzen.git
cd aiyzen
./install.sh
```

The installer is idempotent and ends with a verifier. It installs, in order:

- the `aiyzen` CLI launcher and the engine under `~/.aiyzen` (or `--home`)
- `RULES.md`, `AGENTS.md`, `CLAUDE.md` into the harness config (existing files are backed up)
- the plugins (`vault-autosync`, `advisor-feed`, `auto-fallback`) and the keeper scripts (`advisor_ensure`, `mcp_guard`, `caido_start`, `sync-harnesses`, `aiyzen-sync`, `opencode-snapshot-health`)
- the skill catalogue as symlinks into the harness roots
- the cron keepers (`@reboot` and every minute, de-duplicated), including `hub_feeder`, `skill_sync` and `doctrine_guard`
- the live advisor package `apps/advisor-live/` with `advisor-targets.json`
- `~/.aiyzen/env.example`, then runs `scripts/verify_install.py`

### Configure keys (the only manual step)

```bash
cp ~/.aiyzen/env.example ~/.aiyzen/env    # fill the model keys you have
# or use the harness login:
opencode auth login
```

Nothing else needs editing. Provider keys, campaign data and Caido binaries never enter git.

### Verify, run, stop

```bash
aiyzen doctor                       # environment check
aiyzen init --scope scope.md --target acme
aiyzen run --target acme
aiyzen status --target acme
python3 ~/.aiyzen/scripts/verify_install.py   # all checks, exits 1 with the defect list
```

The verifier proves the automations, rules, plugins, skill links, cron, MCP entries and daemons are all present. Re-run the installer or `scripts/install_automations.py` any time; both are idempotent.

### Options

```
--home DIR      install root (default ~/.aiyzen)
--bin DIR       binary directory (default ~/.local/bin)
--vault DIR     Obsidian vault
--no-skills     skip harness skill links
--no-deps       skip system dependency installation
--no-obsidian   skip vault and MCP configuration
--uninstall     remove the launcher and AIYZEN-owned links (data kept)
```

### Platform

Linux (bash, python3 >= 3.9, git, rsync). Docker is optional (Neo4j, SilverBullet). A WSL host works; the keepers resolve portable paths.

### Installing only the skills

## Install the skills only

```bash
git clone https://github.com/mrarslanakhtar/aiyzen.git ~/aiyzen
~/aiyzen/scripts/link.sh
~/aiyzen/scripts/opencode-commands.sh
python3 ~/aiyzen/scripts/validate-skills.py
```

`link.sh` is idempotent. It replaces symlinks. If a harness already has a real directory for a skill, it moves that directory to `~/.aiyzen-backup/<harness>/<name>.<timestamp>` and links the AIYZEN copy. Set `AIYZEN_BACKUP` to change the backup root.

Build a distributable archive:

```bash
~/.aiyzen/scripts/package.sh
# dist/aiyzen.tar.gz and .sha256
```

| Harness | Skill root |
|---|---|
| omp / agents | `~/.agents/skills` |
| Claude Code | `~/.claude/skills` |
| Codex | `~/.codex/skills` |
| OpenCode | `~/.config/opencode/skills` |
| Hermes | `~/.hermes/skills` |

Restart the harness after install so it rescans skill roots and commands.

### Updating the imported layer

```bash
git -C /path/to/Claude-BugHunter pull
python3 ~/.aiyzen/scripts/import_claude_bughunter.py --src /path/to/Claude-BugHunter
python3 ~/.aiyzen/scripts/import_recon_skills.py --src /path/to/recon-skills
~/.aiyzen/scripts/link.sh
~/.aiyzen/scripts/opencode-commands.sh
```

The importer keeps the upstream body intact, refreshes the hardening overlay, and records provenance. Maintenance details are in [`docs/MAINTENANCE.md`](docs/MAINTENANCE.md).

## Usage

### AIYZEN CLI

```bash
aiyzen init --scope scope.md --target acme
aiyzen run --target acme
aiyzen status --target acme
aiyzen audit --target acme
aiyzen chain --target acme
aiyzen advise --target acme
aiyzen reality --target acme
aiyzen gate --target acme
aiyzen obsidian --target acme
aiyzen killshot --target acme
```

### OpenCode

```text
/campaign-autopilot acme
/scope-policy acme
/what-did-imiss acme
/hackerone-report
/bugcrowd-report
/hunt-idor acme
```

Or describe the task and let the matching skill load. Imported skills trigger by topic: GraphQL, JWT, SSRF, race, SAML, OAuth, mobile, web3.

### Claude Code, Codex, Hermes

Invoke by name in the prompt:

```text
Use scope-policy on scope.md, then campaign-autopilot on acme.
After every round use what-did-imiss. When the audit is covered, use report-director.
```

### Scripts directly

```bash
python3 scripts/scope_check.py show   --scope ~/recon/acme/state/scope.json
python3 scripts/campaign_loop.py next --target acme
python3 scripts/round_audit.py        --target acme --round 3
python3 scripts/state_log.py summary  --target acme
python3 scripts/obsidian_sync.py      --target acme
python3 scripts/report_pack.py pack   --report REPORT.md --out dist/acme-idor
```

## Recipes

### Full campaign

```text
Read the scope file. Build the contract with scope-policy.
Initialize campaign-autopilot with a six round budget.
Run recon to saturation, rank, surface, then hunt.
After every round run the audit and route every follow-up to its owner.
Continue until the audit is covered and no P1 gap is open.
Draft one report per root cause with report-director and package it.
```

### Single class deep dive

```text
Run hunt-idor on api.acme.com with the identity ladder.
Record every test with state-log. Prove the strongest object read, then chain it
to a write or an account takeover if the state allows. Run the audit before closing.
```

### Zendesk support portal

```text
Use zendesk-hunt on target.tld.
Confirm the Zendesk Guide host and the registration endpoint.
Run Playbook A. If signup verifies email, run Playbook B.
Test five high-value identities with a clean session each.
Record every Guide view, capture twenty real screenshots, dump the tickets,
then hand the evidence to report-director.
If there is no public program, run the disclosure outreach section, log every
recipient and follow-up in outreach.tsv, and replace bounced addresses.
```

### Chain a lead

```text
Use chain-hunt after validation.
Record every confirmed finding as a node. Propose edges where one output is the input of another.
Test the cheapest edge with a request and a negative control. Update state/chains.jsonl.
Score the compound impact and hand confirmed chains to report-director.
```

### Report rewrite

```text
Use report-director with hackerone-report. Rewrite the Summary and Impact first in the
C-level, technical, remainder order. Keep the voice neutral. Run the linter and rebuild the package.
```

### Stalled hunt

```text
Run the audit. Take the highest-score follow-up. Execute the forced pivots from the
owning skill. Do not close the class until the pivot has a killing request.
```

### Post-hunt audit

```text
Use what-did-imiss in final mode on ~/recon/acme/. Read state first, then the report.
Write audit/MISSED.md and gaps_audit.tsv, hand each follow-up to its owner.
If nothing meaningful was missed, say so and show the coverage numbers.
```

## Validation

```bash
python3 scripts/validate-skills.py
```

Native skills: frontmatter, required sections, gate block. Imported skills: provenance, aggression overlay, exhaustion contract, evidence contract, upstream markers. Both: referenced tools on `PATH` and `bash -n` on code blocks. Imported syntax issues are warnings because some upstream snippets use illustrative placeholders.

Public-content guard:

```bash
python3 scripts/check_public.py
```

It scans tracked text files for private corpus strings, local paths, native-skill report links, literal passwords, key shapes and unexpected email domains. CI runs both checks on every push and pull request.

## Tools

The validator knows 97 binaries:

- DNS and hosts: subfinder, amass, assetfinder, chaos, findomain, dnsgen, alterx, puredns, shuffledns, massdns, dnsx, tlsx, asnmap, cdncheck, mapcidr, naabu, uncover, urlfinder, httpx
- URLs and crawling: gau, waybackurls, waymore, waybackpack, subjs, getJS, katana, hakrawler, gospider, cariddi, meg, feroxbuster, gobuster, dirsearch, uro, anew, qsreplace, unfurl
- JavaScript: jsluice, jsmine, LinkFinder, SecretFinder, xnLinkFinder, mantra, JSA, trufflehog, gitleaks, gitjacker, git-dumper, apkleaks, noseyparker, shhgit, unwebpack-sourcemap, sourcemapper, js-beautify, synchrony, webcrack, retire
- OSINT: theHarvester, spiderfoot, holehe, maigret, blackbird, sherlock, ghunt, h8mail, social-analyzer, dnstwist, s3scanner, cloud_enum, socialscan, nexfil, instaloader, censys, photon, metagoofil, recon-ng, exiftool
- Testing: nuclei, dalfox, interactsh-client, ffuf, semgrep, playwright, frida, objection, slither, forge

API keys improve chaos, uncover, censys, h8mail and some theHarvester sources. A missing key is a documented gap, not an empty result.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Slash commands missing | harness not restarted | restart after `opencode-commands.sh` |
| Skill not listed | symlink missing | run `link.sh`, check the root |
| Scope check rejects everything | no allow rule matched | inspect `scope.json`, fix the input file |
| Allowed host rejected | pattern is exact | use `*.domain` or `**.domain` |
| Campaign does not advance | phase artifact missing | read `campaign.json` history and `next` |
| Audit always incomplete | state not logged | every test must call `state_log.py append` |
| Round adds nothing | surface saturated for now | use forced pivots, then audit again |
| Report linter fails | path or shape issue | fix the first error, rerun |
| Package does not reproduce | external path | embed the file, rebuild hashes |
| Vault note stale | sync not run | run `obsidian_sync.py` after the audit |

## Extending

### Engine skill

1. Create `skills/<name>/SKILL.md` with frontmatter: name, description, author, license, platforms.
2. Keep the anchors: MISSION, IRON RULES, DEPTH CONTRACT, OUTPUT, and a GATES or SEVERITY block.
3. Use only tools listed in the validator or update the list.
4. Every bash block must pass `bash -n`.
5. Update the catalogue and chain in this README.
6. Run `link.sh` and `opencode-commands.sh`, then open a pull request.

### Imported skill

Do not hand-edit an imported SKILL.md. Improve the overlay template in `scripts/import_claude_bughunter.py`, re-run the importer, then relink. Assign each skill one category: hunt, platform, recon, mobile, web3 or method. Add the name to `EXCLUDE` in the importer if a native skill already owns the job.

## Doctrine

- Never stop below Critical/P1. A finding closes only with two different-premise loops, a named hard gate and a reopen condition, recorded with `escalation_log.py`.
- A finding without ledger rows has not been escalated; `total_kill: true` requires a verify artifact.
- `category_loop next` returns the escalation action first, `report_gate.py` blocks promotion, TOP ranks unproven findings above coverage.
- Only Critical/High are reported; the agent drafts and the operator files.

## Safety

This engine is for authorized testing: a bug bounty program in scope, a signed pentest engagement, or a lab. Before running:

- confirm the target is in scope and record exclusions in the contract;
- keep secrets and recovered artifacts out of public repositories;
- redact personal data in notes and reports;
- do not bulk-download customer data to prove a leak;
- respect rate limits and API terms;
- keep state changes read-only unless the scope and the operator allow them.

## License

- Engine skills and scripts: MIT, Muhammad Arslan Akhtar.
- Report standards: MIT, merged from `hackerone-report-template` and `bugcrowd-report-template`.
- Imported skills: upstream content from Claude-BugHunter, copyright Sachin Sharma, CC BY 4.0. The aggressive overlay is a derivative under the same terms. Attribution is kept in every frontmatter and in `NOTICE-CLAUDE-BUGHUNTER`.

See `LICENSE`, `LICENSE-CLAUDE-BUGHUNTER`, `LICENSE-CONTENT-CLAUDE-BUGHUNTER`, `LICENSE-HACKERONE-REPORT`, `LICENSE-BUGCROWD-REPORT`, `NOTICE-CLAUDE-BUGHUNTER`, `NOTICE-RECON-SKILLS` and `NOTICE-REPORT-TEMPLATES`.

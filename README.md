# arsenal-skills

A complete offensive security engine for AI coding agents. One scope contract, one campaign loop, one audit trail, one evidence standard, and two report standards built for triagers and bounty decision makers.

The repository contains **105 skills**:

- **20 native skills** that implement the engine: scope, campaign control, recon, surface mining, identity, audit, memory, evidence and reporting.
- **85 imported and hardened skills** from [Claude-BugHunter](https://github.com/elementalsouls/Claude-BugHunter): 58 vulnerability classes, 13 method skills, 6 platform matrices, 4 recon skills, 2 mobile pipelines and 2 web3 audits.
- **Two report standards**, HackerOne and Bugcrowd, merged from their dedicated repositories and rewritten around a fixed Summary and Impact backbone.

The engine is built from **97 verified local tools**. Every native command block passes `bash -n`. Imported skills keep their upstream body and receive an aggressive exhaustion overlay.

Operator runbook: [`docs/ENGINE.md`](docs/ENGINE.md). Imported skill catalogue: [`docs/imported-skills.md`](docs/imported-skills.md). Public-content policy: [`PUBLIC_CONTENT.md`](PUBLIC_CONTENT.md). Version: `4.0.0`.

The native corpus is anonymized: no client names, private report ids, personal data, passwords or local paths. Imported skills keep public upstream report references with provenance in frontmatter and notice files.

## What makes this an engine

Most skill collections stop at knowledge. This one closes the loop:

1. **Scope becomes code.** A scope or policy file is parsed into `engagement.json` with default-deny matching. Every request can be checked before it is sent.
2. **The campaign has a controller.** `campaign-autopilot` sequences recon, ranking, surface mining, hunting, validation, audit and reporting. It owns rounds, budgets, checkpoints and resume.
3. **Every round ends with an audit.** `round-audit` computes coverage from state files and emits owned follow-ups. Gaps become the next round's worklist.
4. **Every test is recorded.** `state-log` gives all native and imported skills one shared row format, so coverage and resume do not depend on memory.
5. **Every finding is evidenced.** `evidence-pack` captures request, response, redaction, hashes and a clean-sandbox reproduction.
6. **Every report has a backbone.** Summary and Impact follow a fixed three-part shape, written in neutral language for both the triager and the business reader.
7. **Context survives the session.** `obsidian-memory` mirrors state into an Obsidian vault while the machine state remains authoritative.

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
        +--> audit      round-audit -> followups.jsonl
        |                    |
        |                    +--> next round worklist
        |
        +--> report     report-director -> hackerone-report | bugcrowd-report
        |
        +--> memory     obsidian-memory (mirror, not source of truth)
```

The loop is deliberately narrow at the top and wide at the bottom: one controller, many specialists.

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

Then run:

```bash
# 1 scope contract
python3 ~/arsenal-skills/scripts/scope_check.py init \
  --input scope.md --name acme \
  --out ~/recon/acme/state/scope.json

# 2 campaign
python3 ~/arsenal-skills/scripts/campaign_loop.py init \
  --scope ~/recon/acme/state/scope.json --target acme --max-rounds 6

# 3 run, or inspect first
python3 ~/arsenal-skills/scripts/campaign_loop.py status --target acme
python3 ~/arsenal-skills/scripts/campaign_loop.py next   --target acme
python3 ~/arsenal-skills/scripts/campaign_loop.py run    --target acme --max-rounds 6

# 4 report and package
python3 ~/arsenal-skills/scripts/report_pack.py lint --report REPORT.md --platform hackerone
```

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
| audit | deterministic coverage and gap ledger | every follow-up has an owner |
| report | platform standard, lint, package | package reproduces and lints |

A round is one hunt pass, one validation pass, one audit. `campaign_loop.py run` handles the transitions. The controller stops on rounds, minutes, scope change, a P1 that needs confirmation, or two rounds with no new evidence.

Every audit writes `audit/round-N.md`, `audit/round-N.json` and `audit/followups.jsonl`. The next round reads the ledger, not the chat.

## Native skill catalogue

| Skill | Version | Role |
|---|---|---|
| `scope-policy` | 3.0.0 | parse scope and policy, default-deny contract |
| `campaign-autopilot` | 3.0.0 | phases, rounds, budget, checkpoints, resume |
| `round-audit` | 3.0.0 | deterministic per-round coverage and owned gaps |
| `state-log` | 3.0.0 | shared test and finding ledger |
| `asset-harvest` | 3.0.0 | whole-estate host acquisition |
| `host-coverage` | 3.0.0 | disposition algebra and gap queue |
| `url-js-harvest` | 3.0.0 | URL, JS, form and socket discovery |
| `url-normalization` | 3.0.0 | canonicalization and parameter surface |
| `js-endpoint-mining` | 3.0.0 | endpoints, parameters, secrets, proof matrix |
| `js-deobfuscation` | 3.0.0 | map ladder, unpack, chunk graph, dependency triage |
| `info-disclosure` | 3.0.0 | sensitive-data exposure and blast radius |
| `osint-footprint` | 3.0.0 | company, people, documents, breach, credentials |
| `identity-impersonation` | 4.0.0 | helpdesk, SSO, mail, token, brand identity |
| `expansion-loop` | 3.0.0 | 20-cell matrix, priority scoring, forced pivots |
| `what-did-imiss` | 1.0.0 | final adversarial audit and gap ledger |
| `evidence-pack` | 3.0.0 | capture, redact, hash, clean-sandbox package |
| `report-director` | 3.0.0 | route, enforce backbone, lint, package |
| `hackerone-report` | 3.0.0 | HackerOne report standard |
| `bugcrowd-report` | 3.0.0 | Bugcrowd VRT and P-level report standard |
| `obsidian-memory` | 3.0.0 | durable target notes and session mirror |

Imported skills are catalogued in [`docs/imported-skills.md`](docs/imported-skills.md). They cover 58 `hunt-*` classes, 13 method skills, 6 platform matrices, 4 recon skills, 2 mobile pipelines and 2 web3 audits. Each carries an ARSENAL AGGRESSION OVERLAY with identity and version ladders, an exhaustion contract, forced pivots and an evidence contract.

## Report engine

Two standards, one backbone.

### HackerOne

`hackerone-report` covers title, severity, evidence, reproduction, duplicate differentiation, field mapping, lint and package. It keeps the three-part Summary and Impact shape and a neutral voice.

### Bugcrowd

`bugcrowd-report` adds VRT selection, P1 to P5 severity rationale, override rules, OOS pre-emption and submission mapping without changing the backbone.

### The backbone

Summary and Impact are the two sections that decide the submission. Both follow a fixed shape.

**Summary**

1. Plain explanation in 2 or 3 lines: what is broken, who is affected, what they lose, worst realistic case.
2. Technical explanation in 3 or 4 lines: the exact missing control, where it fails, what the system does instead, what was executed, one or two numbers.
3. Navigation layer: bullets, numbers or a compact table that walks root cause to impact to consequence to worst case, then the fix and the cost of leaving it.

**Impact**

1. C-level impact in 3 or 4 lines: who loses what, how much, how often, worst case.
2. Technical mechanism: reachable state, precondition, why the control fails, what was executed, the numbers that make it real.
3. Consequence sections: one subheading or numbered item per consequence, each with actor, amount or scope, repeatability and precondition. Add only the frameworks the finding touches: privacy, PCI DSS, business continuity, regulatory, technical blast radius.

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
python3 ~/arsenal-skills/scripts/obsidian_sync.py --target acme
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

## Install

```bash
git clone https://github.com/mrarslanakhtar/arsenal-skills.git ~/arsenal-skills
~/arsenal-skills/scripts/link.sh
~/arsenal-skills/scripts/opencode-commands.sh
python3 ~/arsenal-skills/scripts/validate-skills.py
```

`link.sh` is idempotent. It replaces symlinks. If a harness already has a real directory for a skill, it moves that directory to `~/.arsenal-backup/<harness>/<name>.<timestamp>` and links the arsenal copy. Set `ARSENAL_BACKUP` to change the backup root.

Build a distributable archive:

```bash
~/arsenal-skills/scripts/package.sh
# dist/arsenal-skills-4.0.0.tar.gz and .sha256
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
python3 ~/arsenal-skills/scripts/import_claude_bughunter.py --src /path/to/Claude-BugHunter
~/arsenal-skills/scripts/link.sh
~/arsenal-skills/scripts/opencode-commands.sh
```

The importer preserves the upstream body between stable markers, regenerates the overlay, and keeps `upstream` and `upstream_commit` in every frontmatter.

## Usage

### OpenCode

```text
/campaign-autopilot acme
/scope-policy acme
/round-audit acme
/hackerone-report
/bugcrowd-report
/hunt-idor acme
```

Or describe the task and let the matching skill load. Imported skills trigger by topic: GraphQL, JWT, SSRF, race, SAML, OAuth, mobile, web3.

### Claude Code, Codex, Hermes

Invoke by name in the prompt:

```text
Use scope-policy on scope.md, then campaign-autopilot on acme.
After every round use round-audit. When the audit is covered, use report-director.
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
After every round run round-audit and route every follow-up to its owner.
Continue until the audit is covered and no P1 gap is open.
Draft one report per root cause with report-director and package it.
```

### Single class deep dive

```text
Run hunt-idor on api.acme.com with the identity ladder.
Record every test with state-log. Prove the strongest object read, then chain it
to a write or an account takeover if the state allows. Run the audit before closing.
```

### Report rewrite

```text
Use report-director with hackerone-report. Rewrite the Summary and Impact first in the
three-part shape. Keep the voice neutral. Run the linter and rebuild the package.
```

### Stalled hunt

```text
Run round-audit. Take the highest-score follow-up. Execute the forced pivots from the
owning skill. Do not close the class until the pivot has a killing request.
```

### Post-hunt audit

```text
Use what-did-imiss on ~/recon/acme/. Read state first, then the report.
Write audit/MISSED.md and gaps_audit.tsv, hand each follow-up to its owner.
If nothing meaningful was missed, say so and show the coverage numbers.
```

## Validation

```bash
python3 scripts/validate-skills.py
```

Native skills: frontmatter, required sections, gate block. Imported skills: provenance, aggression overlay, exhaustion contract, evidence contract, upstream markers. Both: referenced tools on `PATH` and `bash -n` on code blocks. Imported syntax issues are warnings because 21 upstream snippets use illustrative placeholders.

Public-content guard:

```bash
python3 scripts/check_public.py
```

It scans tracked text files for private corpus strings, local paths, native-skill program names and report links, literal passwords, key shapes and unexpected email domains. CI runs both the skill validator and the public-content guard on every push and pull request.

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

### Native skill

1. Create `skills/<name>/SKILL.md` with frontmatter: name, description, version, author, license, platforms.
2. Keep the anchors: MISSION, IRON RULES, DEPTH CONTRACT, OUTPUT, and a GATES or SEVERITY block.
3. Use only tools listed in the validator or update the list.
4. Every bash block must pass `bash -n`.
5. Update the catalogue and chain in this README.
6. Run `link.sh` and `opencode-commands.sh`, then open a pull request.

### Imported skill

Do not hand-edit an imported SKILL.md. Improve the overlay template in `scripts/import_claude_bughunter.py`, re-run the importer, then relink. Assign each skill one category: hunt, platform, recon, mobile, web3 or method.

## Safety

This engine is for authorized testing: a bug bounty program in scope, a signed pentest engagement, or a lab. Before running:

- confirm the target is in scope and record exclusions in the contract;
- keep secrets and recovered artifacts out of public repositories;
- redact personal data in notes and reports;
- do not bulk-download customer data to prove a leak;
- respect rate limits and API terms;
- keep state changes read-only unless the scope and the operator allow them.

## License

- Arsenal-native skills and scripts: MIT, Muhammad Arslan Akhtar.
- Report standards: MIT, merged from `hackerone-report-template` and `bugcrowd-report-template`.
- Imported skills: upstream content from Claude-BugHunter, copyright Sachin Sharma, CC BY 4.0. The aggressive overlay is a derivative under the same terms. Attribution is kept in every frontmatter and in `NOTICE-CLAUDE-BUGHUNTER`.

See `LICENSE`, `LICENSE-CLAUDE-BUGHUNTER`, `LICENSE-CONTENT-CLAUDE-BUGHUNTER`, `LICENSE-HACKERONE-REPORT`, `LICENSE-BUGCROWD-REPORT`, `NOTICE-CLAUDE-BUGHUNTER` and `NOTICE-REPORT-TEMPLATES`.

# arsenal-skills

Eleven aggressive recon and audit skills for AI coding agents, built from a locally installed arsenal of **97 verified binaries**. The point is simple: an agent should not stop at the apex, should not stop because a crawler returned, and should not confuse a quiet page with a finished engagement.

Version 3 removes the early-exit rules that made v2 polite. Skills now end on **evidence of exhaustion** (every source done, every host dispositioned, every cell marked, growth saturated) rather than on a timer, a tool default, or a "diminishing returns" feeling. Where v2 said "stop", v3 says "mutate the frontier and re-enter".

## What changed in v3

| Area | v2 | v3 |
|---|---|---|
| End conditions | exit gates, "ROI gone", timebox-style stops | exhaustion contracts plus re-entry triggers |
| Asset discovery | passive sources, one brute pass | source-parity ledger, ASN/CIDR, PTR, vhost, AXFR, SAN feedback, 4+ label recursion |
| Coverage | tested vs untested | six-state disposition algebra, gap queue, origin discovery |
| URL harvesting | crawl then fuzz | every host and port, sitemap/robots/well-known, forms, sockets, zero-yield diagnosis |
| JS mining | three engines, list endpoints | four engines, proof matrix (method x host x auth), parameter typing, GraphQL ops, secret verification |
| Deobfuscation | map or unpack, then move on | eight-rung map ladder, unpack/read ladder, chunk graph, dependency triage |
| Orchestration | 12-cell matrix, break at 1% growth | 20-cell matrix, priority scoring, 15 forced pivots, mutation instead of break |
| Disclosure | fixed path list | artifact classes, veracity classifier, blast-radius model, chain to capability |
| Identity | 6 playbooks, "one sample then stop" | 13 playbooks, privilege-delta matrix, token-stage checklist, cross-host replay |
| Output | per-skill files | one shared state contract (`state/*.tsv`, `findings/`) that resumes |

## Skill catalogue

| Skill | Version | Bucket | Depth | Primary output |
|---|---|---|---|---|
| `expansion-loop` | 3.0.0 | campaign orchestrator, breadth x depth | L0-L6 | `state/loop.jsonl`, `gaps.tsv`, `findings/` |
| `asset-harvest` | 3.0.0 | whole-estate host acquisition | L0-L5 | `hosts.txt`, `state/sources.tsv`, `expansion.jsonl` |
| `host-coverage` | 3.0.0 | completeness and disposition audit | L0-L5 | `state/disposition.tsv`, `gaps.tsv` |
| `url-js-harvest` | 3.0.0 | URL, JS, form and socket discovery | L1-L6 | `urls/clean.txt`, `urls/js.txt`, `urls/ws.txt` |
| `url-normalization` | 3.0.0 | canonicalization and parameter surface | per-round | `urls/*.txt`, `state/params.txt`, `inject_queue.txt` |
| `js-endpoint-mining` | 3.0.0 | endpoint, param and secret mining | L2-L6 | `mine/urls.txt`, `proof.tsv`, `verified.tsv` |
| `js-deobfuscation` | 3.0.0 | source recovery and dependency triage | L2-L7 | `deob/*.src`, `state/deob.tsv` |
| `info-disclosure` | 3.0.0 | sensitive-data exposure | L2-L7 | `disclosure/classified.tsv`, `hits.txt` |
| `osint-footprint` | 3.0.0 | company, people, breach, documents | L1-L7 | `osint/*`, `state/identities.jsonl` |
| `identity-impersonation` | 4.0.0 | helpdesk, SSO, mail, token, brand identity | L1-L7 | `identity/*`, `registrations.tsv`, `tokens/` |
| `what-did-imiss` | 1.0.0 | post-hunt coverage audit and gap ledger | A1-A6 | `audit/MISSED.md`, `audit/gaps_audit.tsv` |

Every skill keeps the same four anchors: **MISSION**, **IRON RULES**, **DEPTH CONTRACT**, **OUTPUT**, plus decision gates and handoff. That structure is machine-validated.

## Architecture

```
expansion-loop  (drives everything; growth <1% mutates, never exits)
   |
   +-> asset-harvest --------> host-coverage -------> gap queue = not done
   |        |                      |
   |        v                      v
   |   url-js-harvest -------> js-endpoint-mining -------> js-deobfuscation
   |        |                      |                          |
   |        |                      +--> url-normalization <----+
   |        |                      +--> info-disclosure
   |        |
   |        +--> websocket / API / param testing (downstream hunts)
   |
   +-> osint-footprint ----> identity-impersonation ----> accounts, sessions, tickets
   +-> info-disclosure  ----> credentials ----> expansion-loop auth/session cells
   |
   +-> what-did-imiss  (after every hunt: rebuild coverage, emit prioritized follow-ups)
```

Chain order matters:

1. `asset-harvest` → `host-coverage` (nothing proceeds while a host is undispositioned).
2. `url-js-harvest` → `url-normalization` → `js-endpoint-mining` → `js-deobfuscation` → back to mining.
3. `osint-footprint` → `identity-impersonation` → `expansion-loop` identity cells.
4. `info-disclosure` runs in parallel on every host and chains discovered credentials into `expansion-loop`.
5. Any new host from any skill re-enters `asset-harvest`; any new endpoint re-enters `url-normalization`; any new bundle re-enters `js-deobfuscation`.
6. `what-did-imiss` runs after every hunt and before the final report; each follow-up it emits goes back to the owning skill.

## Install

```bash
git clone https://github.com/mrarslanakhtar/arsenal-skills.git ~/arsenal-skills
~/arsenal-skills/scripts/link.sh              # symlink into all five harness roots
~/arsenal-skills/scripts/opencode-commands.sh # /skill slash commands for OpenCode
~/arsenal-skills/scripts/validate-skills.py   # or: python3 scripts/validate-skills.py
```

`link.sh` is idempotent: it replaces symlinks, never real directories, so one `git pull` updates every harness at once.

| Harness | Skill root |
|---|---|
| omp / agents | `~/.agents/skills` |
| Claude Code | `~/.claude/skills` |
| Codex | `~/.codex/skills` |
| OpenCode | `~/.config/opencode/skills` |
| Hermes | `~/.hermes/skills` |

Manual install for one harness:

```bash
ln -sfn ~/arsenal-skills/skills/asset-harvest ~/.config/opencode/skills/asset-harvest
```

Restart the harness after install so it re-scans skill roots and commands.

## Use

### OpenCode

Skills are discovered from `~/.config/opencode/skills` and exposed to the agent. Two ways to invoke:

```text
/asset-harvest example.com
/expansion-loop example.com
```

or ask the agent to use a skill by name; the `skill` tool loads it.

Each generated command reads the skill file and executes it as the procedure, not as a summary. Commands pass `$ARGUMENTS` as the target, and refuse to start without a target.

### Claude Code / Codex / Hermes

Invoke by name in the prompt:

```text
Use the asset-harvest skill on example.com, then host-coverage, then url-js-harvest.
```

Claude Code also supports skill auto-discovery from `~/.claude/skills`.

### Plain shell / any agent

The skills are Markdown procedures; read one and run the pipeline manually. Every command block is `bash -n` clean.

## Quick start: full estate pass

```bash
T=example.com
~/arsenal-skills/scripts/campaign-shard.sh probe  "$T" 50
~/arsenal-skills/scripts/campaign-shard.sh triage "$T"
~/arsenal-skills/scripts/campaign-shard.sh agent  "$T" 25
~/arsenal-skills/scripts/campaign-shard.sh status "$T"
```

Close the campaign with the `what-did-imiss` audit before writing anything up.

| Mode | What it does | Model needed |
|---|---|---|
| `probe` | liveness + status + title + tech for every host, sharded, resumable | no |
| `triage` | rank deep candidates by login/api/dev/admin signals | no |
| `agent` | one fresh OpenCode session per shard over the deep subset | yes |
| `agent-all` | same but every host in `hosts.txt`, no triage shortcut | yes |
| `status` | hosts, probe count, deep count, gaps pending | no |

Rule: shell does volume, model does judgment. `agent-all` exists because triage can be wrong; use it when coverage matters more than budget.

## Recipes

### 1. First contact on a new target

```text
Use expansion-loop to set up ~/recon/<target>/.
Run asset-harvest to saturation, then host-coverage until gaps.tsv is empty.
Run url-js-harvest over every host in hosts.txt.
Then url-normalization and js-endpoint-mining on every JS bundle.
Report the 20-cell matrix status and the top 10 leads with evidence.
```

### 2. JavaScript deep dive

```text
Use url-js-harvest with JS execution on every host.
Run js-endpoint-mining on js.txt with four engines.
Run js-deobfuscation on every bundle; re-mine recovered source.
Verify every secret against its issuing service and record capability.
Return: proof matrix, verified secrets, API roots, auth-diff candidates.
```

### 3. Disclosure sprint

```text
Use info-disclosure on every host and port.
Classify every artifact as shell, placeholder, real or unknown.
Clone every exposed .git. Verify every secret. Quantify blast radius.
Chain any credential into expansion-loop auth/session cells.
```

### 4. Identity sprint

```text
Use osint-footprint to build the email and alias census.
Use identity-impersonation playbooks A-M on every helpdesk, SSO, invite and reset path.
Replay every session and token across hosts.
Report privilege delta, cross-host replay, and one redacted sample per data class.
```

### 5. A stalled hunt

```text
Read state/loop.jsonl and state/gaps.tsv.
Pick the highest-score open cell.
Run the forced pivots from expansion-loop: second-order, version drift,
method swap, parameter pollution, header tenancy, race, notification loop.
Do not declare nothing found until every pivot has a killing request.
```

### 6. Post-hunt audit

```text
Use what-did-imiss on ~/recon/<target>/.
Read state files first, then the report. Rebuild host, endpoint, parameter, bundle,
identity and cell coverage from artifacts. Find untested surface, weak evidence,
tool failures and unwalked chains. Do not repeat tests that already have the same
identity and outcome. Write audit/MISSED.md and audit/gaps_audit.tsv, then hand
each follow-up to its owning skill. If nothing meaningful was missed, say so and
show the coverage numbers that justify it.
```

Run this after every hunt and before the final report. It is read-only by default: it recommends, it does not re-run the campaign.

## Output and state contract

All skills write under `~/recon/<target>/`:

```
hosts.txt                 in-scope hosts
state/known.txt           append-only name corpus with provenance
state/live.txt            resolvable hosts and DNS records
state/ports.txt           host:port
state/disposition.tsv     one state per host
state/gaps.tsv            untested cells or hosts
state/loop.jsonl          every tested node, identity and result
state/params.txt          parameter surface
urls/clean.txt            canonical URL corpus
urls/js.txt               JS bundle corpus
urls/ws.txt               websocket corpus
mine/urls.txt             extracted endpoints
mine/proof.tsv            endpoint proof matrix
mine/verified.tsv         verified secrets and capability
deob/                     recovered source
disclosure/               artifacts and classification
osint/                    identities, emails, documents
identity/                 signup, sessions, tokens, tickets
findings/                 one file per proven finding
audit/MISSED.md           post-hunt audit report
audit/gaps_audit.tsv      machine-readable gap ledger
audit/host_coverage.tsv   hosts discovered vs tested
audit/tool_failures.tsv   zero-yield sources, failed fetches, invalid maps
```

Resume from state files, never from zero. `loop.jsonl` and `gaps.tsv` are the campaign's memory; `findings/` is the deliverable.

## The exhaustion model

A skill is done when its DEPTH CONTRACT is satisfied, not when a tool returns:

- **asset-harvest:** every source ran, two passes add <1%, every namespace re-queried.
- **host-coverage:** `tested + queued + excluded + wildcard + dead + parked == total`.
- **url-js-harvest:** every host ledger `done`, every family fuzzed, two passes add <1% URLs.
- **js-endpoint-mining:** every bundle mined, every candidate proved, every secret verified or demoted.
- **js-deobfuscation:** every bundle mapped or unpacked or classified `saturated` with the failing rung named.
- **info-disclosure:** every host/class marked, every artifact classified, every secret attempted.
- **osint-footprint:** every identity has accounts/breach/pattern status, every host fed back.
- **identity-impersonation:** every playbook A-M marked, every token stage decoded, every host replayed.
- **expansion-loop:** no open high-impact cell, every dead end has a killing request, two mutation rounds add nothing.

Thin results are not exhaustion. They are a signal to execute the FORCED PIVOTS section of the relevant skill.

## Validation

```bash
python3 scripts/validate-skills.py
```

Checks frontmatter, required sections, gate blocks, referenced tools on `PATH`, and `bash -n` on every code block. CI runs the same script on push and pull request:

```text
.github/workflows/validate.yml
```

Add a skill and CI enforces the same contract automatically.

## Tool requirements

The validator knows 97 binaries. Core groups:

- **DNS and hosts:** `subfinder amass assetfinder chaos findomain dnsgen alterx puredns shuffledns massdns dnsx tlsx asnmap cdncheck mapcidr naabu uncover urlfinder httpx`
- **URLs and crawling:** `gau waybackurls waymore waybackpack subjs getJS katana hakrawler gospider cariddi meg feroxbuster gobuster dirsearch uro anew qsreplace unfurl`
- **JavaScript:** `jsluice jsmine LinkFinder SecretFinder xnLinkFinder mantra JSA trufflehog gitleaks gitjacker git-dumper apkleaks noseyparker shhgit unwebpack-sourcemap sourcemapper js-beautify synchrony webcrack retire`
- **OSINT:** `theHarvester spiderfoot holehe maigret blackbird sherlock ghunt h8mail social-analyzer dnstwist s3scanner cloud_enum socialscan nexfil instaloader censys photon metagoofil recon-ng exiftool usufy.py mailfy.py searchfy.py phonefy.py`
- **Testing (referenced by pivots):** `nuclei dalfox interactsh-client kxss nomore403 graphw00f corsy`

Install the missing pieces with your package manager or `go install`; the validator prints `WARN` for any referenced tool not on `PATH` but does not fail on warnings.

API keys improve `chaos`, `uncover`, `censys`, `h8mail`, `github` search and some `theHarvester` sources. A missing key is a documented gap, not an empty result: record it in `state/sources.tsv` or the gap ledger.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Slash commands missing | harness not restarted | restart after `opencode-commands.sh` |
| Skill not listed | symlink missing | run `scripts/link.sh`, check root |
| `asset-harvest` returns <20 hosts | source quota/key or wrong domain | inspect `state/sources.tsv`, fix parity before brute |
| puredns output ≈ input | wildcard DNS | capture wildcard A record per namespace, filter |
| zero JS from crawl | SPA without render | use katana `-jc`, check inline scripts |
| every fuzz hit 200 | soft-404 | add `-C 404 --filter-lines` |
| map 200 but unpack fails | HTML returned instead of JSON | validate `{"version":3` before unpacking |
| secrets found but none verify | format matches only | demote to informational, keep as pattern corpus |
| coverage never closes | classifier wrong | audit `disposition.tsv`; a host needs exactly one state |
| loop grows forever | missing normalization | run `url-normalization` before replay |
| CI fails on a new skill | missing section or bad bash | run validator locally, fix first error |

## Extending

1. Create `skills/<name>/SKILL.md` with frontmatter (`name` must equal the directory, plus `description`, `version`, `author`, `license`, `platforms`).
2. Keep the anchor sections: `MISSION`, `IRON RULES`, `DEPTH CONTRACT`, `OUTPUT`, and a `GATES` or `SEVERITY` block.
3. Use only tools listed in `KNOWN_TOOLS`, or update the validator list first.
4. Every `bash` block must pass `bash -n`.
5. Add the skill to the catalogue and chain diagram in this README.
6. Run `scripts/link.sh` and `scripts/opencode-commands.sh`, then open a PR. CI validates.

## Safety

These skills are for authorized testing: bug bounty in scope, a signed pentest engagement, or a lab. They generate traffic, resolve names and read public data. Before running:

- confirm the target is in scope and note exclusions in `state/excluded.tsv`;
- keep secrets and recovered artifacts out of public repos;
- redact personal data in notes and reports;
- never bulk-download customer data to prove a leak;
- respect rate limits on CT, archives and APIs; the skills cache and pace by default.

## License

MIT. Author: Muhammad Arslan Akhtar.

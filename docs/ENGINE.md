# Engine runbook

This is the operator view of the AIYZEN engine. The README explains what it is; this file explains how to run it, what each state file means, and where to resume.

## 1. Contract

Create `scope.md` from the program page or statement of work. Minimum fields:

```markdown
## In scope
- example.com
- *.example.com

## Out of scope
- staging.example.com
- example.com/admin/*

## Seeds
- https://example.com

## Excluded classes
- clickjacking
```

Build the contract:

```bash
python3 ~/.aiyzen/scripts/scope_check.py init \
  --input scope.md --name example --out ~/recon/example/state/scope.json
```

Matching semantics:

| Rule | Matches | Does not match |
|---|---|---|
| `example.com` | apex | `api.example.com` |
| `*.example.com` | subdomains | apex |
| `**.example.com` | apex and subdomains | other domains |
| `10.0.0.0/24` | IP range | public IPs |
| `example.com/admin/*` | path prefix | other paths |
| `/^https:\/\/api\./` | full URL regex | non-matching URLs |

Default is deny. A matching out-of-scope rule wins over an in-scope rule.

## 2. Campaign state machine

```text
recon -> rank -> surface -> hunt -> validate -> chain -> audit
                                  ^              |
                                  +---- gaps ----+
                                           |
                                           v
                                         advisor? -> report -> hostile -> done
                                                    |  ^
                                                    |  |
                                                    +--+  fail: owner skill, rebuild, re-gate
```

Initialize (legacy backend of `aiyzen run`; the agent-facing loop is `category_loop.py`):

```bash
python3 ~/.aiyzen/scripts/campaign_loop.py init \
  --scope ~/recon/example/state/scope.json --target example --max-rounds 6
```

Run a phase, then inspect:

```bash
python3 ~/.aiyzen/scripts/campaign_loop.py next --target example
python3 ~/.aiyzen/scripts/campaign_loop.py run  --target example --once
python3 ~/.aiyzen/scripts/campaign_loop.py status --target example
```

Run continuously:

```bash
python3 ~/.aiyzen/scripts/campaign_loop.py run \
  --target example --max-rounds 6 --max-minutes 240
```

Dry run, no model calls:

```bash
python3 ~/.aiyzen/scripts/campaign_loop.py run --target example --dry-run
```

The default agent command is `opencode run --agent build --auto`. Override with `--agent-cmd` or `AIYZEN_AGENT_CMD`.

## 3. Rounds and audit

A round is:

1. Read `audit/followups.jsonl` from the previous round, or `state/rank.tsv` in round one.
2. Hunt the highest-score worklist in the identity ladder.
3. Validate candidates with `triage-validation`.
4. Prove transitions with `chain-hunt`.
5. Run `round_audit.py`.
6. Route the new follow-ups to their owners.

Chain ledger:

```bash
python3 ~/.aiyzen/scripts/chain_log.py summary --target example
```

Manual audit:

```bash
python3 ~/.aiyzen/scripts/round_audit.py --target example --round 3
```

Outputs:

```text
audit/round-3.md
audit/round-3.json
audit/followups.jsonl
state/chains.jsonl
```

The audit is deterministic. The model can add judgment, but it cannot change the counts.

## 4. State logging

Every test writes one row:

```bash
python3 ~/.aiyzen/scripts/state_log.py append \
  --target example --host api.example.com --endpoint /api/v2/users \
  --class idor --identity user_b --result 200 --level L3 --score 12 \
  --evidence findings/idor-001.md
```

Every finding writes one row:

```bash
python3 ~/.aiyzen/scripts/state_log.py finding \
  --target example --id idor-001 --class idor --host api.example.com \
  --endpoint /api/v2/users --severity high --status candidate \
  --evidence findings/idor-001.md
```

Summary:

```bash
python3 ~/.aiyzen/scripts/state_log.py summary --target example
```

Identity ladder: `anon -> user_a -> user_b -> staff -> admin -> tenant_b`.

## 5. Memory

```bash
python3 ~/.aiyzen/scripts/obsidian_sync.py --target example
```

Writes:

```text
Vault/Targets/example/Overview.md
Vault/Targets/example/Sessions/YYYY-MM-DD.md
```

The machine state under `~/recon/example/` remains authoritative. The vault is the readable mirror for a new session, handoff, or human review.

## 6. Evidence and reporting

Capture into `findings/<id>/`:

```text
poc/
logs/
evidence/
screenshots/
SHA256SUMS.txt
```

Build and lint:

```bash
python3 ~/.aiyzen/scripts/report_pack.py pack \
  --report REPORT.md --platform hackerone --out dist/example-idor-001 \
  --poc poc --logs logs --evidence evidence --screenshots screenshots

python3 ~/.aiyzen/scripts/report_pack.py lint \
  --report REPORT.md --platform hackerone --package dist/example-idor-001
```

Report standards:

- `hackerone-report`
- `bugcrowd-report`
- `report-director`

Summary and Impact are the backbone. Both keep the order:

1. C-level paragraph.
2. Technical paragraph.
3. Navigation layer with root cause to impact to consequence.

Impact Part 3 adds only the framework consequences the finding supports: privacy, PCI DSS, business continuity, regulatory, technical blast radius.

Voice: neutral, humanized, active, concrete. No emojis, no em dashes, no arrows, no decorative symbols. No paragraph over six sentences in the backbone sections.

## 7. Advisor and hostile gates

At a checkpoint, `deep_check.py` decides whether an independent advisor pass is due:

```bash
python3 ~/.aiyzen/scripts/deep_check.py --target example
```

`advisor-consult` receives a factual snapshot, not the chat, and answers what was missed, which findings share a root cause, which edge is forced, what the strongest edge enables, and what ten requests would prove. Anchored advice goes back into the worklist.

## 7a. The two questions

Every chain, audit, advisor pass and final gate answers:

1. **Is this total kill?** If yes, show the path to control, data or money. If no, name the cap.
2. **Are all attack-chains and reports formally proven end to end?** If not, list the proof defect and send it back to the tester.

## 7b. Reality check

Run the agreement check before the advisor and the hostile gate:

```bash
python3 ~/.aiyzen/scripts/reality_check.py --target example
```

It flags confirmed findings without evidence, confirmed chains without a transition, no counter-hypotheses, no rejected idea, and no independent advisor. A pass where every claim is accepted is treated as incomplete.

## 8. Hostile gate

Before handoff, run the final gate:

```bash
python3 ~/.aiyzen/scripts/hostile_gate.py   --report REPORT.md --package dist/example-idor-001   --json-out audit/hostile.json
```

`hostile-gate-runner` orchestrates the hostile triage pair. `sandbox-triager-mock-run` copies the report and package to a clean sandbox, reproduces every step literally twice, runs the negative control and emits the evidence bundle. `hostile-gate-judge` then answers the hard-question battery from that bundle and attacks the Summary, Impact, evidence, scope, duplicate and severity. PASS or PASS WITH NOTES goes forward. FAIL routes each P0/P1 defect to its owning skill, then returns to the gate.

## 9. Operator handoff

The agent drafts. The operator files.

- The agent never submits a report, sends an email or message, posts a public comment, or shares a report link.
- It prepares the package, the platform fields, the recipient list and the exact message, then stops at READY_FOR_OPERATOR_REVIEW.
- If a skill says submit, send or share, read it as prepare for the operator.
- Test actions defined by a skill, such as registering an account or receiving mail in a mailbox you control, are not filing.

## 10. Checkpoints and stop conditions

Checkpoint when:

- the round budget or minute budget is reached;
- a P1 candidate needs a state-changing confirmation;
- scope changes;
- the audit is covered and no P1 follow-up is open;
- two rounds add no new evidence.

A checkpoint is not a completed engagement. Resume from `state/campaign.json`; never restart from zero unless the state is corrupt, and never delete evidence to restart clean.

## 11. Exit codes

| Script | Code | Meaning |
|---|---|---|
| scope_check | 0 | in scope |
| scope_check | 2 | out of scope |
| scope_check | 3 | invalid input |
| deep_check | 0 | advisor decision printed |
| reality_check | 0 | agreement risk printed |
| chain_log | 0 | added or updated |
| chain_log | 3 | invalid chain or missing id |
| hostile_gate | 0 | pass |
| hostile_gate | 1 | defects |
| round_audit | 0 | covered |
| round_audit | 1 | incomplete |
| campaign_loop | 0 | ran or reported |
| campaign_loop | 3 | agent command missing |
| report_pack | 0 | packed or lint passed |
| report_pack | 3 | missing report or checker |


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


## Tools

The validator knows 97 binaries:

- DNS and hosts: subfinder, amass, assetfinder, chaos, findomain, dnsgen, alterx, puredns, shuffledns, massdns, dnsx, tlsx, asnmap, cdncheck, mapcidr, naabu, uncover, urlfinder, httpx
- URLs and crawling: gau, waybackurls, waymore, waybackpack, subjs, getJS, katana, hakrawler, gospider, cariddi, meg, feroxbuster, gobuster, dirsearch, uro, anew, qsreplace, unfurl
- JavaScript: jsluice, jsmine, LinkFinder, SecretFinder, xnLinkFinder, mantra, JSA, trufflehog, gitleaks, gitjacker, git-dumper, apkleaks, noseyparker, shhgit, unwebpack-sourcemap, sourcemapper, js-beautify, synchrony, webcrack, retire
- OSINT: theHarvester, spiderfoot, holehe, maigret, blackbird, sherlock, ghunt, h8mail, social-analyzer, dnstwist, s3scanner, cloud_enum, socialscan, nexfil, instaloader, censys, photon, metagoofil, recon-ng, exiftool
- Testing: nuclei, dalfox, interactsh-client, ffuf, semgrep, playwright, frida, objection, slither, forge

API keys improve chaos, uncover, censys, h8mail and some theHarvester sources. A missing key is a documented gap, not an empty result.

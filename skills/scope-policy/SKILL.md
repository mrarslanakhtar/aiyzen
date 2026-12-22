---
name: scope-policy
part: recon
description: "Ingest a scope or policy file and turn it into a deterministic engagement contract: in-scope assets, out-of-scope assets and paths, seeds, excluded bug classes, method and rate rules. Default deny, deny wins, and a checker every skill uses before sending a request. Use at the start of every engagement and whenever scope changes."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# scope-policy

> **Tooling path.** Shared tools live at the AIYZEN root. Set `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/.aiyzen/scripts ] && echo $HOME/.aiyzen || echo $HOME/arsenal-skills )}"` once, then read every `scripts/<name>.py` below as `python3 "$AIYZEN_ROOT"/scripts/<name>.py`. Tools that ship inside a skill are referenced relative to that skill instead.

## MISSION

> **DOCTRINE OVERRIDE (read first).** `~/.config/opencode/DOCTRINE.md` section 1 wins over the deny-wins rule below for anything the target owns, operates, is affiliated with, is a subsidiary or parent of, or is otherwise connected to. An out-of-scope label is a **scope-expansion trigger, not a stop sign**: record the asset and the connection, keep the lead open, and pursue it. Never drop a lead because a file says out of scope. Example: the PlanetHoster operator ruled that affiliated and connected assets stay in scope even when the program brief lists only five anchors, and reports on those owned assets are still filed. "Deny wins" applies only to infrastructure owned by an unrelated third party that the target merely subscribes to, and even then it is an authorization-blocked lead, never a closed one.

Convert a human scope or policy document into machine-enforced rules before the first request. Every later skill checks the rule set. An asset that does not match an in-scope pattern is out of scope by default, and any matching out-of-scope rule wins.

For a Bugcrowd program the authoritative scope and brief come from the Hacker API, not a hand-typed file: `aiyzen fetch-scope --target <name> --bugcrowd <engagement-code>` (needs `BUGCROWD_API_TOKEN`, the token from https://bugcrowd.com/settings/api_credentials). It writes `state/scope.json` and `scope.md`, backs up any existing ones, and keeps the campaign scope snapshot in sync. List engagements with `python3 scripts/bugcrowd_fetch.py --list`. The fetched scope still goes through this skill's normalize/deny-wins contract before any request. Deep reference: `references/bugcrowd-live-fetch.md` (slug→UUID, scope endpoint, pagination, operator-overrule rule).

## IMPACT CONTRACT

The scope carries the engagement's target, not just its bounds. `scope.json.impact_contract` holds:

- `impact_target`: ordered classes to chase, default `fund_loss > auth_bypass > pii_mass > priv_esc > gated_data > tamper`.
- `min_value`: the value bar a finding must reach to be reportable (default 15).
- `max_mediums_reported`: how many medium/low findings may enter a report (default 1).
- `p1_deadline_round`: by this round a P1 lead must exist or the campaign redirects (default 2).
- `payout_weights`: per-class multipliers from the program reward range.

`scope_check.py` carries it through normalize/init and `campaign_loop.py` injects it into every phase prompt, so the target is in front of the agent every round, not buried in one skill.

## IRON RULES
1. **Read the policy, do not infer it.** Program page, statement of work, or engagement letter is the source.
2. **Default deny.** No matching allow rule means no request.
3. **Deny wins.** If both lists match, the out-of-scope rule wins.
4. **Paths and methods are part of scope.** A host can be in scope while a path or verb is excluded.
5. **Excluded bug classes are respected.** A valid bug in an excluded class is not submitted.
6. **Wildcards have exact semantics.** `*.example.com` covers subdomains, `example.com` covers the apex, and `**.example.com` covers both.
7. **Every request is checked.** The checker is deterministic code, not a model judgment.
8. **Scope changes re-open the contract.** New asset, new exclusion, or new rule means a new `engagement.json` and a re-audit.

## DEPTH CONTRACT
- **S0** read the source document and list every asset, exclusion and rule.
- **S1** normalize names: lower case, IDNA, ports, trailing dots, wildcard semantics, CIDR.
- **S2** emit `engagement.json` with `name`, `in_scope`, `out_of_scope`, `seeds`, `excluded_classes`, `rules`.
- **S3** verify with positive and negative checks, including a third-party host and an excluded path.
- **S4** wire the contract into `campaign_loop` and every skill prompt.
- **S5** re-audit when scope changes or a new asset is discovered.

## PIPELINE
```bash
T=target.tld
mkdir -p "${AIYZEN_CAMPAIGN:-$HOME/work/$T}/state"

# 1 ingest: Markdown, JSON or simple YAML
python3 scripts/scope_check.py init \
  --input scope.md --name "$T" --out "${AIYZEN_CAMPAIGN:-$HOME/work/$T}/state/scope.json"

# 2 review what was parsed before trusting it
python3 scripts/scope_check.py show --scope "${AIYZEN_CAMPAIGN:-$HOME/work/$T}/state/scope.json"

# 3 positive and negative checks
python3 scripts/scope_check.py check "https://$T/" --scope "${AIYZEN_CAMPAIGN:-$HOME/work/$T}/state/scope.json"
python3 scripts/scope_check.py check "https://staging.$T/" --scope "${AIYZEN_CAMPAIGN:-$HOME/work/$T}/state/scope.json"
python3 scripts/scope_check.py check "https://$T/admin/" --scope "${AIYZEN_CAMPAIGN:-$HOME/work/$T}/state/scope.json"

# 4 filter every discovered URL list before testing
python3 scripts/scope_check.py filter \
  --scope "${AIYZEN_CAMPAIGN:-$HOME/work/$T}/state/scope.json" \
  --input "${AIYZEN_CAMPAIGN:-$HOME/work/$T}/urls/all.txt" \
  --out "${AIYZEN_CAMPAIGN:-$HOME/work/$T}/urls/in_scope.txt" \
  --dropped "${AIYZEN_CAMPAIGN:-$HOME/work/$T}/urls/out_of_scope.txt"
```

## CONTRACT FORMAT
```json
{
  "name": "acme",
  "in_scope": ["acme.com", "*.acme.com", "10.0.0.0/24", "/^https:\\/\\/api\\.acme\\.com\\/v2\\//"],
  "out_of_scope": ["staging.acme.com", "acme.com/admin/*", "partners.acme.com"],
  "seeds": ["https://acme.com", "https://api.acme.com"],
  "excluded_classes": ["clickjacking", "self-xss"],
  "rules": {
    "max_rps": 5,
    "max_concurrency": 4,
    "intrusive_allowed": false,
    "allowed_methods": ["GET", "POST"]
  }
}
```

Rule types:
| Type | Example | Meaning |
|---|---|---|
| exact host | `acme.com` | apex only |
| subdomain wildcard | `*.acme.com` | any subdomain, not the apex |
| both | `**.acme.com` | apex and subdomains |
| CIDR | `10.0.0.0/24` | IP range |
| path | `acme.com/admin/*` | path prefix on that host |
| regex | `/^https:\/\/api\./` | full URL pattern |

## POLICY QUESTIONS
Answer these before testing:
1. Which platform and program, and which asset identifier is exact?
2. Which assets are explicitly out of scope, including paths and third parties?
3. Which bug classes are excluded or low priority?
4. Which methods are allowed, and which change state?
5. What are the rate and concurrency limits?
6. Are credentials, test accounts, or a test tenant provided?
7. What is the disclosure and safe-harbor rule?
8. What is the reporting language and severity scale?

An unanswered question becomes a written assumption in `state/scope.json` under `rules`, not a silent default.

## GATES (routing, never decorative)
| Gate | Signal | Action |
| A | No in-scope asset parsed | stop and re-read the source; never guess |
| B | Wildcard and apex both needed | use `**.domain` or list both explicitly |
| C | Excluded path or method | filter before the request, not after the finding |
| D | Third-party host under a wildcard | record it with the association proof; unrelated third-party infrastructure stays authorization-blocked, never dead |
| E | Scope changed during the engagement | regenerate the contract and rerun the audit |
| F | Request lacks a scope check | log it as a tool gap and recheck before testing |

## OUTPUT
```
state/scope.json          machine contract
state/scope.md            normalized human copy
urls/in_scope.txt         filtered URL list
urls/out_of_scope.txt     dropped URLs with the rule that dropped them
```

## EVIDENCE AND FALSE-POSITIVE DISCIPLINE

1. **A finding is a request, a response and a control.** Without the control, it is a hypothesis.
2. **Label the evidence.** OBSERVED, DERIVED, INFERRED, HYPOTHESIS.
3. **A 200 is not success.** Parse the body; error bodies and silent discards return 200.
4. **Minimum proof.** One record plus a count, never a bulk extract.
5. **No impact, no finding.** If it cannot chain and cannot demonstrate a consequence, it is a note.

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| scope | `state/scope.json`, `scope.md`, program rules | what may be touched |
| vault | `Overview.md`, `Sessions/`, `Evidence/` | what was already mapped |
| corpus | subs, DNS, CT, ASN, JS-derived hosts | the raw surface |
| engine state | `recon/`, `mine/`, coverage ledger | what is tested and what is not |
| prior findings | filed exclusions | do not re-map a closed host as new |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## ROUTING AND BOUNDARY

**This skill owns:** Ingest a scope or policy file and turn it into a deterministic engagement contract: in-scope assets, out-of-scope assets and paths, seeds, excluded bug classes, method and rate rules.

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
|---|---|
| mapping is done and the class needs testing | the matching `hunt-*` from the `total-kill` router |
| a primitive appeared while mapping | `escalation-on-landing` |
| need one path from surface to an asset | `total-kill` |
| coverage doubt or a suspected skip | `what-did-imiss`, `recon-ledger` |
| ownership or scope question | `recon-scope-triage`, `scope-policy` |
| a secret or credential surfaced | `info-disclosure`, then `escalation-on-landing` |

## AGGRESSION HOOK

Mapping is not progress until a primitive exists. A host list, a path list and a JS bundle are inputs, not results. Push until the map names a testable surface for a specific class, or record the exact gate that stops it.

**Planner output:** `state/recon/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF
`campaign_loop` reads `state/scope.json` in every phase prompt. Skills consult it to know what is associated, not to veto: an out-of-scope label is an expansion trigger (operator rule), and every associated asset is recorded with its proof before any request. The final audit treats a dropped associated asset as lost coverage, not as enforcement.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If another section says submit, send or share, read it as prepare for the operator.
- Test actions defined by the skill, such as registering an account or receiving mail in a mailbox you control, are not filing.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `asset-harvest` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).

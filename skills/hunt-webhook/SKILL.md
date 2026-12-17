---
name: hunt-webhook
part: test
description: "Hunt inbound and outbound webhook weaknesses: missing signature, weak or replayable signature, timestamp gaps, SSRF via callback URL, event injection, cross-tenant delivery and retry abuse."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# hunt-webhook: callback trust

## MISSION
Find a webhook endpoint that trusts a request it should verify, or a webhook sender that can be pointed somewhere it should not. Prove a forged event, a replayed event, an internal fetch, or a delivery to the wrong tenant.

## IRON RULES
1. Map both directions: inbound events and outbound callbacks.
2. Check signature presence, algorithm, secret strength and timestamp window.
3. Replay a valid event and a modified event.
4. Test the callback URL for SSRF, redirect and DNS rebinding.
5. Check whether the event id is idempotent and tenant-scoped.
6. Test retry behavior; a retry storm is a separate finding.
7. Record the raw body and the signature header.

## DEPTH CONTRACT
- **L1** endpoint discovered → **L2** event accepted → **L3** signature or auth gap → **L4** forged or replayed state → **L5** SSRF, cross-tenant or financial effect.
- Exhaustion: every event type, every provider, every callback field.
- Re-entry: new event, new secret, new integration.

## TESTS
| Test | Method |
|---|---|
| Missing signature | send a valid body with no signature |
| Wrong signature | flip one byte |
| Replay | resend the same event and id |
| Old timestamp | send a stale timestamp |
| SSRF | point the callback at an internal host |
| Cross-tenant | send tenant A's event id with tenant B's token |
| Event injection | add an unknown event type or extra fields |

## PIPELINE
```bash
T=target.tld; O="$HOME/recon/$T"; W="$O/webhook"; mkdir -p "$W"
curl -sk -X POST "https://$T/webhook" -H 'Content-Type: application/json' \
  --data '{"id":"evt_test","type":"payment.succeeded","data":{"amount":1}}' \
  -D "$W/response.h" -o "$W/response.b"
cat "$W/response.h"
```

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | signature absent | send modified body and check state |
| B | signature present | test wrong secret, algorithm and timestamp |
| C | replay accepted | duplicate the event and check side effect |
| D | callback SSRF | use interactsh and internal targets |
| E | cross-tenant | swap tenant id or event owner |
| F | retry storm | send duplicate events and measure |

## OUTPUT
```
$O/webhook/response.h
$O/webhook/response.b
$O/webhook/events.tsv
```

## EVIDENCE AND FALSE-POSITIVE DISCIPLINE

1. **A finding is a request and a response and a control.** Without the control that rules out the benign explanation, it is a hypothesis.
2. **Label the evidence.** OBSERVED, DERIVED, INFERRED, HYPOTHESIS. Never let an inference inherit the label of an observation.
3. **A 200 is not success.** Parse the body. An error body, a silent discard or an empty list is a failure, and many APIs return 200 with all three.
4. **Minimum proof.** One record plus a count, never a bulk extract, never another tenant's data beyond what proves the class.
5. **No impact, no finding.** If it cannot chain to an asset and cannot demonstrate a consequence, it is a note, and notes do not go in the report.

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| engine state | `recon/`, host matrix, `state/scope.json` | hosts, ports, protocols in scope |
| vault | `Overview.md`, `Chains/`, prior protocol findings | what was concluded |
| headers and config | CDN, cache, CORS, HSTS, certificate chain | the front-end behaviour |
| DNS and CT | CNAME, SAN, PTR | origins and names behind the edge |
| proxy notes | request smuggling and cache tests already run | avoid repeating a failed parser test |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## ROUTING AND BOUNDARY

**This skill owns:** Hunt inbound and outbound webhook weaknesses: missing signature, weak or replayable signature, timestamp gaps, SSRF via callback URL, event injection, cross-tenant delivery and retry abuse.

**It does not:** escalate, chain, prove or report. Those belong to the skills below, and a confirmed result must leave this skill immediately.

| If you need | Load |
| the finding is confirmed and needs to get stronger | `escalation-on-landing` |
| the payload will not land | `exploit-completion` |
| the same shape should be checked elsewhere | `hunt-variant` |
| two findings should combine | `chain-hunt` |
| it needs formal proof | `verification-gate` |
| the campaign needs one path to an asset | `total-kill` |
| too many weak leads to rank | `impact-first` |
| something untested is suspected | `what-did-imiss` |

## AGGRESSION HOOK

A poisoned response is a waypoint. Push until a second, clean client receives it. A parser differential is a waypoint to cache poison, auth bypass or credential capture. A dangling record is a waypoint to cookie scope, OAuth redirect or CSP, not a report on its own.

**Escalation handoff:** on any confirmed result, load `escalation-on-landing` and open a ledger row before anything else. If the campaign needs a single path to an asset rather than another finding, load `total-kill`.

**Planner output:** `state/tests/hunt-webhook/results.jsonl`, one row per test with `surface`, `test`, `result`, `confidence`, `next_skill`.


## CONFIRMATION (hard)

A finding is `confirmed` only when all three exist in the same step: the request and response in `raw/`, the `evidence:` path, and a dedup verdict (`distinct | same-root-cause | duplicate`). Otherwise it stays a lead.

## HANDOFF
SSRF -> `hunt-ssrf`; signature crypto -> `hunt-jwt-crypto` only if JWT; race -> `hunt-race-condition`; report -> `report-director`.
## FILING RULE (hard)
- The agent drafts. The operator files.
- Never submit, send or share the report, an email, a message or a link.
- Prepare the package and stop at READY_FOR_OPERATOR_REVIEW.

## AGGRESSION ENRICHMENT (inbound + outbound)
- **Inbound:** missing signature, weak HMAC (crack the secret from a signed sample), replay (timestamp/window/nonce), event injection (extra fields, type confusion), method/verb tamper.
- **Outbound (callback URL):** SSRF to loopback/metadata, blind via OAST, redirect to attacker, auth-header leak.
- **Cross-tenant:** can tenant A's event reach tenant B's endpoint / can A forge B's event.
- **Bound:** prove a state change or an OAST hit, not just 200.
| Gate | Signal | Action |
|---|---|---|
| no signature verify | forge event | record replay |
| timestamp unchecked | replay old event | escalate |
| callback hits 169.254.169.254 | SSRF | hunt-ssrf/cloud |

## RECURSIVE HUB LOOP
Each bypass -> row -> `aiyzen-hub feed`; re-read leads before the next event. Escalate on replay/SSRF; chain cross-tenant to `chain-hunt`.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `escalation-on-landing` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).

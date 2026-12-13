---
name: hunt-padding-oracle
part: test
description: "Hunt padding-oracle and crypto-misuse bugs: CBC padding oracles that let an attacker decrypt AND forge cookies/tokens/state without the key, ECB block repetition, static IVs, weak-hash MACs, and token-confusion. Use on ASP.NET ViewState, Rails/Java session cookies, and home-grown encrypted blobs."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# hunt-padding-oracle: make the decryption tell you the key

## MISSION
When an app encrypts state into a cookie, hidden field or token, a differential error on
decryption is an oracle: recover plaintext byte-by-byte, then forge arbitrary plaintext
(a cookie for an admin). ECB leaks structure; a static IV leaks the first block; a
weak-hash MAC is forgeable.

## IRON RULES
1. Confirm the value is CBC/ECB and attacker-mutable, not signed-only.
2. Establish a STRONG differential signal (padding error vs valid) before automating.
3. One byte-flip per request so padding validity is attributable.
4. Capture baseline + flipped request/response as evidence.
5. Decrypt a small proof, then forge one authoritative value (admin flag).
6. Record the oracle signal and request count; park if the signal is weak/timing-only.

## DEPTH CONTRACT
- **L1** identify candidate blob -> **L2** confirm mode + mutability -> **L3** get a padding signal -> **L4** decrypt one block -> **L5** forge a target -> **L6** prove access.
- Exhaustion: signal classified (strong/weak/none), decrypt or forge shown, or bounded with the signal recorded.

## TOOLS
`padbuster`, `openssl`, `python3` (byte-flip), `xortool`, `hashcat`/`john` (weak MAC), Burp for the byte-flip loop.

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | bucket 403 on all / empty body | baseline + one-byte flip; no delta = no oracle |
| B | `--cookie` value base64/hex, len % 16 = 0 | CBC candidate |
| C | `__VIEWSTATE` / Java `JSESSIONID` long / Rails `_session` | classic oracle target |
| D | padding errors directly surfaced (500 "bad padding") | strong; automate |
| E | only timing differs | weak; sample and bound |

## OUTPUT
```
state/tests/hunt-padding-oracle/results.jsonl  typed rows
state/tests/hunt-padding-oracle/raw/            baseline + flipped requests
```

## ROUTING AND BOUNDARY
| If you need | Load |
|---|---|
| forge admin then hit admin-only | `hunt-auth-bypass`, `hunt-ato` |
| after a confirmed forge | `escalation-on-landing` |
| chain the forged state to an asset | `chain-hunt`, `total-kill` |
| proof gate | `verification-gate` |

**Planner output:** `state/tests/hunt-padding-oracle/results.jsonl`, one row per test with `surface`, `test`, `result`, `confidence`, `next_skill`.

## INPUTS
| Source | Take | Why |
|---|---|---|
| responses | cookies/tokens/hidden fields | oracle candidates |
| `state/leads.jsonl` | prior leads | dedupe |
| JS bundle | encrypt path | confirm scheme |

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit or share.
- Prepare the package and exact fields, then stop at READY_FOR_OPERATOR_REVIEW.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "$AIYZEN_ROOT"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "$AIYZEN_ROOT"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
3. **Next owner** - `escalation-on-landing` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).

## AGGRESSION
Do not stop at one candidate: sweep every sibling (names, payloads, states), push confirms to `escalation-on-landing`, and record bounds only after two full sweeps add nothing.

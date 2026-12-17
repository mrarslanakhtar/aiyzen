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

## TECHNIQUE MATRIX (deep)
| Vector | Test | Payload |
|---|---|---|
| CBC padding oracle | flip last byte of block N-1, watch error vs valid | padbuster URL COOKIE 16 -cookies "s=..." |
| CBC bit-flip (known plaintext) | flip bit in block N-1 to change block N | xor target byte |
| ECB block replay | duplicate a block, reorder blocks | swap equal 16-byte blocks |
| Static IV | same first block leaks equality | two IDs share prefix -> same ciphertext block |
| MAC-then-encrypt | tamper ciphertext, MAC still validates (broken order) | forge without key |
| Token confusion | swap token type/audience, alg none | jwt_tool -M at -T |
| Weak MAC (CRC32/hash) | forge tag offline | hashcat -m 11500 |

```bash
# padding oracle automate
padbuster "https://t/check" "ENC" 16 -cookies "auth=ENC" -encoding 0
# python byte-flip loop skeleton
python3 - <<'EOF'
# flip last byte of prev block, classify response, recover byte-by-byte
EOF
```

## RECURSIVE HUB LOOP
One oracle -> typed row -> `aiyzen-hub feed`; re-read leads before the next block. A confirmed forge -> `hunt-auth-bypass`/`hunt-ato`; chain the forged state to an asset -> `chain-hunt`/`total-kill`. Stop only when decrypt/forge proven or the signal is weak and bounded.

## TOOL MAP
| Tool | Use |
|---|---|
| padbuster | automated CBC oracle |
| openssl | aes-128-cbc decrypt/encrypt blocks |
| python3 | byte-flip loop + response classifier |
| hashcat / john | weak MAC / hash forge |
| jwt_tool / jwt-cracker | token confusion / weak secret |
| curl / Burp | capture baseline + flipped control |

## FAILURE MODES
| Symptom | Cause | Fix |
|---|---|---|
| every flip same response | no oracle / generic error page | find a distinguishing field/size |
| signal only on last byte | padding only at end | fix preceding blocks first |
| response identical for valid+invalid | app swallows decrypt error | try length/timing/redirect |
| rate-limited | per-IP throttle | slow, rotate, or batch |
| forged value rejected elsewhere | signature/MAC checked downstream | find where MAC is verified |

## REAL-CASE PATTERNS
- **ASP.NET ViewState** with MAC disabled: decode `__VIEWSTATE`, padbuster it, forge a payload with ysoserial gadget -> RCE.
- **Rails `_session` cookie (pre-4.0)** encrypt-only: padding oracle -> forge admin flag.
- **Custom `auth=` blob** (base64, len%16=0): flip to change role, prove admin route.
- **ECB app config**: identical blocks reveal structure; reorder blocks to swap fields.
## AGGRESSION
Do not stop at one candidate: sweep every sibling (names, payloads, states), push confirms to `escalation-on-landing`, and record bounds only after two full sweeps add nothing.


## CONFIRMATION (hard)

A finding is `confirmed` only when all three exist in the same step: the request and response in `raw/`, the `evidence:` path, and a dedup verdict (`distinct | same-root-cause | duplicate`). Otherwise it stays a lead.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `escalation-on-landing` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).

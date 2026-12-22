---
name: recon-injection-mapping
part: recon
description: "Map every injection-candidate endpoint and input BEFORE class hunts run: params, JSON body fields, headers, cookies, path segments, file/XML/template inputs, and where each reaches a sink (SQL/NoSQL/OS/template/LDAP/XPath/XML/SSRF/redirect). Emits a ranked injectable queue per class so hunt-sqli/ssti/xxe/ldap/xpath/nosqli/ssrf spend budget on real candidates, not every URL. Use after url-normalization, before any injection hunt."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# recon-injection-mapping: aim before you inject

## MISSION
Injection hunts fail when they fuzz every URL equally. This maps, per input, which sink it plausibly
reaches, and emits a ranked queue per class. `hunt-*` then starts at the top, not the bottom.

## IRON RULES
1. Enumerate every input: query, JSON body, form, header, cookie, path, filename, XML/template.
2. Tag each with a sink hypothesis by name/type/behavior (id->SQL/NoSQL, q->SQL/search, template->SSTI, xml->XXE/XPath, url->SSRF/redirect, filter->LDAP/XPath).
3. Rank by reachability + value (money/auth > generic).
4. Prove reachability cheaply (error/timeout/reflection diff), not full exploit.
5. Emit per-class queues; hand each to its `hunt-*`.
6. Disk-first; feed hub with cat/injection markers.

## DEPTH CONTRACT
- L1 inputs -> L2 sink hypothesis -> L3 cheap reachability -> L4 rank -> L5 per-class queue -> L6 feed.
- Exhaustion: every dynamic input mapped; every class queue ranked; two passes no new input.

## TOOL MAP
| Tool | Use |
|---|---|
| unfurl/uro/qsreplace | params, dedupe |
| arjun/xnLinkFinder | hidden params |
| ffuf | path/param families |
| jq | JSON body keys |
| gf patterns | sqli/ssrf/redirect/xss buckets |
| curl | reachability (error/300/500 diff) |

## PIPELINE
```bash
O=state/inject; mkdir -p "$O"
cat urls/clean.txt | unfurl keys | sort -u > "$O/params_all.txt"
cat urls/clean.txt | gf sqli  > "$O/q_sqli.txt"; cat urls/clean.txt | gf ssrf > "$O/q_ssrf.txt"
cat urls/clean.txt | gf redirect > "$O/q_redirect.txt"
# JSON body keys from specs + JS
jq -r '..|.properties?//empty|keys[]?' state/specs/*.json 2>/dev/null | sort -u > "$O/json_keys.txt"
# cheap reachability: quote/one-byte -> error/status delta
while read -r u; do b=$(curl -sk -o /dev/null -w '%{http_code}' "$u"); a=$(curl -sk -o /dev/null -w '%{http_code}' "$u'"); [ "$a" != "$b" ] && echo "$u $b->$a" >> "$O/reach.txt"; done < "$O/params_all.txt"
```

## OUTPUT
```
state/inject/{params_all,json_keys,reach}.txt
state/inject/{q_sqli,q_nosqli,q_ssti,q_xxe,q_xpath,q_ldap,q_ssrf,q_redirect,q_shell}.txt
state/tests/recon-injection-mapping/{report.md,report.json,raw/}
```

## ROUTING AND BOUNDARY
| If you need | Load |
|---|---|
| sql | `hunt-sqli` |
| nosql | `hunt-nosqli` |
| template | `hunt-ssti` |
| xml/xxe | `hunt-xxe`, `hunt-xpath` |
| ldap | `hunt-ldap` |
| ssrf/redirect | `hunt-ssrf`, `hunt-open-redirect` |
| os/cmd | `hunt-rce` |

**Planner output:** `state/tests/recon-injection-mapping/results.jsonl` with `surface`,`result`,`confidence`,`next_skill`.
| a C1 path from these assets | `total-kill` |

## INPUTS
| Source | Take | Why |
|---|---|---|
| url-normalization | params | inputs |
| specs | body schema | JSON keys |
| JS | hidden params | discovery |

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | param reflected | xss/redirect bucket |
| B | quote changes status/error | sqli candidate |
| C | xml body | xxe/xpath |
| D | url param | ssrf/redirect |
| E | high-value input | rank to top |

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit or share. Stop at READY_FOR_OPERATOR_REVIEW.


## Executor (2026-12-21): `01_working/loop/param_diff.py` (backlog C14)

Offline: a parameter the old frontend sent and the new one does not is a backend assumption worth testing (mass assignment, ignored filter, legacy flag).

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/param_diff.py" --campaign "$C"
# -> state/params_live.txt  params_hist.txt  params_diff.txt (historical only)
# -> state/params_wordlist.txt   name<TAB>sources(live,hist)
```

Rules:
- Historical-only parameters rank first in the wordlist.
- Pure hex build ids and tracking params (`utm_*`, `fbclid`, `gclid`) are filtered; they are noise.
- A historical-only parameter is a hypothesis for the class hunt, never a finding: pair it with an endpoint that still exists.
- Measured 2026-12-21: historical-only set is dominated by OAuth/redirect names (redirect_uri, state, nonce, code_challenge, scope, resource, callbackUrl) - feed those to the OAuth hunt.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `hunt-sqli` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).

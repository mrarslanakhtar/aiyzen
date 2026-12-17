---
name: hunt-xs-leak
part: test
description: "Hunt cross-site leaks (XS-Leaks) that infer another user's state without reading the response. Covers frame counting, onload timing, cache probing, error events, redirect and CORP/COEP gaps, with a controlled attacker origin and a negative control."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# hunt-xs-leak: cross-site state inference

## MISSION
Find an observable difference in cross-site behavior that reveals state the attacker cannot read. The leak is a boolean oracle: a resource exists, a user is logged in, a search result matches, a redirect happened, or a page took a different path.

## IRON RULES
1. Define the boolean state first; then find an observable that flips with it.
2. Use two controlled states (logged in and logged out, match and no match).
3. A timing difference needs repeated runs and a distribution, not one sample.
4. Frame counting requires the target to be frameable or to leak via `window.length`.
5. Error events and `onload` order are valid oracles only when they are stable.
6. Test `Cross-Origin-Opener-Policy`, `Cross-Origin-Resource-Policy` and `X-Frame-Options`.
7. A leak without attacker control of the triggering page is not a finding.

## DEPTH CONTRACT
- **L1** cross-site embed → **L2** observable difference → **L3** stable oracle → **L4** state inference → **L5** sensitive state or action.
- Exhaustion: every navigable state, every embed type, every cache path.
- Re-entry: new page, new header, new redirect, new cache policy.

## TECHNIQUES
| Technique | Observable |
|---|---|
| Frame counting | `window.length` differs by state |
| Onload timing | fast error vs slow success |
| Cache probing | resource is cached only for a logged-in user |
| Redirect oracle | final URL or history length differs |
| Error event | image or script error only for one state |
| CORP/COEP gap | protected resource is embeddable cross-origin |
| postMessage | a message is accepted only from one state |

## PIPELINE
```bash
T=target.tld; O="$HOME/recon/$T"; X="$O/xs-leak"; mkdir -p "$X"
curl -sk -D "$X/headers-anon.txt" -o /dev/null "https://$T/account"
curl -sk -D "$X/headers-auth.txt" -o /dev/null -b "$X/jar" "https://$T/account"
grep -iE 'cross-origin|x-frame|cache-control|vary' "$X/headers-anon.txt" "$X/headers-auth.txt"
```

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | no observable difference | try another embed, redirect or error event |
| B | timing noisy | run 20 samples and compare distributions |
| C | frame blocked | test `window.open`, COOP and redirect |
| D | cache oracle | test `Vary`, cookies and second identity |
| E | state inferred | quantify false positive rate with a control |

## OUTPUT
```
$O/xs-leak/headers-anon.txt
$O/xs-leak/headers-auth.txt
$O/xs-leak/samples.tsv
```

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| JS bundles | `urls/js.txt`, `mine/`, source maps | sinks, handlers, postMessage listeners |
| engine state | `state/params.txt`, DOM sink inventory | which parameters reach a sink |
| vault | prior XSS/DOM findings, `Chains/` | what was proven and what it reached |
| CSP and headers | policy, trusted types, frame options | the control to bypass |
| privileged origins | admin and support surfaces that render the value | where stored script pays |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## ROUTING AND BOUNDARY

**This skill owns:** Hunt cross-site leaks (XS-Leaks) that infer another user's state without reading the response.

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

`alert(1)` is not a finding. Push to session access, token read, a privileged origin, or a stored path. A DOM sink with no impact is a note, and a note that cannot chain is not worth the report.

**Escalation handoff:** on any confirmed result, load `escalation-on-landing` and open a ledger row before anything else. If the campaign needs a single path to an asset rather than another finding, load `total-kill`.

**Planner output:** `state/tests/hunt-xs-leak/results.jsonl`, one row per test with `surface`, `test`, `result`, `confidence`, `next_skill`.


## CONFIRMATION (hard)

A finding is `confirmed` only when all three exist in the same step: the request and response in `raw/`, the `evidence:` path, and a dedup verdict (`distinct | same-root-cause | duplicate`). Otherwise it stays a lead.

## HANDOFF
Cache -> `hunt-cache-deception`; frame policy -> `hunt-clickjacking`; report -> `report-director`.
## FILING RULE (hard)
- The agent drafts. The operator files.
- Never submit, send or share the report, an email, a message or a link.
- Prepare the package and stop at READY_FOR_OPERATOR_REVIEW.

## SCOPE AND RATE

- Authorized engagements only, inside the program's declared scope. Gathering may be broad; testing stays inside the boundary.
- No denial of service, no stress, no volumetric testing.
- Space requests. Record throttling rather than fighting it.
- Test only with accounts we own, and record which account produced each result.
- Stop and record on repeated 5xx or service degradation.

## AGGRESSION ENRICHMENT (oracles beyond frame count)
- **Oracles:** frame count, `onload` timing, `window.length`, `:target`/scroll, cache probing (resource size), redirect/error events, CORP/COEP absence, `postMessage` handshake, `performance` timing.
- **Controlled setup:** attacker origin with the probe, victim in the same browser, negative control with an authed/unauth pair.
- **Matrix:** cross-origin opener vs iframe vs popup; each oracle per state transition (logged in/out, has object/no object).
- **Bound:** a signal must differ between the two victim states by a stable delta; noise is not a leak.
| Gate | Signal | Action |
|---|---|---|
| oracle fires only for authed victim | state leak | record + size the leak |
| two oracles agree | strengthen, keep | corroborate |
| signal within noise | repeat with control, else park | bound |

## RECURSIVE HUB LOOP
Each oracle -> row -> `aiyzen-hub feed`; re-read leads before the next state. Escalate when the leak reveals an object id or privilege; chain to `hunt-idor` for the actual read.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `escalation-on-landing` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).

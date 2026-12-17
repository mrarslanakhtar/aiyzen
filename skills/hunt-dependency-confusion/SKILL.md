---
name: hunt-dependency-confusion
part: test
description: "Hunt dependency confusion and supply-chain takeover against a target's public package namespaces: npm/PyPI/Gem/Docker namespace squatting, internal-package-name discovery, typosquat, and unpinned resolver confusion. Use when the target ships packages, leaks internal package names in JS/APK/CI, or runs public registries with private deps."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# hunt-dependency-confusion: own the name the build trusts

## MISSION
If a build resolves a private package name from a public registry, publishing a
higher-version package of that name makes the build run your code. Find the internal
package names, check the namespace, and prove resolution reaches your package.

## IRON RULES
1. Discover real internal names (package.json, lockfiles, JS/APK, CI, SBOM) before guessing.
2. Check the public namespace for the exact name AND scope; unclaimed = candidate.
3. Prefer the smallest proof (a benign postinstall beacon / OAST callback).
4. Confirm the resolver prefers public/highest version (private registry not pinned).
5. Record the name, registry, version and the build that would pull it.
6. Never publish without operator go (external action); record the exact publish plan.

## DEPTH CONTRACT
- **L1** collect internal names -> **L2** namespace check -> **L3** resolver behavior -> **L4** controlled publish (if allowed) -> **L5** callback proof -> **L6** impact.
- Exhaustion: every candidate classified (claimed/unclaimed/pinned), proof or bounded blocker recorded.

## TOOLS
`npm view`, `pip index versions`, `gem info`, `docker manifest inspect`, `curl` (registry API), `trufflehog`/`gitleaks` (name leakage), OAST (interactsh) for the callback.

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | name exists public same version | not confusion; check pinning |
| B | name unclaimed public | candidate; check private-elsewhere |
| C | lockfile pins private URL | low; still note |
| D | build resolves public first | strong confusion |
| E | publish not allowed | deliver name+plan to operator |

## OUTPUT
```
state/tests/hunt-dependency-confusion/results.jsonl  typed rows
state/deps/candidates.tsv                            names + registry + status
```

## ROUTING AND BOUNDARY
| If you need | Load |
|---|---|
| CI/config exposure | `hunt-cicd`, `supply-chain-attack-recon` |
| secrets in packages | `info-disclosure` |
| confirmed RCE/impact | `escalation-on-landing`, `chain-hunt` |
| proof gate | `verification-gate` |

**Planner output:** `state/tests/hunt-dependency-confusion/results.jsonl`, one row per candidate with `surface`, `test`, `result`, `confidence`, `next_skill`.

## INPUTS
| Source | Take | Why |
|---|---|---|
| package.json / lockfiles / SBOM | internal names + pins | candidates |
| JS/APK strings | leaked private names | discovery |
| CI configs | registry/resolver setup | confusion check |

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit or share.
- Prepare the package and exact fields, then stop at READY_FOR_OPERATOR_REVIEW.

## TECHNIQUE MATRIX (deep)
| Vector | Test | Command |
|---|---|---|
| Unclaimed name | public namespace check | `npm view NAME` / `pip index versions NAME` / `gem info NAME` |
| Scope squat | check @scope/pkg unused | `npm view @scope/pkg` |
| Typosquat | neighbours of real pkg | damerau/levenshtein list |
| Resolver confusion | public preferred over private | lockfile + install logs |
| Publish proof | benign postinstall beacon | `node -e "require('https').get('https://OAST/')"` |
| Docker namespace | image repo unclaimed | `docker manifest inspect repo/img` |

```bash
# discovery
grep -rhoE '"name": *"[^"]+"' package.json packages/*/package.json 2>/dev/null
pip index versions INTERNAL_PKG 2>&1 | head
npm view INTERNAL_PKG versions --json
```

## RECURSIVE HUB LOOP
Each candidate -> typed row -> `aiyzen-hub feed`; re-read leads before the next namespace. A confirmed resolution -> `escalation-on-landing`; publish plan to operator (external action). Bound only after two full name-sweeps add nothing.

## TOOL MAP
| Tool | Use |
|---|---|
| npm view / pip index / gem info | namespace check |
| lockfiles (package-lock, poetry.lock) | pin/resolver evidence |
| trufflehog / gitleaks | leaked internal names |
| OAST (interactsh) | publish beacon proof |
| docker manifest inspect | container namespace |
| git log / CI configs | private registry setup |

## FAILURE MODES
| Symptom | Cause | Fix |
|---|---|---|
| private pin in lockfile | resolver pinned | note low; try transitive dep |
| name taken public same version | not confusion | check private-elsewhere |
| publish blocked | no token | plan for operator |
| beacon never fires | install skipped | target build that installs |

## REAL-CASE PATTERNS
- **npm internal pkg** leaked in JS: name unclaimed public -> publish higher version -> postinstall beacon on CI build -> RCE.
- **PyPI private dep** with only private index in docs but public default in CI pip: public prefer -> confusion.
- **Docker internal image** `registry.corp/lib` vs public `lib`: unpinned pull -> your image.
- **Scoped package** `@corp/ui` unclaimed: publish -> front-end build imports attacker code.
## AGGRESSION
Do not stop at one candidate: sweep every sibling (names, payloads, states), push confirms to `escalation-on-landing`, and record bounds only after two full sweeps add nothing.


## CONFIRMATION (hard)

A finding is `confirmed` only when all three exist in the same step: the request and response in `raw/`, the `evidence:` path, and a dedup verdict (`distinct | same-root-cause | duplicate`). Otherwise it stays a lead.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `escalation-on-landing` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).

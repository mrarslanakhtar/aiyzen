---
name: code-leak-recon
part: recon
description: "Mine public code and package registries for the target's internals: GitHub orgs/users/gists, npm/PyPI/RubyGems/Maven/Go namespaces, Docker Hub and GHCR images, Postman workspaces. Extracts internal hostnames, API bases, keys, enums and unshipped routes, verifies keys read-only, and feeds hosts to asset-harvest. Use whenever the target has a public GitHub presence or a JS bundle names an internal package."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# code-leak-recon: what shipped before the app

## MISSION
Recover the target's internal surface from public code, packages and images. Unshipped routes, internal hostnames and keys appear here first.

## WHEN TO USE
- A GitHub org/user is found in OSINT.
- A JS bundle references `@company/*` or an internal registry.
- A Docker Hub/GHCR org name follows from the brand.
- Before asset-harvest closes its source list.

## IRON RULES
1. Public sources only. No credential abuse, no private repos.
2. Keys are verified read-only, once, never used to modify anything.
3. Every extracted string carries provenance (repo/file/commit).
4. Shallow clone or API listing with a size cap.
5. One request per second; respect licences.
6. Disk first.

## DEPTH CONTRACT
| Stage | Work | Exit |
|---|---|---|
| G1 identity | orgs/users/publishers from OSINT + brand | list |
| G2 repos | public repos, branches, gists | repo index |
| G3 packages | npm/PyPI/Gem/Docker namespaces | package index |
| G4 extract | hosts, API bases, keys, enums, routes | strings table |
| G5 verify | key read-only check, host resolve | verified rows |
| G6 feed | hosts, keys, leads | nothing only in chat |

## PROTOCOL
```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"; O="$C/osint/code"; mkdir -p "$O/raw" "$O/src"
gh api "users/<org>/repos?per_page=100" > "$O/raw/repos.json" 2>/dev/null || true
git clone --depth 1 --filter=blob:none https://github.com/<org>/<repo> "$O/src/<repo>" 2>/dev/null
grep -rhoE 'https?://[a-zA-Z0-9.-]+\.[a-z]{2,}' "$O/src" | sort -u > "$O/hosts.txt"
grep -rhoE '(sk-[A-Za-z0-9]{16,}|gh[pous]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{20,})' "$O/src" | sort -u > "$O/keys.txt"
curl -sS "https://registry.npmjs.org/-/v1/search?text=<brand>&size=20" > "$O/raw/npm.json"
```

## INPUTS
| Source | Take | Why |
|---|---|---|
| osint-footprint | orgs, users, emails | identity |
| JS bundles | package names, internal hosts | seeds |
| state/estate.json | brands | namespace guesses |
| recon-secrets-config | key patterns | verification |

## OUTPUT
```text
osint/code/repos.json       public repo index
osint/code/src/             shallow clones (capped)
osint/code/hosts.txt        internal hosts from code
osint/code/keys.txt         candidate keys (masked in reports)
osint/code/verified.tsv     key, provider, read-only result
state/tests/code-leak-recon/{report.md,report.json,leads.jsonl}
```

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | org not found | record the zero and the sources |
| B | key candidates | one read-only verify, never use |
| C | repo too large | API listing instead of clone |
| D | internal host | resolve, then asset-harvest |
| E | private/paid package | skip, record |

## ROUTING AND BOUNDARY
**Owns:** public code/package/image mining with provenance.
**Does not:** exploit private repos, abuse keys, or report.

| If you need | Load |
|---|---|
| a primitive surfaced while mapping | `escalation-on-landing` |
| more hosts | `asset-harvest`, `host-coverage` |
| key blast radius | `recon-secrets-config`, `hunt-secrets-config` |
| supply chain | `supply-chain-attack-recon` |
| identity | `osint-footprint` |

**Planner output:** `state/recon/code-leak-recon/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF
- New hosts -> `asset-harvest`. Keys -> `recon-secrets-config`. Packages -> `supply-chain-attack-recon`.

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit, send or publish.


## Executor (2026-12-21): `01_working/loop/code_search.py` (backlog C27)

Search public code for the target's strings and mine the matched files.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/code_search.py" --campaign "$C" --max-files 5
# -> state/code_search.tsv        engine, query, repo, path, url
# -> state/code_search_hosts.txt  hosts found around the matching line
```

Engine reality (2026-12-21):
- `github` (via `gh api search/code`) works: "example.com" 186 results, "example-brand" 3, "example.net" 1,258, the origin IP and fed2.example.com 0.
- `grep.app` answers a Vercel challenge (blocked) and `searchcode.com` API is 404 - recorded, not pretended.
- publicwww answers HTML but needs a key/JS for results.

Rules:
- Mine hosts only from the neighbourhood of the matching line, never the whole file (a DSP repo matching "example.com" would otherwise inject gnu.org and xilinx.com).
- A hit is a pointer: fetch the raw file (bounded), record the repo and path.
- 1 request/second, read-only.


## Executor (2026-12-21): `01_working/loop/github_history.py` (backlog C28)

Deleted repos, author emails, gists and Actions artifact names.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/github_history.py" --campaign "$C" --orgs Philippwolf --max-repos 10
# -> state/gh_history.tsv        org, repo, kind(repo|commit_email|commit_ref|gist|artifact|candidate_unproven), value
# -> state/gh_emails.txt
# -> state/gh_internal_refs.txt
```

Rules:
- **Namespace collision is the default**: brand-named GitHub users are usually unrelated. A repo counts only when an estate domain appears in its metadata, or the owner's profile (blog/company/bio) names one. Otherwise it is `candidate_unproven` and nothing is mined.
- Forks carry upstream authors: skip commits whose GitHub author is not the owner.
- 1 request/second through `gh`, bounded repos and pages, read-only.
- Measured 2026-12-21: the 25 brand-named orgs were all namesakes (0 emails after the filter); `Philippwolf` is the proven owner (profile blog example.com) -> 10 repos, 2 emails (philipp.beyrl@gmail.com, bartlomiej.gorkiewicz@gmail.com), no internal refs.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `asset-harvest` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).

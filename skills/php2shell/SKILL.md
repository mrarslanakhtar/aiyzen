---
name: php2shell
part: test
platforms: [linux]
license: MIT
description: "Invoke this skill when a task holds an LFI/file-inclusion finding on a PHP target (or needs to assess one) and the target may run PHP 5.4-8.5.11 with default session.upload_progress settings: turns a read-only LFI into verified RCE via the session-file-injection chain (CVE-2026-109618/109619), lab-first and gated by program policy. Also covers passive detection of the vulnerable configuration."
---

# php2shell: session.upload_progress LFI-to-RCE (CVE-2026-109618/109619)

> **Tooling path.** `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"`. The vendored
> labs/PoCs live at `$AIYZEN_ROOT/skills/php2shell/scripts/poc/php2shell/`
> (`poc/`, `lab/setup.sh`, `docs/ANALYSIS.md`). Run them only inside an authorized
> campaign; copy into the campaign work dir before use.

## MISSION

Upgrade an existing PHP LFI/file-inclusion finding into a verified RCE through the
`session.upload_progress` session-file injection chain (CVE-2026-109618/109619), or
classify the target as not affected — lab-first, one-shot verification, program
policy first.

Under an **authorized** engagement only. This skill upgrades an existing
LFI/unsafe-include finding on a PHP target into RCE, or classifies the target
as not affected, using the vendored PoCs under `scripts/poc/php2shell/`
(upstream: ikow/php2shell-poc, MIT; see the LICENSE there).

## Hard gates (read before touching any target)

1. **Authorization**: the target must be inside the campaign's authorized scope (`state/scope.json`).
2. **Program policy first**: many programs exclude or do not pay for
   recently-patched third-party/framework zero-days within ~14 days of the
   patch release. PHP patched these in 8.2.35/8.3.36/8.4.27/8.5.12
   (2026-10-21). CHECK the program's policy on component zero-days BEFORE
   testing a live target, and reflect the policy in how the finding is claimed
   (often "reportable, not payable" or payable only after the clause lapses).
3. **Detection before exploitation**: fingerprint passively first (response
   headers, error pages, X-Powered-By). Only targets on PHP 5.4.0-8.5.11
   (any build with session.upload_progress enabled, the default) are
   candidates.
4. **Lab first**: run chain 1 against the local lab (`lab/setup.sh` builds a
   vulnerable PHP 8.2 FPM+nginx environment) until the mechanism is
   understood, then one-shot the authorized target.
5. **Chains 2 and 3 (var_destroy UAF, serializer mismatch) are LAB-ONLY**:
   never fire memory-corruption or serializer-confusion primitives at a
   remote target. Detection of their preconditions is fine.
6. **One-shot verification** on the target: prove execution once (a marker
   echo), capture evidence, stop. No persistence, no further exploration
   through the shell.

## Chain 1 workflow (session file injection + LFI -> RCE)

1. Start with the task's LFI finding: note the include path parameter and its
   constraints (prefix/suffix, truncation, wrapper filters).
2. Confirm the session path is reachable through that LFI: with
   `session.upload_progress.enabled=On` (default), an in-flight multipart POST
   with an attacker-named file field writes a session file under the session
   save path containing the raw filename.
3. Inject PHP into the uploaded **filename** (not the file content):
   `verify_session_injection.py` demonstrates the full mechanics (session
   fixation via POST body PHPSESSID, raw filename storage, inclusion).
4. Race the session file's lifetime: include it through the LFI while the
   upload is still in flight (or keep the upload connection open).
5. Verify RCE with a single marker command; record the request sequence as
   evidence.

## Detection without an LFI

The chains need an app-level file-inclusion primitive; without one the
configuration is hardening-relevant, not exploitable. Report posture only.

## Vendored artifacts

- `poc/verify_session_injection.py` - chain 1 end-to-end against a lab URL
- `poc/verify_handler_mismatch.py` - chain 3 (lab only)
- `poc/verify_uaf_asan.php` - chain 2 under an ASAN PHP build (lab only)
- `lab/setup.sh` - builds the vulnerable docker lab locally
- `docs/ANALYSIS.md`, `README.upstream.md` - the upstream technical writeup

## INPUTS — collect before you test

| Source | Take | Why |
|---|---|---|
| campaign scope | `state/scope.json`; the program brief and its policy on recent component CVEs | authorization and payability before any request |
| the LFI finding | include parameter, path constraints (prefix/suffix, truncation, wrapper filters), the exact working LFI request | the include primitive this chain builds on |
| target fingerprint | `X-Powered-By`, error pages, headers → PHP version | only PHP 5.4.0-8.5.11 with `session.upload_progress.enabled=On` (default) are candidates |
| lab | `scripts/poc/php2shell/lab/setup.sh` (vulnerable PHP 8.2 FPM+nginx Docker lab) | prove the mechanism locally first |
| vendored PoCs | `scripts/poc/php2shell/poc/verify_session_injection.py` (chain 1) | the end-to-end harness |
| campaign state | `state/tests/<skill>/results.jsonl` template; scope gate | record the result row and route |

## IRON RULES

1. Written authorization and the program's component-zero-day policy come first; check them before any live request.
2. Passive detection before exploitation: fingerprint the PHP version and `session.upload_progress` posture first.
3. Lab first: run chain 1 against the local lab until the mechanism is understood, then one shot on the authorized target.
4. Chains 2 and 3 (var_destroy UAF, serializer mismatch) are LAB-ONLY; never send them to a remote target.
5. One-shot verification only: prove execution once with a marker, capture the evidence, stop. No persistence, no shell exploration.
6. Without an LFI the configuration is a hardening note, not a finding.
7. A candidate is a hypothesis until the replayable request/response pair is captured.

## DEPTH CONTRACT

- **L1** confirm the LFI and the PHP version is in range → **L2** run chain 1 in the local lab → **L3** send one live session-file injection with a marker → **L4** capture evidence (requests, response, marker) → **L5** verify the replay determinism and stop (one shot) → **L6** classify and route (escalate / report / park).
- Exhaustion: verified once, or classified not affected, or a named hard gate recorded.

## GATES

| Gate | Pass condition | Otherwise |
|---|---|---|
| Authorization | target inside `state/scope.json`; program policy checked | stop, record the gap |
| Version | PHP 5.4.0-8.5.11 and `session.upload_progress` enabled | classify as not affected; hardening note only |
| LFI | a working file-include request exists | stop at posture report |
| Lab | chain 1 verified in the local lab first | do not touch the live target |
| One-shot | single marker execution, captured | repeat only after re-checking the evidence |
| Chain 2/3 | lab only, never remote | refuse |

## OUTPUT

```
state/tests/php2shell/results.jsonl        one row per test (surface, result, confidence, next_skill)
state/tests/php2shell/raw/                 request/response pairs, marker output, lab logs
recon/php2shell/                           working copies of the scripts and evidence
```

**Planner output:** `state/tests/php2shell/results.jsonl` — row per test with `surface`,
`test`, `result`, `confidence`, `next_skill`.

## ROUTING AND BOUNDARY

**This skill owns:** the `session.upload_progress` LFI-to-RCE upgrade and its passive detection.

**It does not:** find the LFI, escalate beyond RCE, chain or report.

| If you need | Load |
|---|---|
| the underlying LFI has not been found yet | `hunt-lfi` |
| the LFI is turnable into RCE by another chain | `hunt-rce` |
| the finding needs to get stronger | `escalation-on-landing` |
| two findings should combine into a chain | `chain-hunt` |
| it needs formal proof | `verification-gate` |
| the payload will not land | `exploit-completion` |
| the same shape is on other endpoints | `hunt-variant` |
| the finding is confirmed | `triage-validation` |

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `triage-validation` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).

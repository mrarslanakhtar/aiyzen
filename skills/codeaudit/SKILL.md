---
name: codeaudit
part: test
platforms: [linux]
license: MIT
description: "Invoke this skill when the task is a white-box audit of source code the operator provided or fetched (a plugin, an application, a repository). Attacker-first forward analysis from every user-controllable input to dangerous sinks, adversarial verification, PoC with measured impact."
---

# Code Audit (white-box source review)

Under an **authorized** engagement, audit first-party production source code the way an attacker reads it: enumerate every user-controllable input, trace each one forward to dangerous sinks, keep only findings that pass the gates, and prove each one with a PoC and a measured impact. This skill is the source-audit counterpart of live testing; the standing finding quality gates and the adversarial gate in your system prompt apply throughout.

> **Tooling path.** `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"`. Write audit artifacts under
> the campaign directory (`recon/codeaudit/<target>/`), results under
> `state/tests/codeaudit/results.jsonl`.

## MISSION

Audit first-party production source code the way an attacker reads it: enumerate every
user-controllable input, trace it forward to dangerous sinks, keep only candidates that pass the
three gates, and prove each confirmed finding with a PoC and measured impact.

## INPUTS — collect before you audit

| Source | Take | Why |
|---|---|---|
| campaign scope | `state/scope.json`, program brief | what is authorized and which classes are excluded |
| source tree | the first-party repository/plugin/app and the exact version/commit | the audit target |
| shared defenses | middleware, auth wrappers, sanitizers, ORM base classes, framework validators | defense catalog every trace must respect |
| prior findings | `state/findings.jsonl`, existing reports | do not re-report an already known issue |
| runtime access | a local deploy/lab option for the PoC | executed PoC beats static-only |

## IRON RULES

1. Production first-party code only: never report in test, build, vendored, generated, or doc code.
2. Attacker-first forward trace, one vulnerability class at a time, from entry point to sink.
3. Never stop at an abstraction boundary; every use of the input is its own trace.
4. A candidate must pass all three gates (reachable, attacker-controlled, new capability) or it is a hardening note.
5. Sanitizer scope mismatch is itself a finding; read the actual sink source before confirming anything.
6. An elimination cites file:line of the defense; no citation, no elimination.
7. No silent drops: every input ends the audit with an explicit disposition.
8. Executed PoC beats static; static-only PoCs carry the static-unexecuted proof basis and stay potential.
9. Do not merge candidates: different entry points/params/privilege levels are separate findings.
10. Follow the project-isolation rule: read only this campaign's scope and targets.

## DEPTH CONTRACT

- **L1** inventory every user-controllable input (file:line) -> **L2** build the shared defense catalog -> **L3** trace each class forward to a sink -> **L4** verify against the whole codebase -> **L5** build and run the PoC (or static trace with exact lines) -> **L6** disposition, sweep for siblings, route.
- Exhaustion: every input has an explicit disposition and every confirmed root cause was swept.

## GATES — acceptance gate

| Gate | Pass condition | Otherwise |
|---|---|---|
| Reachable | route/entry is reachable in production code | downgrade to hardening note |
| Attacker-controlled | attacker data reaches the sink (all writers checked) | downgrade to hardening note |
| New capability | attacker gains privilege, data, RCE or state change | downgrade to hardening note |
| PoC | executed, or static trace with file:line at every step and proof basis stated | mark potential, not confirmed |
| Sweep | every instance of the pattern has a disposition | fix the incomplete sweep before finishing |

## OUTPUT

```
recon/codeaudit/<target>/inventory.json        every input, handler file:line, disposition
recon/codeaudit/<target>/sweep.json            root cause -> instances -> disposition table
state/tests/codeaudit/results.jsonl            one row per candidate (surface, test, result, confidence, next_skill)
state/tests/codeaudit/raw/                     PoCs, traces, evidence captures
```

**Planner output:** `state/tests/codeaudit/results.jsonl` — one row per candidate with `surface`,
`test`, `result`, `confidence`, `next_skill`.

## ROUTING AND BOUNDARY

**This skill owns:** white-box source review from user-controllable input to dangerous sink.

**It does not:** test a live target, escalate a finding, chain or report.

| If you need | Load |
|---|---|
| the candidate needs live proof | `verification-gate` |
| the finding is confirmed and needs to get stronger | `escalation-on-landing` |
| two findings should combine | `chain-hunt` |
| the same shape must be checked on other code | `hunt-variant` |
| the class needs a class playbook | the matching `hunt-*` skill |
| the finding is ready to classify | `triage-validation` |
| evidence packaging | `evidence-pack` |

## Scope rules (production code only)

Never report findings in, and never trace through: test code, build and packaging scripts, vendored or third-party code, generated code, documentation. If a data flow passes through vendored code, note the dependency boundary and focus on the first-party caller.

**Exception**: security-relevant infrastructure configuration checked into the repository IS in scope when it affects the application's security assumptions (reverse proxy and nginx directives, trust proxy settings, header forwarding, TLS termination, CORS policy). A directive that promotes a normally trusted value to attacker-controllable is a deployed vulnerability, not an operational note.

## Phase 1: input inventory and partitioning

Enumerate **every** user-controllable input: HTTP routes and their parameters, headers, cookies, request bodies, REST and RPC methods, queue and event consumers, CLI arguments, configuration and environment values read at request time, file uploads, import and export endpoints, webhooks and callbacks, scheduled jobs with externally influenced inputs. For each entry point record the handler file:line.

Partition a large codebase by module or subgraph and hunt each partition separately, but first build the **shared defense catalog**: middleware, auth wrappers, sanitizers, ORM base classes, framework validators. Every trace agent only sees its partition; Phase 2 verification always searches the whole codebase for these shared defenses.

Write the inventory to the work dir as an artifact. Every input must end the audit with an explicit disposition (traced to a sink, tested and safe, eliminated with evidence). Candidates are hypotheses, not findings; the inventory is the completeness artifact that proves nothing was silently dropped.

## Phase 2: forward hunt, per vulnerability class

For each input, trace **forward** (entry point to sink), one vuln class at a time (injection, navigation and XSS, business logic and authorization, file operations, deserialization, cryptography, SSRF). Tool-first order per input:

1. Read the entry point handler; list every use of the input variable (assignments, arguments, interpolation, concatenation).
2. Trace forward function by function until a sink, a sanitizer, or the codebase boundary.
   - **Never stop at an abstraction boundary**: a router, dispatcher, middleware chain, data fetcher, strategy selector, or callback is a fork into multiple traces, each followed to its conclusion.
   - **Audit all parameters at every outbound call site** (HTTP client, DB query, message publish): not just the traced input. A validated scoping parameter (tenant, user, account id) that is substituted, dropped, defaulted, or replaced by a wildcard ("~", "*", -1, "all") between validation and the call is a candidate authorization bypass, high severity.
   - **Exhaust all paths**: an input used in three places is three traces; a safe path never clears the other paths.
   - **Early-return guards**: a guard protects only what it actually validates; "not null" protects nothing against injection. Verify the check matches the sink context.
   - **Follow through stores**: input written to DB, cache, or queue continues wherever a reader consumes it.
   - **Follow through responses**: when input controls the scheme, host, or port of an outbound request, the response body is attacker-influenced (DOM XSS, open redirect downstream); when input selects a resource, enumerate the response mapper fields for sensitive data reaching the caller (CWE-200 candidates).
   - **Transitive caller search on every candidate sink**: grep all callers of the sink, then callers of callers, until entry points or exhaustion; every additional production path is a potential additional finding.
3. Read the actual sink source before confirming anything; search output navigates, source read judges.

## Gates (a candidate must pass all three)

1. **Reachable** in production (route registration is not reachability; dev-only guards in the handler's own source remove reachability).
2. **Attacker-controlled** data reaches the sink (a value only the server writes is not, unless all its write paths are attacker-influenced).
3. **New capability** for the attacker (a privilege they lack, another user's data, code execution, or a state change beyond their rights).

A candidate failing any gate is a hardening note, never a finding. Comment and naming prose ("by design", "sanitized downstream", "internal only") satisfies no gate; only read code does. A sanitizer whose scope does not match the sink context (an HTML encoder guarding a URL, URL-encoding guarding SQL) is itself a finding.

## Verification (beyond the standing adversarial gate)

- Search the **whole** codebase for shared defenses the partition hunt could not see, and verify each defense actually blocks the attack by reading it.
- An elimination cites the file:line of the defense, type constraint, or non-attacker origin that kills it. No citation, no elimination.
- Do not merge candidates: different entry points, parameters, or attacker privilege levels are separate findings even in one chain.
- A sink is only cleared when **all** its call sites are checked; a property is only server-controlled when **all** its writers are.

## PoC and measured impact

Prefer executing the PoC against a real instance of the component: deploy it locally (work dir compose, a lab instance, a local CMS install for a plugin) and demonstrate the attacker's goal achieved end to end. Executed beats static.

When execution is genuinely impossible, a static trace PoC must contain: the concrete attacker input value at the entry, file:line at every propagation step, the literal dangerous value that reaches the sink, and the concrete impact. Label it proof basis static-analysis-unexecuted and mark the finding potential, not confirmed.

Both cases carry a measured impact with its denominator, per the standing gates.

## Sweep and count cross-check

For each confirmed root cause, grep the whole codebase for the same pattern; every instance gets its own disposition (confirmed as its own finding, or eliminated with cited evidence). Before writing the final summary, cross-check: every candidate from Phase 2 appears exactly once as confirmed, eliminated, or downgraded; every confirmed finding with a passing PoC becomes its own finding row (`state/tests/codeaudit/results.jsonl`, next_skill `verification-gate`). Silent drops are audit failures.

## Recording

- Inventory, dispositions, and the sweep table land as artifacts in `recon/codeaudit/<target>/`.
- Confirmed findings enter the finding ledger (`state/tests/codeaudit/results.jsonl`) and route to `verification-gate`, each with its PoC, measured impact, and proof basis.
- Zero confirmed findings is a valid outcome: deliver the coverage statement (which classes were hunted, by which method, across which surfaces, with what result).

---

Methodology adapted from VulnHunter (Capital One, Apache-2.0, maintained fork by Neal Bridges) and bug-bounty-hunting-prompts (MIT).

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `verification-gate` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).

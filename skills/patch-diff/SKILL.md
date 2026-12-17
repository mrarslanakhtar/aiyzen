---
name: patch-diff
part: test
platforms: [linux]
license: MIT
description: "Invoke this skill when the task is recovering a vulnerability from a vendor fix: a CVE with a patch but no public PoC, Patch Tuesday triage, a distribution backport gap, or a closed-source security patch that needs root-cause analysis. Diff the patched and unpatched builds, infer the bug class from the added guards, and verify with a PoC that crashes only the unpatched build."
---

# Patch Diff (N-day recovery from vendor fixes)

Under an **authorized** engagement, recover a vulnerability from the fix that closed it: obtain the before and after builds, align symbols, diff the binaries, read the added checks to infer the bug class, then prove the bug with a PoC that reproduces on the unpatched build and runs clean on the patched one. The standing finding quality gates and the adversarial gate in your system prompt apply throughout: a crash you cannot reproduce on demand is a hypothesis, not a finding.

Attribution: adapted from the `patch-diff-exploit` playbook of [zhaoxuya520/reverse-skill](https://github.com/zhaoxuya520/reverse-skill) (MIT License).

> **Tooling path.** `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"`. Work artifacts go under
> the campaign directory (`recon/patch-diff/<case>/`), results under
> `state/tests/patch-diff/results.jsonl`.

## MISSION

Recover a vulnerability from the vendor fix that closed it: diff patched vs unpatched builds,
infer the bug class from the added guards, and prove the bug with a PoC that reproduces on the
unpatched build and runs clean on the patched one.

## INPUTS — collect before you diff

| Source | Take | Why |
|---|---|---|
| campaign scope | `state/scope.json`, program brief | authorization for the target/component |
| advisory and fix | CVE/advisory, patch commit or vendor patch notes | the change to study |
| before/after builds | both binaries/packages for the same platform and toolchain | the diff pair |
| symbols | debug symbols / System.map / dbgsym for both builds | function-level alignment |
| analysis tooling | ghidriff (Ghidra headless), objdump/radare2, optional rea MCP | the diff machinery actually available |
| lab | an authorized lab VM matching the target build | PoC execution only there |

## IRON RULES

1. Diff and test only in your own lab or on hosts inside written scope; never run a recovered PoC against an unowned system.
2. Write PoCs that demonstrate the bug (crash, hang, memory-corruption evidence), never a deliverable payload.
3. PoC execution belongs in an authorized lab VM, never on the campaign machine or a production target.
4. Anonymize before anything leaves the lab; report placeholders only (`{target_ip}`, `{hostname}`, `{user}`).
5. Compare builds from the same toolchain; compiler churn is diff noise, not a change.
6. A patch can shrink attack surface without fixing the bug; treat it as a lead.
7. Verify the patched build runs clean; an untested patched build proves nothing.
8. If the diff toolchain is missing, report the gap and stop; never simulate diff output or crash evidence.
9. Prefer executed PoC over static inference; mark static-only inference as a hypothesis.

## DEPTH CONTRACT

- **L1** locate the advisory and the fixing change -> **L2** obtain both builds and symbols -> **L3** function-level diff, focus on 0.5-0.95 similarity -> **L4** read the added guards, infer the bug class -> **L5** write the PoC and prove unpatched-crash / patched-clean -> **L6** record the artifacts with hashes and route.
- Exhaustion: bug confirmed with both runs recorded, or a named hard gate (no toolchain, no build, no scope) recorded.

## GATES

| Gate | Pass condition | Otherwise |
|---|---|---|
| Authorization | lab/scope covers the component | stop |
| Builds | both hashes recorded, same toolchain | cannot diff |
| Diff | added guards read and mapped to a bug class | treat as unknown, do not guess |
| PoC | unpatched crashes, patched runs clean | it is a hypothesis, not a finding |
| Artifacts | diff, bug class, PoC stored under `recon/patch-diff/<case>/` with hashes | incomplete |

## OUTPUT

```
recon/patch-diff/<case>/diff.md        function-level diff summary and added guards
recon/patch-diff/<case>/hash.txt       sha256 of both builds and artifacts
recon/patch-diff/<case>/poc/           PoC harness and its unpatched/patched outputs
state/tests/patch-diff/results.jsonl   result row (surface, test, result, confidence, next_skill)
```

**Planner output:** `state/tests/patch-diff/results.jsonl` — one row per case with `surface`,
`test`, `result`, `confidence`, `next_skill`.

## ROUTING AND BOUNDARY

**This skill owns:** recovering a vulnerability from a vendor fix by binary/source diff.

**It does not:** hunt a live target, write exploits for production, or report.

| If you need | Load |
|---|---|
| the target has a live web surface to test | `hunt-variant` |
| the finding is confirmed and needs to get stronger | `escalation-on-landing` |
| two findings should combine | `chain-hunt` |
| it needs formal proof | `verification-gate` |
| the exploit must land reliably | `exploit-completion` |
| the same pattern should be checked on other products | `hunt-variant` |
| evidence packaging | `evidence-pack` |

## Boundaries and authorization

| Allowed | Prohibited |
|---|---|
| Diffing and testing builds in your own lab, on machines covered by written engagement scope, or inside CTF and benchmark ranges | Running a recovered PoC against systems you do not own, even when a program covers the underlying bug |
| Writing PoCs that demonstrate the bug (crash, hang, memory-corruption evidence) | Turning a PoC into a deliverable payload |
| Publishing or reporting with `{target}`, `{host}`, `{user}` placeholders | Publishing unredacted hostnames, IPs, or usernames |

If the environment lacks a tool a step needs (see Environment notes), report the gap and stop. Never simulate diff output or fabricate crash evidence.

## When to use

1. **Known CVE, no public PoC.** The advisory names the component and bug class but ships only the fix.
2. **Patch Tuesday triage.** Rank the month's kernel and driver fixes by likely exploitability before committing to deep analysis.
3. **Backport gap.** The mainline fix is merged but a distribution, LTS branch, or OEM kernel has not picked it up.
4. **Closed-source security patches.** Drivers, engines, virtualization components where the advisory is the only documentation.

## Core method

```text
patched build (after)            unpatched build (before)
        │                               │
        └───────── binary diff ─────────┘
                      │
    function-level diff (matched / unmatched / changed)
                      │
  focus on functions with moderate match scores (0.5 to 0.95)
                      │
  read the new guards: bounds checks, locks, zeroing, refcounts
                      │
   infer the bug class: OOB, race, UAF, info leak, int overflow
                      │
        PoC on the unpatched build
                      │
 verify: unpatched crashes, patched runs clean → bug confirmed
```

Patch pattern to bug class lookup:

| New guard in the patched build | Likely bug class |
|---|---|
| `if (a + b < a)`, `__builtin_add_overflow` | integer overflow |
| `KeAcquireSpinLock`, `mutex_lock` | race condition (TOCTOU, double free) |
| `if (idx >= MAX)`, `if (len > buf_size)` | out-of-bounds read or write |
| `RtlZeroMemory`, `memset(struct, 0, ...)` | uninitialized memory info leak |
| `InterlockedDecrement` plus refcount check | UAF, reference-count bug |
| `ProbeForRead` / `ProbeForWrite` | unvalidated user-mode pointer |
| `SeAccessCheck`, capability checks | missing permission check |
| removed or tightened IOCTL codes | attack-surface reduction (study the old path) |

## Workflow

**Step 1: obtain before and after builds.**

- Windows: Microsoft Update Catalog for the MSU packages of two builds (last unpatched, first patched); unpack with `expand.exe pkg.msu -F:* out\`, then the inner `.cab`; extract `ntoskrnl.exe`, `win32kfull.sys`, and the affected drivers.
- Linux: `apt download linux-image-<version>` for both builds, `dpkg-deb -x` each; restore the vmlinux ELF from `boot/vmlinuz` with extract-vmlinux; fetch the matching dbgsym package.
- Third-party software: vendor archives for the N-1 and N installers.

Record sha256 for every artifact; the report cites hashes, not filenames.

**Step 2: align symbols.**

- Windows: `symchk /v module.dll /s SRV*c:\sym*https://msdl.microsoft.com/download/symbols`.
- Linux: vmlinux plus `System.map` or dbgsym for both builds.

**Step 3: diff.**

- Preferred in this environment: `ghidriff old_build new_build -o out/` (Ghidra headless, pip-installable, markdown report).
- BinDiff or Diaphora only where an IDA/Ghidra toolchain with exports already exists.

**Step 4: locate the change.** Filter to functions with similarity roughly 0.5 to 0.95: identical functions are noise, completely different ones are usually new or renamed. Read the added conditions, loop bounds, and deleted blocks (a deletion is also a clue). Judge by control flow and data flow, not token-level diffs; patches carry unrelated cleanup and renames.

**Step 5: write and verify the PoC.**

- Integer overflow: boundary values (`INT_MAX-1`, `0xFFFFFFFF`).
- Race: concurrent threads hammering the open/close plus ioctl path.
- UAF: spray, free, reuse.
- OOB: length or index just past the guard.

Run the same harness against the patched build and confirm the clean result; an untested patched build proves nothing, since the crash could be environmental.

## Warnings

- **A patch can shrink the attack surface instead of fixing the bug.** The original flaw may still be reachable from another path; treat the fix as a lead, not ground truth.
- **Mitigations are not fixes.** CFG/XFG instrumentation such as `_guard_xfg_dispatch_icall_fptr` is hardening, not a root-cause fix.
- **Compiler churn is diff noise.** Compare builds from the same toolchain; never diff across major compiler versions.
- **Anonymize before anything leaves the lab.**

## Environment notes for this platform

- Use ghidriff / objdump / radare2 / IDA or Ghidra locally; if a `rea` MCP server is configured in the environment, its read-only tools can answer structure, strings and symbol questions on host-side copies.
- `ghidriff` needs Java plus a Ghidra install. Verify availability before promising a diff; if no diff toolchain exists, say so and stop.
- PoC execution belongs in an authorized lab VM, never on the campaign machine or a production target.

## Completion self-check

- [ ] every workflow step was executed, not just read
- [ ] the diff, the inferred bug class, and the PoC artifacts are in `recon/patch-diff/<case>/` with hashes
- [ ] the patched build was actually tested and its clean result recorded

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `verification-gate` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).

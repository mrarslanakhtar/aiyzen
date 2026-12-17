---
name: edr-bypass-re
part: test
platforms: [linux]
license: MIT
description: "Invoke this skill for authorized adversary-simulation work that must understand and evaluate endpoint defense telemetry: mapping what an EDR or AV actually monitors (user-mode hooks, kernel callbacks, ETW providers, AMSI), surveying installed hooks from memory, and evaluating countermeasure combinations in an isolated lab, mapped to MITRE ATT&CK T1562."
---

# EDR Bypass RE (defense telemetry analysis for authorized adversary simulation)

Reverse the defender's implementation first, then reason about countermeasures. This skill covers the RE half (what the EDR monitors and how its components are built) and the evaluation half (which countermeasure classes defeat which telemetry, verified in an isolated lab). It maps to MITRE ATT&CK T1562 (Impair Defenses), T1562.001 and T1562.006, with T1055 and T1027 adjacent.

Attribution: adapted from the `edr-bypass-re` playbook of [zhaoxuya520/reverse-skill](https://github.com/zhaoxuya520/reverse-skill) (MIT License).

> **Tooling path.** `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"`. Evidence and laboratory notes
> go under the campaign work dir (`recon/edr-bypass-re/`), results under
> `state/tests/edr-bypass-re/results.jsonl`.

## MISSION

For authorized adversary-simulation work, reverse the defender's endpoint telemetry (user-mode
hooks, kernel callbacks, ETW providers, AMSI) and evaluate countermeasure classes in an isolated
lab, mapping every observation to MITRE ATT&CK (T1562, T1562.001, T1562.006, T1055, T1027).

## INPUTS — collect before you test

| Source | Take | Why |
|---|---|---|
| authorization | written scope / SoW for the authorized lab hosts | the only places this work is allowed |
| lab environment | Windows lab VM and/or Linux lab machine reachable from the campaign | every technique runs here, never elsewhere |
| endpoint stack | installed EDR/AV product, version, kernel drivers | the telemetry under study |
| telemetry baseline | Sysmon/Event Log/ETW provider list, hooks inventory | what to compare against |
| technique references | SysWhispers3, Hell's Gate/Halo's Gate, Ekko writeups | the countermeasure classes |
| campaign state | `state/tests/edr-bypass-re/results.jsonl` template | recording the result and route |

## IRON RULES

1. Authorized environments only (own lab/VM or written engagement scope); never an unowned or out-of-scope system.
2. The deliverable is measurement and a report of telemetry coverage; findings go through responsible disclosure.
3. Every step runs in the authorized lab VM; if none is provisioned, report the gap and stop.
4. Never simulate observations you did not make.
5. Report placeholders only (`{target_ip}`, `{hostname}`, `{user}`); anonymize before anything leaves the lab.
6. Verify tool availability before promising a step; report gaps instead of downloading from unverified sources.
7. Map each observed detection to ATT&CK and hand the detection-gap list to the engagement owner.
8. Do not apply any technique to production or client systems except as the lab/model explicitly allows.

## DEPTH CONTRACT

- **L1** inventory the EDR/AV defenses on the lab host -> **L2** survey user-mode hooks and kernel callbacks -> **L3** select a telemetry surface and countermeasure class -> **L4** run the harness in the isolated lab -> **L5** record every alert/no-alert observation -> **L6** map to ATT&CK, write the gap report and route.
- Exhaustion: each technique run has a recorded observation, or a named hard gate (no lab VM) is recorded.

## GATES

| Gate | Pass condition | Otherwise |
|---|---|---|
| Authorization | lab host is owned or in written scope | stop |
| Lab | an authorized lab VM is reachable | report the gap, do not improvise |
| Observation | every run recorded (alert fired or not, source named) | not evidence, repeat or drop |
| Anonymization | placeholders only in outputs | fix before writing the report |
| Mapping | observation mapped to ATT&CK technique | incomplete |

## OUTPUT

```
recon/edr-bypass-re/defenses.json         EDR/AV defense inventory on the lab host
recon/edr-bypass-re/observations.jsonl    one row per technique run (surface, alert source, result)
recon/edr-bypass-re/evaluation.md         evaluation with detection gaps mapped to ATT&CK
state/tests/edr-bypass-re/results.jsonl   result rows and next_skill
```

**Planner output:** `state/tests/edr-bypass-re/results.jsonl` — one row per technique with
`surface`, `test`, `result`, `confidence`, `next_skill`.

## ROUTING AND BOUNDARY

**This skill owns:** endpoint-defense telemetry analysis and countermeasure evaluation in an
isolated authorized lab.

**It does not:** test web targets, run an engagement, or report to a bounty platform.

| If you need | Load |
|---|---|
| the engagement is a general red-team campaign | `redteam-mindset` |
| a detection gap needs a hunt test | `hunt-variant` |
| the work confirms an issue needing formal proof | `verification-gate` |
| the result needs to escalate into a chain | `chain-hunt` |
| the finding is confirmed and needs to get stronger | `escalation-on-landing` |
| evidence packaging | `evidence-pack` |
| the deliverable needs the house report format | `redteam-report-template` |

## Boundaries (read first)

- Authorized environments only: your own lab machines and VMs, or hosts covered by written engagement scope (SoW, test contract, program scope statement). Nothing here may ever be applied to an unowned or out-of-scope system.
- The deliverable is measurement and a report: which telemetry sources detected which technique, at what stage, with what fidelity. Findings go to the engagement's responsible-disclosure channel.
- Every step here needs an authorized Windows lab VM reachable from the campaign environment (Linux hosts only for the Linux-specific parts); if none is provisioned, report the gap and stop. Never simulate observations you did not make.
- Report placeholders only: `{target_ip}`, `{hostname}`, `{user}`. Anonymize before anything leaves the lab.

## Applicable task types

1. Purple-team and detection-gap assessment: measure what the deployed EDR actually catches.
2. Product security evaluation: test your own endpoint product against known technique classes.
3. CTF or exercise scenarios requiring execution on hardened hosts, within the exercise rules.

Not applicable: evasion against systems outside written authorization; building mass-distributed malware; any engagement where the objective is intrusion rather than measurement.

## The four telemetry surfaces and the countermeasure classes

```text
EDR monitoring surface             countermeasure class (lab evaluation)
──────────────────────             ─────────────────────────────────────
user-mode ntdll inline hooks   ◄─► fresh ntdll copy from disk (unhook)
                                   direct or indirect syscall stubs with
                                   dynamically resolved SSNs
                                   hardware-breakpoint redirection

kernel callbacks (process,     ►─► call-stack spoofing; routing through
thread, image, registry)           legitimate trigger chains instead of
                                   direct invocation

ETW telemetry (Threat-         ◄─► EtwEventWrite patching; provider
Intelligence and others)           teardown via NtTraceControl

AMSI scanning (amsi.dll)       ◄─► AmsiScanBuffer patching; hardware-
                                   breakpoint redirection; loading a
                                   clean amsi.dll copy
```

Working knowledge:

- An EDR is not a black box. Its user-mode DLLs and providers can be loaded into IDA or Ghidra and read like any other binary; rea can assist with static structure on host-side copies.
- Countermeasure classes must be combined: each surface needs its own answer, and ordering matters. Silencing telemetry before unhooking avoids the unhook alert arriving first.
- Modern EDRs treat ETW plus kernel callbacks as the primary battlefield; user-mode unhooking alone is a dated answer.

## Workflow

**Step 1: identify the defenses on the lab host.**

```powershell
Get-Service | Where-Object {$_.Name -match 'CSAgent|SentinelAgent|elasticendpoint|esets|ekrn|MsMpEng|wdsvc|cyserver|sysmon|aswbidsagent'}
fltmc filters
```

Kernel-callback enumeration needs kernel debugging (windbg) or a driver-inspection tool. Record every callback class you can observe; the inventory is the baseline artifact.

**Step 2: survey user-mode hooks.** Dump the in-memory `ntdll.dll` `.text` section from a process carrying the EDR's injected DLL, diff it against the on-disk `C:\Windows\System32\ntdll.dll`, and treat every divergence as a hook site. `pe-sieve64.exe /pid <pid> /shellc 3 /modules 3 /dir hooks_dump` automates the sweep. The dump is the artifact; the report cites hook offsets.

**Step 3: select the countermeasure combination to evaluate.**

| Telemetry surface | Countermeasure class under test |
|---|---|
| ntdll inline hooks | indirect syscall with dynamic SSN resolution |
| ETW-TI provider | EtwEventWrite head patch |
| AMSI (PowerShell, .NET) | AmsiScanBuffer patch or HWBP redirection |
| kernel callbacks | call-stack spoofing via legitimate gadgets |
| Sysmon ProcessCreate | PPID spoofing plus unbacked memory |

**Step 4: implement in the test harness.** Reference implementations for each technique class are public: SysWhispers3 for syscall stub generation, the Hell's Gate and Halo's Gate writeups for dynamic SSN resolution, Ekko for sleep-time memory obfuscation. Cite the exact references used, and never paste unvetted code into the lab host.

**Step 5: verify in the isolated lab.** Stand up the target EDR trial (Defender is the default baseline) with Sysmon in an isolated VM, run the harness, and record every alert source that fires: AMSI, ETW-TI, Sysmon events 1/7/8/10, the EDR console. Negative results are results; telemetry that catches the technique belongs in the report.

**Step 6: write the evaluation.** Map every observed detection to MITRE ATT&CK (T1562.001, T1562.006, T1055, T1027) and hand the detection-gap list to the engagement owner.

## Tools

| Tool | Use | Install |
|---|---|---|
| pe-sieve | in-memory hook and injection survey | github.com/hasherezade/pe-sieve |
| SysWhispers3 | syscall stub generation | git clone plus python |
| API Monitor | dynamic API observation | manual download |
| windbg plus IDA or Ghidra | static analysis of EDR DLLs and drivers | manual |
| Sysmon | lab telemetry baseline | official download |

Verify availability in the lab environment before promising a step, and report gaps instead of improvising downloads from unverified sources.

## Completion self-check

- [ ] every technique run in the lab has a recorded observation (alert fired or did not fire) with the telemetry source named.
- [ ] the report contains placeholders only, never real hostnames or IPs.
- [ ] nothing was executed outside the authorized lab VMs.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `escalation-on-landing` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).

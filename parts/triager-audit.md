# 06 - TRIAGER-AUDIT

21 skills.

| Skill | Purpose |
|---|---|
| `advisor-consult` | Hire an independent advisor subagent at checkpoints to challenge the campaign: what did we miss, which findings share a root cause, which chain is... |
| `agent-roles` | Explicit role hierarchy for the campaign so one controller does not try to be everything: a planner decomposes and prioritises, workers execute one... |
| `artex-campaign-workflow` | Canonical end-to-end workflow for any project that combines AIYZEN/ZenGuard recon with ARTEX testing. Covers: AIYZEN/ZenGuard recon and lossless ha... |
| `artex-task-builder` | Build a fully-seeded ARTEX task for any campaign or project (name, verifiable goal, strong 'Prove ...' goals, scope, assets, transferred evidence,... |
| `campaign-autopilot` | End-to-end campaign controller: read the scope contract, sequence recon, rank, surface, hunt, validate, chain, audit, advisor, report and hostile g... |
| `expansion-loop` | Aggressive campaign orchestrator that refuses surface-level testing: breadth x depth frontier state machine, 21-cell per-host matrix, mandatory ver... |
| `hostile-gate-judge` | Judgment persona of the hostile gate. Behave as a real hostile mock triager on a separate machine with zero context: only the report and the eviden... |
| `hostile-gate-runner` | Final hostile gate before a draft is delivered, and the orchestrator of the hostile triage pair. It sequences sandbox-triager-mock-run to produce a... |
| `hostile-triager` | Pointer only. Renamed to `hostile-gate-runner`: the old name did not say which role it played. Load `hostile-gate-runner` instead. |
| `hostile-triager-mock` | Pointer only. Renamed to `hostile-gate-judge`: the old name did not say which role it played. Load `hostile-gate-judge` instead. |
| `impact-first` | Quality over quantity doctrine for the whole engine. Prefer a few reproducible Critical and High findings with huge proven impact over many questio... |
| `johnwick` | Use when the user says "run johnwick" / "/johnwick", hands you a bug-bounty target or scope and wants the full manual+recon+automated hunt run end-... |
| `lead-file` | Durable per-finding file on disk, created the moment a hypothesis exists, so state survives compaction, restart and handoff. Encodes a fixed Status... |
| `lead-watchdog` | Continuous watchdog for lost leads. Runs on a timer or at the end of every round, reads the engine's intents and facts (or the campaign state), fin... |
| `mid-engagement-ir-detection` | Methodology for detecting client SOC patches, attacker activity, and security-state changes that occur DURING a red-team engagement — and convertin... |
| `omni-killchain` | Elite end-to-end offensive bug-bounty hunting orchestrator. ALWAYS activate for: full-scope recon, killchain, bug hunting strategy, target triage,... |
| `sandbox-triager-mock-run` | Execution engine of the hostile gate. Builds a clean isolated sandbox with zero author context, actually runs the report reproduction steps twice f... |
| `state-log` | Shared state contract for every skill: one row per test, one row per finding, consistent fields, identity labels and evidence paths. Makes coverage... |
| `subq-council` | Run the SubQ council on the whole campaign: the SubQ Savant 1.4 (4M-context chat model) reads the canonical snapshot of the entire Brain/HUB/vault/... |
| `triage-audit` | Final audit of the finding set before reporting: deduplicates, ranks, checks scope and policy, confirms evidence, sanity-checks severity, and decid... |
| `what-did-imiss` | Adversarial audit in three modes. Per-round mode computes deterministic coverage and an owned worklist after every hunt round. Final mode reconstru... |

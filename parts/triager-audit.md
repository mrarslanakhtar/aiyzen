# 06 - Triager Audit

13 skills.

| Skill | Purpose |
|---|---|
| `advisor-consult` | Hire an independent advisor subagent at checkpoints to challenge the campaign: what did we miss, which finding |
| `campaign-autopilot` | End-to-end campaign controller: read the scope contract, sequence recon, rank, surface, hunt, validate, chain, |
| `expansion-loop` | Aggressive campaign orchestrator that refuses surface-level testing: breadth x depth frontier state machine, 2 |
| `hostile-triager` | Final hostile gate and orchestrator: sequences sandbox-triager-mock-run then hostile-triager-mock, enforces loop-back, stops at READY_FOR_OPERATOR_REVIEW |
| `hostile-triager-mock` | Judgment persona: hostile mock triager on a separate machine with zero context; answers the hard-question battery and returns H1 (accept as valid) and H2 (reproduce exactly) |
| `impact-first` | Quality over quantity doctrine for the whole engine. Prefer a few reproducible Critical and High findings with |
| `kill-shot` | Derive the next total-kill lead automatically from the Obsidian vault and state, instead of waiting for a hand |
| `mid-engagement-ir-detection` | Methodology for detecting client SOC patches, attacker activity, and security-state changes that occur DURING  |
| `obsidian-memory` | Turn the whole ongoing engagement into an interconnected Obsidian work hub and graph: Work Hub map of content, |
| `sandbox-triager-mock-run` | Execution engine: builds a clean isolated sandbox, runs the reproduction twice with the negative control, emits the evidence bundle (facts, no judgment) |
| `state-log` | Shared state contract for every skill: one row per test, one row per finding, consistent fields, identity labe |
| `triage-audit` | Final audit of the finding set before reporting: deduplicates, ranks, checks scope and policy, confirms eviden |
| `what-did-imiss` | Adversarial audit in two modes. Per-round mode computes deterministic coverage and an owned worklist after eve |

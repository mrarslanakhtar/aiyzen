---
name: cross-company-impact-matrix
part: recon
description: "Build the cross-company impact matrix for a group of affiliated in-scope companies: per-company value table, dependency and propagation edges, a ranked top-10 of where a single hit hurts the group most, findings placement with the one lever per finding, an anti-value list, and the policy class per surface (explicit, catch-all, third-party with the main-site exception). Turns separate company profiles into one testing priority that the ARTEX goal author can consume. Use after per-company recon, before goal writing or testing budget allocation."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# cross-company-impact-matrix: one priority across a group of companies

## MISSION

A group campaign produces one company profile per affiliate and then stalls, because nobody turns the profiles into a single ranked picture of where a hit propagates. This skill builds that picture: value per company, the edges along which one company's failure becomes another company's loss, a ranked top-10 of group-level pain, and the policy class of every surface so testing does not spend budget on an ineligible host.

It produces one matrix document (plus its weakness twin) that the goal author reads when writing task goals.

## WHEN TO USE

- A campaign covers several affiliated companies (parent, exchange, benchmark administrator, broker, staking arm, L2, acquired platforms).
- Per-company profiles exist and the operator asks "where does a hit hurt the most", "what propagates", or "make the goals from this".
- Before allocating testing budget, and again after any new company profile lands.

## INPUTS

- One profile per company (`research/companies/*.md`) with identity, business model, data base, stack, exposure, weaknesses, strengths, duplicate risk, sources.
- The scope contract and a policy reading (explicit list, catch-all clause, exclusions, the third-party main-site exception when present).
- Campaign state: findings, escalations, chains, takeover list, host inventory, tech table, gap recon.
- The reports already written, with their gate verdicts.

## IRON RULES

1. No company without a profile. A missing profile is a named gap, not a reason to guess.
2. Every edge carries evidence. A propagation edge exists only when you can name the shared data, key, contract or identity and the file that shows it.
3. Pain is scored, not asserted. Score is value at risk x reachability x irreversibility, with the basis written next to the number.
4. Every top-10 entry names a real surface (host and route where known) and an owner skill.
5. Policy class per row: explicit, catch-all, or third-party with the main-site exception. No row unclassified.
6. Findings placement is honest: the control that should have caught it, whether it failed, and which control actually held.
7. Anti-value is part of the deliverable. Surfaces that look scary and pay little are named so budget is not wasted.
8. Output is machine-checkable: `scripts/matrix_lint.py` fails the document when a required table, column or marker is missing.

## DEPTH CONTRACT

### Stage 0: inventory

List the companies and mark each with profile status, host count, policy class coverage and whether a report already exists. A group of ten companies with three profiles is a THREE-company matrix with seven named gaps.

### Stage 1: value table

One row per company: attacker gain, who loses money, reversibility, pain 1 to 10, basis. Use the profile, not memory.

### Stage 2: dependency and propagation edges

Edge list: `from -> to | shared asset | mechanism | evidence | confidence`.

Typical mechanisms to look for:

- benchmark fix -> derivatives marks -> settlement and ETF NAV
- staking validator keys -> client principal and slashing
- L2 bridge and admin keys -> bridged TVS
- partner API and Okta tenant -> partner funds and KYC data
- brand link layer -> trust in every affiliate's sign-up flow
- cleared broker margin -> group liquidity

### Stage 3: group pain top 10

Rank by (impact on the group) x (feasibility from current recon) and give: rank, surface, company, attacker path, why the group feels it, owner skill, policy class.

### Stage 4: findings placement

Per finding: company, surface, highest reachable pain, the one lever that lifts it, and the control that failed versus the control that held.

### Stage 5: anti-value and policy

Name the surfaces that look severe but pay little (dormant entities, retired products, historical CT noise, third-party hosted standalone) and the policy class of every surface used above.

### Stage 6: handoff to goals

Emit one line per top-10 entry and per findings lever, in the shape the goal author needs: `surface + test + oracle + control + owner skill`.

## MATRIX TEMPLATE

See `templates/impact-matrix.md`. Required sections, in order:

1. Companies and profile status
2. Value table (Company | Attacker gain | Who loses | Reversible | Pain | Basis)
3. Dependency and propagation edges (From | To | Shared asset | Mechanism | Evidence | Confidence)
4. Group pain top 10 (Rank | Surface | Company | Path | Why it hurts | Owner | Policy class)
5. Findings placement (Finding | Company | Surface | Ceiling | Lever | Control that failed | Control that held)
6. Anti-value list
7. Policy class table
8. Handoff lines for the goal author
9. Sources and gaps

## GATES

- G1 every company has a profile or a named gap.
- G2 the value table has all five columns filled for every row.
- G3 every propagation edge has evidence and confidence.
- G4 every top-10 entry names a real surface and an owner skill.
- G5 every findings row names a lever and both controls.
- G6 every row carries a policy class.
- G7 `python3 scripts/matrix_lint.py --doc <file>` exits 0.

## OUTPUT

- `research/companies/06_cross_company_impact.md` (this skill's main artifact)
- `research/companies/07_cross_company_weakness_strength.md` (the twin, produced with the weakness analysis)
- Handoff lines for the ARTEX goal author.

Planner output: `state/artex/<task>/impact-matrix.json` (companies, pain ranking, top-10 handoff lines).

## ROUTING AND BOUNDARY

| route | owner |
|---|---|
| a company profile missing or thin | `osint-footprint`, `asset-harvest`, `host-coverage` |
| policy class unclear | `scope-policy`, then the policy reading note |
| a lever needs a test task | `artex-task-builder` (goals), then ARTEX |
| an edge needs proof | `chain-hunt`, `escalation-on-landing` |
| tested result ready to file | `report-director`, `report-lifecycle` |

## HANDOFF

1. Hub and Obsidian updated (`skill_sync.py --target <t>`; the vault-autosync plugin also runs on stop).
2. AIYZEN-HUB fed (`aiyzen-hub feed <t>` or `hub_all.py --target <t>`).
3. Next owner: `artex-task-builder` for goals, or `chain-hunt` when the matrix exposes a chain gap.

---
name: cross-company-impact-matrix
part: escalation
description: "Group-level kill planning across affiliated in-scope companies. Builds the per-company value table, the shared-infrastructure dependency graph, and a ranked list of cross-kill paths where a finding in one company becomes the kill in another because both sit on the same Cloudflare account, S3 bucket, Okta or Auth0 tenant, Kubernetes cluster, CI/CD, certificate, DNS zone or brand link layer. Reads the vault and the AIYZEN-HUB graphs, hands the ranked edges to escalation-on-landing and total-kill, and emits the goal handoff the ARTEX author consumes. Also the entry point when a finding is already confirmed in one company: it pivots through shared identity and shared infrastructure to the kill in another company, then drives escalation-on-landing and total-kill. Use after per-company recon, before budget allocation, and again whenever a new confirmed finding lands anywhere in the group."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# cross-company-impact-matrix: from one company's finding to another company's kill

## MISSION

A group of affiliated companies is not N separate targets. It is one attack surface with shared infrastructure, shared identity and shared money. A finding in CF Benchmarks propagates into Kraken MTF marks and CME settlement. A takeover in the brand link layer propagates into every affiliate's sign-up flow. A Payward PWS gap propagates into partner funds.

This skill turns separate company profiles into one aggressive cross-kill plan: value per company, the shared-infrastructure graph, ranked cross-kill edges with the exact evidence each needs, and the handoff lines that become ARTEX goals and escalation ladders. It is the escalation-phase brain for a group campaign, not a reporting artifact.


## ENTRY FROM A FINDING

The skill is started two ways. Both produce the same matrix; the second is the aggressive one.

1. Group-first: profiles exist, build the matrix, rank the estate.
2. Finding-first: one company has a confirmed finding and the operator asks what it unlocks elsewhere.

Finding-first sequence:

1. Write the finding down with its proven primitive (what the attacker already controls), the identity class it touches, and the company it sits on.
2. Pivot on identity first, infrastructure second: which other companies share that SSO, that federated identity provider, that Zendesk instance, that Okta or Auth0 tenant, that cookie scope, that certificate, that bucket, that CI org, that DNS zone, that link layer.
3. For each pivot, ask the kill question: does the primitive now reach a higher-value company, and what is the terminal asset there (funds, identity, key, settlement, client code execution).
4. Hand every pivot to `escalation-on-landing` as a premise (test, expected evidence, kill asset) and to `total-kill` as a candidate. The matrix records the edge; the engines own the proof.
5. If the pivot is an identity-trust failure (shared helpdesk, unverified signup, alias confusion, federated domain trust), `identity-impersonation` owns the playbook and `zendesk-hunt` owns the support-portal path. This skill supplies the shared-identity graph, not the exploit steps.

## WHEN TO USE

- A campaign covers several affiliated companies or properties (parent, exchange, benchmark administrator, broker, staking arm, L2, acquired platforms, brand link layer).
- A confirmed finding lands in one company and the operator asks what it unlocks elsewhere.
- Before allocating testing budget, and again after every new company profile or confirmed finding.
- When escalation-on-landing or total-kill needs a cross-company edge list to climb.

## FEEDERS

Read these before building anything. Missing input is a named gap, never a guess.

| Feeder | What it supplies |
|---|---|
| `osint-footprint`, `asset-harvest`, `host-coverage` | which companies own which roots and hosts, plus the ownership evidence (CAA, DMARC, DNS, SAN) |
| `recon-ledger`, `recon-scope-triage` | coverage per host family and which recon claims are trusted |
| `scope-policy` plus the policy reading note | explicit list, catch-all clause, third-party main-site exception, exclusions |
| `visual-tech-recon`, `js-endpoint-mining`, `api-spec-recon` | stack per company, API families, versions, hidden surfaces |
| `mobile-recon`, `recon-binary-apps`, `hunt-mobile-api` | app deep-link forms and internal API families that cross company boundaries |
| `historical-sweep`, `info-disclosure`, `js-deobfuscation`, `hunt-secrets-config` | legacy hosts, retired products, leaked config and credentials that reveal shared infra |
| `zendesk-hunt` | shared support-portal identity: which brands the same helpdesk serves, unverified signup and email-change paths, ticket exposure across companies |
| `identity-impersonation` | identity-trust playbooks: helpdesk ticket trick, unverified signup, identity attachment, domain trust, alias confusion, reset rerouting, tenant confusion |
| `hunt-saml`, `hunt-oauth-dcr`, `hunt-mfa-bypass`, `hunt-session`, `hunt-ato` | federated identity mechanics that decide whether a shared SSO actually yields a session |
| `hunt-subdomain` | brand-domain and takeover pivots that redirect identity flows |
| `recon-oauth-dcr`, `recon-push-notifications`, `recon-ai-llm` | registration surface, notification identity, AI connectors that cross company boundaries |
| `hub-lead-nodes`, `obsidian-memory` | the vault graphs and the leads hub, already normalised |
| `chain-hunt` | existing chains, each edge labelled proven or inferred |
| `escalation-on-landing` | the current ladders and which premise each finding has already tried |
| `triage-validation` | which findings can carry a report and which are still leads |
| `report-director` output | the reports already written, with gate verdicts |

The skill also runs standalone from campaign state; the feeders just raise its confidence.

## HUB AND GRAPH ACCESS

This skill is expected to read the shared brain, not a slice of it. Access, in order:

| Source | Path or command | What it answers |
|---|---|---|
| Campaign state | `state/leads.jsonl`, `state/lead_categories.jsonl`, `state/lead_directions.jsonl` | which lead belongs to which company and class |
| Lead graph | `state/lead_graph.json`, `state/neo4j_paths.json` | which nodes connect to which, and the paths between them |
| Brain DB | `python3 scripts/hub_store.py --target <t> --stats`, `--sql "<sql>"`, `--cypher "<cypher>"`, `--top` | findings, escalation gaps, blast radius, chain candidates, coverage gaps, what-did-i-miss |
| Vault | `<vault>/Targets/<t>/*.md` (Overview, Companies, Research, Findings, Chains, Leads Hub, Direction) and `<vault>/Brain/*.md` (TOP, Blast Radius, Chain Candidates, What Did I Miss) | the readable mirror; read hub and index pages rendered where possible |
| Hub mirror | `python3 scripts/hub_feeder.py --target <t> --ensure` then `--once`; `aiyzen-hub feed <t>` | refresh every backend (Obsidian, SilverBullet, SiYuan, Trilium, Neo4j, hub app, HackMap) |
| Skill sync | `python3 scripts/skill_sync.py --target <t>` | the node for this skill and its provenance |

Rules for graph use:

1. Query before claiming. A shared-infrastructure edge must be visible in the graph or in a state file, and the file path goes into the row.
2. Use `--cypher` for path questions ("which companies share this bucket or tenant"), `--sql` for counts, `--top` for what the campaign already ranks highest.
3. The vault is the readable mirror; the DB is authoritative. If they disagree, trust the DB and record the drift.
4. Never write campaign state from this skill; it emits one matrix document and the handoff lines.

## IRON RULES

1. No company without a profile. A missing profile is a named gap.
2. Every edge carries evidence and confidence. An edge exists only when the shared asset is named (account, bucket, tenant, cluster, key, certificate, DNS zone, link layer).
3. Pain is scored, not asserted: value at risk x reachability x irreversibility, basis written next to the number.
4. Cross-kill rows name both companies, the shared asset, the mechanism and the exact evidence that would confirm or kill the edge.
5. Policy class per row: explicit, catch-all, third-party with the main-site exception. No row unclassified.
6. Findings placement is honest: the control that should have caught it, whether it failed, and the control that actually held.
7. Anti-value is part of the deliverable.
8. Output is machine-checkable with `scripts/matrix_lint.py`.

## DEPTH CONTRACT

### Stage 0: group inventory

List every company and property with profile status, host count, policy class coverage, report status, and the shared-infrastructure families it touches. Deduplicate by ownership, not by brand.

### Stage 1: value table

Rows per company: attacker gain, who loses money, reversibility, pain 1 to 10, basis. Name the money (client principal, partner funds, clearing margin, bridged TVS, licence revenue).

### Stage 2: shared-infrastructure graph

The heart of this skill. Build one row per shared asset:

`asset | type | companies sharing it | what a compromise yields | evidence | confidence`

Asset types to enumerate explicitly:

- network: Cloudflare account and zones, origin buckets (S3, GCS, Blob), CDN distributions, load balancers, Vercel/Netlify projects
- identity: Okta tenant and app assignments, Auth0 tenants, SCIM, OAuth client registries, SSO sessions, cookie scopes across roots, federated identity providers that span companies, shared Zendesk or helpdesk instances serving several brands, customer identity graphs built from email or phone
- compute: Kubernetes clusters and namespaces, Nomad, ECS, Lambda, image registries
- supply chain: CI/CD orgs and reusable workflows, npm/PyPI/Gem scope, package signing keys, desktop and mobile update channels
- data: benchmark fix pipelines, market-data feeds, data warehouses, backup buckets, code repositories
- brand: link layer (shortlinks, deep links, app links), DNS zones, certificates and their SANs
- money: PWS partner keys, clearing memberships, custody wallets and hot-wallet signing paths

### Stage 3: cross-kill edges

One row per direction that turns a finding in company A into impact in company B:

`from company + surface | to company + surface | shared asset | mechanism | evidence now | evidence needed | kill score | owner skills`

Score with: blast (users or funds reached) x trust (does it cross an auth or money boundary) x feasibility (proven, one hop, or speculative) x reuse (repeatable or one-shot). Name the kill asset: funds, identity, key, settlement, client code execution.

### Stage 3b: identity pivots (the highest-yield edge class)

For every confirmed finding, walk this list and record a row for each hit:

| Pivot | Question that decides it | Owner |
|---|---|---|
| Shared SSO / federated IdP | does the same issuer authenticate two companies, and does a session from A satisfy B | `hunt-saml`, `hunt-oauth-dcr`, `hunt-session` |
| Shared helpdesk / Zendesk | does one support instance serve several brands, and can an identity be attached without verification | `zendesk-hunt`, `identity-impersonation` |
| Email or phone identity graph | is the customer identity keyed on an email domain or phone shared across companies | `identity-impersonation` |
| Aliasing and normalisation | does the identity parser disagree with the mail or IdP parser (plus-addresses, dots, case, unicode) | `identity-impersonation`, `hunt-auth-bypass` |
| Reset and recovery routing | does a reset token for A land on an origin, domain or mailbox controlled through B | `hunt-forgot-password`, `hunt-ato` |
| Cookie and scope | is a cookie scoped to a parent domain, a wildcard or a sibling brand | `hunt-session` |
| Tenant confusion | does a tenant id, org id or brand header select the wrong company | `hunt-idor`, `identity-impersonation` |

An identity pivot is the fastest route from a medium in one company to a critical in another, because the trust decision often lives in only one place. Name that place and the exact request that tests it.

### Stage 4: group pain top 10 and the cross-kill plan

Ranked top 10 with surface, company, path, why the group feels it, owner skill, policy class. Then a short attack plan: which 3 edges to buy with the next budget, in order, each with the exact test to start and the finding it would produce.

### Stage 5: findings placement and ladders

Per finding: company, surface, current band, ceiling, the one lever that lifts it, the control that failed, the control that held, and the cross-company target it unlocks. Hand each ceiling lever to `escalation-on-landing` as a premise and each kill asset to `total-kill` as a candidate.

### Stage 6: anti-value and policy

Name the surfaces that look severe and pay little (dormant entities, retired products, historical CT noise, AppsFlyer-served brand links standalone) and the policy class of every row used.

### Stage 7: handoff to goals and escalation

Emit the handoff lines in the shape the goal author needs, and a second block in the shape the escalation engine needs (premise, test, expected evidence, kill asset).

## TOTAL-KILL AND ESCALATION INTERLOCKS

- `escalation-on-landing`: every cross-kill edge becomes a premise list. The matrix supplies, per edge, the exact test and the evidence that confirms or kills it. The engine owns the ledger, the two-negative rule and the named gates; this skill does not close a line.
- `total-kill`: every kill score row names its terminal asset (funds, identity, key, settlement, client code execution). The engine owns kill criteria and sequencing; this skill supplies the group-level candidate set and the shared-asset path.
- `chain-hunt`: an edge the matrix marks proven is a chain candidate; hand it over with the evidence path. An edge marked "one hop" is a chain task, not a claim.
- `report-director`: a cross-kill edge never becomes a report until both companies' consequences are proven. The matrix supplies the propagation paragraph, not the finding.
- Interlock rule: no medium or low may be parked while a cross-kill edge to a pain 9 or 10 company is unproven and reachable. The matrix is the priority input to that decision.

## MATRIX TEMPLATE

See `templates/impact-matrix.md`. Required sections, in order: companies and profile status; value table; dependency and propagation edges; cross-kill edges; group pain top 10; findings placement; anti-value; policy class; handoff lines; sources and gaps.

## GATES

- G1 every company has a profile or a named gap.
- G2 value table columns complete for every row.
- G3 every propagation and cross-kill edge has a shared asset, evidence and confidence.
- G4 every top-10 entry names a real surface and an owner skill.
- G5 every findings row names a lever and both controls.
- G6 every row carries a policy class and a kill asset where it claims a kill.
- G7 `python3 scripts/matrix_lint.py --doc <file>` exits 0.
- G8 the two handoff blocks are present: goal lines and escalation lines.

## OUTPUT

- `research/companies/06_cross_company_impact.md` (main matrix)
- `research/companies/07_cross_company_weakness_strength.md` (twin)
- `research/companies/06_cross_kill_edges.md` (the edge table and attack plan when it grows past the matrix)
- Handoff blocks for `artex-task-builder` and for `escalation-on-landing`

Planner output: `state/artex/<task>/impact-matrix.json` (companies, shared assets, cross-kill edges, top-10, handoff lines).

## ROUTING AND BOUNDARY

| route | target |
|---|---|
| a company profile is missing or thin | `osint-footprint`, `asset-harvest`, `host-coverage` |
| shared asset unseen in the graph | `hub-lead-nodes`, then `obsidian-memory` |
| policy class unclear | `scope-policy` plus the policy reading note |
| the edge is a shared helpdesk identity | `zendesk-hunt`, then `identity-impersonation` |
| the edge is federated identity, SSO or session trust | `hunt-saml`, `hunt-oauth-dcr`, `hunt-session`, then `hunt-ato` |
| the edge is an identity-trust failure of any other shape | `identity-impersonation` |
| an edge is proven and needs a chain | `chain-hunt` |
| an edge needs a test task | `artex-task-builder` |
| an edge is the strongest way to Critical | `escalation-on-landing`, then `total-kill` |
| results ready to file | `report-director`, `report-lifecycle` |

Boundary: this skill plans and ranks. It does not test, does not file and does not close findings.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `osint-footprint` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).

# Feeders: where context comes from

A skill without inputs guesses. This is the shared map every skill points to. Read the row that matches the class, take the material, then test.

## The two stores

| Store | Path | Authority |
|---|---|---|
| Engine database | Postgres: explorations, assets, intents, findings, activity | **authoritative** |
| Campaign state | `~/recon/<target>/state/`, `audit/`, `mine/`, `findings/`, `urls/` | authoritative for what a tool saw |
| Obsidian vault | `<engagement>/<Target> vault/` or `Targets/<t>/` | the readable mirror, with provenance |

Where they disagree, the database wins, then the state files, then the vault.

## Canonical feeders

| Feeder | Path or command | What it gives |
|---|---|---|
| Scope | `state/scope.json`, `scope.md` | in and out of scope, excluded classes, rate rules |
| Asset inventory | `recon/`, `subs`, ASN, CT, `state/assets` | hosts, ports, certificates, ownership |
| URL surface | `mine/urls.txt`, `urls/`, `state/params.txt` | endpoints and injectable parameters |
| JS corpus | `urls/js.txt`, `mine/`, source maps | endpoints, secrets, prices, feature flags |
| Test history | `state/loop.jsonl`, `audit/*.tsv` | what was tested, in which identity, with what result |
| Findings and evidence | `findings/`, `<target>/evidence/` | what fired, with the capture |
| Identities | `state/identities.tsv`, `osint/identities.jsonl` | accounts, roles, stages reached |
| Chains | `state/chains.jsonl` | composition and the unproven edge |
| Escalation | `ESCALATION_LEDGER.md`, `state/thinking.jsonl` | which premises were already mutated |
| Vault graph | `vault-graph.json`, `vault-gaps.tsv` | which claims exist, and which are unproven |
| Program rules | `https://www.hackerone.com/...`, `wrike.com/security/report` or the program page | severity model and exclusions |
| Relation graph | `osint/relations.jsonl` | aliases, parent, subsidiaries, acquisitions and brand roots for the historical sweep |
| Reports root | `<project>/10_reports` (fixed name, project root, never nested) | every report, index and lifecycle state |
| Prior filings | `findings/filed-findings.md`, `10_reports/` | do not re-file a closed item |
| Ranked set | `state/values.jsonl` | the ready set and the value bar |
| Kill path | `state/total_kill/kill-queue.json`, `kills.jsonl` | the chosen path and its criteria |
| Proof status | `state/verification/<id>.json`, `audit/verification_gate_*.tsv` | what passed the gate |
| Attempt record | `state/completion/<attempt>.md` | expected vs observed vs delta |
| Variants | `state/variants.jsonl` | sibling tests and their result |
| Hostile run | `audit/sandbox-run-<id>.json`, `dist/<id>/SHA256SUMS.txt` | the isolated reproduction |
| Lead file | `notes/<REF>-<slug>.md` | the durable per-finding file |
| RCE file-write leads | `state/rce/leads.jsonl` | every path, filename, extension, upload and export candidate; one row per lead |
| Report state | `10_reports/INDEX.md`, `<bundle>/LIFECYCLE.json`, `<bundle>/SUBMISSION_RECORD.md` | what is ready, filed or decided |
| Stale leads | `audit/stale_leads.tsv` | open leads tried only once, with the next angle |
| browse status | `browse status --json` (relay `127.0.0.1:19988`) | whether the real browser is paired and which tabs exist before a browser-driven test |
| caido history | `python3 scripts/caido_history.py --list` (proxy `127.0.0.1:8081`) | the captured request/response record and its id before a replay |
| subq snapshot | `<state>/subq/snapshot.json` (sha256 `snapshot_id`) + `Brain/SubQ Council.md` | the whole-campaign text the SubQ Savant reads and the latest Snap decision |

## Collecting tools

```bash
python3 ~/.aiyzen/scripts/vault_graph.py --vault <vault> --check     # graph drift
python3 ~/.aiyzen/scripts/business_model.py --dir ~/recon/TARGET    # money model
python3 ~/.aiyzen/scripts/cloud_candidates.py --dir ~/recon/TARGET  # bucket names
```

All three are read-only and write a machine file plus a markdown view.

## The rule

1. Read the vault before the bundle. It already knows which identities exist and which path was seen.
2. Name the source of every claim. A finding without `source` and `evidence` is a hypothesis.
3. Write back through `obsidian-memory` when a node is missing. Route a missing test to `what-did-imiss` and the owning `hunt-*`.
4. A row in the inputs table that is empty is itself the finding: record it, route it, do not pretend the model is complete.

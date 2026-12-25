# Brain sync guide: AIYZEN engine <-> ARTEX task

How one campaign's brain and an ARTEX task's brain stay in step, per target,
without mixing projects.

## Mechanism

`scripts/peer_brain_sync.py` (engine-level, installed at `~/.aiyzen/scripts/` or
`$AIYZEN_ROOT/scripts/`). One campaign = one peer pairing = one config.

    python3 <root>/scripts/peer_brain_sync.py --target <t> [--dry-run]
    python3 <root>/scripts/peer_brain_sync.py --target <t> --push-only | --pull-only
    python3 <root>/scripts/peer_brain_sync.py --target <t> --peer-dir /path/to/task --peer-subdir <t>

Per-campaign config: `<campaign>/state/peer_sync.json`

    {
      "peer": "artex",
      "peer_dir": "/home/arslan/ARTEX/data/tasks/<N>",
      "peer_subdir": "<target snapshot folder>",
      "peer_leads": "lead-brain/lead_db.jsonl",
      "push": true,
      "pull": true
    }

## Per-task separation (hard)

- Every campaign keeps its own state, vault and brain DBs. The script only
  writes inside that campaign and inside the peer task dir's snapshot subdir.
- The guard refuses a `peer_subdir` that escapes the peer dir or points at
  another campaign.
- Never share one vault or one brain DB across campaigns.

## What crosses on every tick

| Direction | Files |
|---|---|
| Engine -> peer | `state/{leads,findings,escalations,escalation_ladder,chains,top_issues}.jsonl/json` |
| Engine -> peer | vault `Targets/` notes and `Brain/` notes |
| Engine -> peer | NEVER the live DB binaries (`hub.duckdb`, `hub.kuzu`, `hub.sqlite`) - a copy of a running DB can be corrupt |
| Peer -> engine | peer lead DB delta -> `state/peer_sync/delta_latest.jsonl` |
| Peer -> engine | new in-scope hosts appended (deduped) to `frontier.jsonl` with `source: <peer>-sync` |

Log: `state/peer_sync/sync.log`. Query the engine brain instead of copying it:
`hub_store.py --target <t> --stats | --sql "..." | --cypher "..."`.

## Scheduling

One shell automation per campaign, every 5 minutes:

    python3 <root>/scripts/peer_brain_sync.py --target <t>

Example in the kraken campaign: wrapper `01_recon/state/artex_sync/artex9-sync.sh`
(calls the engine script, then writes `Brain/FRESHNESS.md` for the peer).

## Consuming the leads

- In the peer snapshot, `state/leads.jsonl` carries `kind: verdict` rows:
  `<test> [<finding>]: <verdict> - gate: <gate>` with an owner skill.
- `p1` in a worker `report.json` may be a bool OR a string ("NO"/"yes"); the
  formatter interprets it (fix `b8c5c41`). "P1 YES" only appears for a truthy
  yes/true/1/p1.
- Findings carry `end_state` (`proven_p1` / `closed_negative` / `hard_gate`),
  `attempts` and `severity`, all derived from the escalation ledger.

## Writing back

The peer's own brain stays authoritative on its side (`lead-brain/lead_db.jsonl`).
The engine pulls it; the peer consumes the engine snapshot. Nothing is written
into the other side's DB by the sync.

## Verification

    sha256sum -c <bundle>/SHA256SUMS.txt     # report bundles
    wc -l state/peer_sync/delta_latest.jsonl # pulled delta
    tail -3 state/peer_sync/sync.log         # per-tick trail

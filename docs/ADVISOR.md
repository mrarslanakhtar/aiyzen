# Advisor

The advisor is a standing, tool-less reviewer. It never edits and never relies on tools; every call embeds its context inline.

## Components

- `apps/advisor-live/daemon.py` - background loop. State-gated advice (brain brief + TOP items inline), live watch (daemons, guard, cron, plugin failures, repo code hash) with a heartbeat in `state/advisor_heartbeat.json`, periodic defect scan over six rotating areas with the files inlined, plus `--defect-once` and `--live-once`.
- `apps/advisor-live/turn_review.py` - passive per-turn review. Content-addressed delta per session, blocked/concern delivered, nit feed-only, fingerprint dedupe, redaction, commit-on-success cursor, failure backoff.
- `apps/advisor-live/ensure.sh` + `deploy/bin/advisor_ensure.sh` - keep-alive, restarts the daemon when `daemon.py`/`turn_review.py` hash changes, re-asserts MCP entries.
- `plugins/advisor-feed.ts` - injects `advisor_feed.latest` and (fallback) `advisor_turn.latest` into the next prompt; freshness, cooldown, hash dedupe, child-session skip.
- `apps/advisor-live/targets.example.json` / `~/.config/opencode/advisor-targets.json` - per-campaign base/model/interval/watch.

## Files

| Path | Meaning |
|---|---|
| `state/advisor_feed.jsonl` / `.latest` | daemon advice history / newest substantive advice |
| `state/advisor_turn.latest` | turn note awaiting delivery |
| `state/advisor_heartbeat.json` | live probe (daemons, guard, cron, repo hash, anomalies) |
| `state/defect_candidates.jsonl` | scanner claims, `verified:false` |
| `00_memory/ADVISOR_LIVE.md` / `ADVISOR_DEFECTS.md` | human-readable history / scan output |

## Bounds

Read-only `--agent plan`, 240s scan timeout, max 2-3 notes, silence when fine, per-session cooldown, dedupe fingerprints, failure backoff (halt 30 min after 5), logs rotate at 1 MB. `ADVISOR_TURN_OFF=1` disables turn review; `ADVISOR_NO_CRON=1` skips cron.

## Restart contract

`ensure.sh` compares the hash of `daemon.py` + `turn_review.py` with `apps/advisor-live/.version`; on mismatch it stops the pidfile process and starts the new build. Never edit the files without letting ensure.sh run.

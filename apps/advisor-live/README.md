# advisor-live

A standing background advisor for OpenCode campaigns.

A small Python daemon watches a campaign's brain files. When they change, it asks a
long-context model for the next three moves, the gaps, and the biggest risk. The answer is
written to a feed that an OpenCode plugin injects into the next prompt of that campaign.
An idle campaign costs nothing because the model is only called on a state change.

```
cron (@reboot, every minute)
  └─ ensure.sh
       └─ daemon.py --target X --ensure        idempotent, pidfile + start_new_session
            └─ loop: signature changed?
                 ├─ pre_sync (optional, keeps global gates fresh)
                 ├─ opencode run -m <model> ... (cwd = campaign)
                 └─ state/advisor_feed.jsonl
                    state/advisor_feed.latest     last substantive advice only
                    00_memory/ADVISOR_LIVE.md     append-only log

plugin/advisor-feed.ts
  └─ session "prompt" hook: read latest, inject with marker, freshness, cooldown, hash
```

## Why this shape

- **Daemon, not a subagent.** A subagent dies with the session. A daemon survives
  restarts, model switches, and crashes, as long as cron re-runs `ensure.sh`.
- **State-gated.** The signature is a hash of `size + mtime` for a small watch list. No
  change, no call. This is what makes a 5-minute interval cheap.
- **Two files, two jobs.** `advisor_feed.jsonl` is history for audits; `latest` is the one
  block the agent sees. `latest` keeps the last substantive advice and is never wiped by
  an `UNCHANGED` cycle.
- **The plugin is the delivery leg.** A file the agent must remember to read is a file the
  agent will skip. The prompt hook makes it mandatory without changing the model prompt
  files.

## Passive turn review (per session turn)

On `session.idle` the advisor-feed plugin dumps the session transcript to `state/turn_context.json` and runs `turn_review.py`. It reviews only the new delta and emits at most 3 notes tagged `blocker:` / `concern:` / `nit:` (or `NONE` when the turn is fine). Notes are injected into the same session via `session.synthetic`, and also written to the feed for the next prompt. Guards: per-session delta index, fingerprint dedupe (a repeat must escalate to blocker to reappear), 60s per-session cooldown, read-only `--agent plan`, bounded context. Disable with `ADVISOR_TURN_OFF=1`.

## Install

```bash
git clone <this repo> ~/advisor-live
cd ~/advisor-live
./install.sh
$EDITOR ~/.config/opencode/advisor-targets.json
./ensure.sh
```

`install.sh` copies the plugin, creates the config once, adds two guarded cron lines, and
starts the daemons in `targets.json`.

Requirements: Python 3, `opencode` on PATH, a model that works on your plan, and
`jq` only if you want to inspect the feed from the shell.

## Config

`~/.config/opencode/advisor-targets.json`

```json
{
  "model": "opencode-go/subq-savant-1.4-free",
  "interval": 300,
  "timeout": 420,
  "pre_sync": "python3 /home/me/arsenal-skills/scripts/skill_sync.py --auto",
  "targets": [
    {"target": "demo", "base": "/home/me/recon"},
    {"target": "second", "base": "/home/me/recon", "interval": 600,
     "watch": ["state/extra-signal.json"]}
  ]
}
```

| field | meaning |
|---|---|
| `target` | directory name under `base`, or an absolute path |
| `base` | parent directory for relative targets |
| `model` | any model your OpenCode plan can call; free lanes first |
| `interval` | seconds between signature checks |
| `timeout` | model call timeout |
| `pre_sync` | shell command run before each model call (optional) |
| `watch` | extra files added to the signature beyond the defaults |

Default watch list: `state/brain_brief.json`, `state/findings.jsonl`,
`state/thinking.jsonl`.

## The prompt contract

The daemon sends the brain brief, line counts, and the previous advice, then asks for
exactly three sections, max 200 words:

1. NEXT 3 ACTIONS
2. WHAT IS MISSING / WEAK
3. BIGGEST RISK RIGHT NOW

If nothing material changed it must answer `UNCHANGED`. Keep the contract short; long
prompts produce long advice the plugin then truncates.

## Files it writes

| file | content |
|---|---|
| `state/advisor_feed.jsonl` | one JSON row per cycle: `ts`, `target`, `model`, `advice` |
| `state/advisor_feed.latest` | last substantive advice, the block the plugin injects |
| `00_memory/ADVISOR_LIVE.md` | append-only human log |
| `state/advisor.log` | cycle log: rc, duration, chars |
| `state/advisor.pid` | pidfile for the one-daemon rule |

## Operations

```bash
./daemon.py --target demo --base ~/recon --once     # one cycle, prints the advice
./daemon.py --target demo --base ~/recon --ensure   # start if not running
./daemon.py --target demo --base ~/recon --stop     # stop
./daemon.py --auto --config ~/.config/opencode/advisor-targets.json --ensure
tail -f ~/recon/demo/state/advisor.log
jq -r '.ts + " " + (.advice|split("\n")[0])' ~/recon/demo/state/advisor_feed.jsonl | tail
```

## Eight failure modes this repo already handles

1. **Session ends, daemon must not.** `pidfile` + `start_new_session` + cron `@reboot`
   and every minute.
2. **Two daemons for one campaign.** `running()` checks the pidfile; `--ensure` refuses a
   second start.
3. **Token burn on an idle campaign.** Signature gate; no change, no model call.
4. **`UNCHANGED` wiping the real advice.** `latest` is only written for substantive
   answers.
5. **A global gate blocking the model call.** `pre_sync` runs before the call. Point it at
   your own vault-sync or lint hook.
6. **The agent never reading the feed.** The plugin injects it at prompt time with a
   freshness window, a cooldown, a content hash, and a child-session skip.
7. **A malformed model answer.** The plugin drops CLI help and raw event JSON, and the
   daemon falls back to raw stdout only when the JSON stream is empty.
8. **One bad cycle killing the loop.** The daemon catches every exception per cycle and
   logs it.

## Security

- The daemon reads campaign files and writes advice. It does not touch targets and makes
  no network calls other than the model call.
- Keep campaign secrets out of `state/brain_brief.json`. The brief is sent to the model.
- The plugin only appends a labelled block to the prompt. It never rewrites the user's
  text or the system prompt.

## Uninstall

```bash
./daemon.py --auto --config ~/.config/opencode/advisor-targets.json --stop
crontab -l | grep -v 'advisor-live/ensure.sh' | crontab -
rm -f ~/.config/opencode/plugins/advisor-feed.ts
```

## License

MIT. See `LICENSE`.

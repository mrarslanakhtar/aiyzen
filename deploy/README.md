# deploy/ - every AIYZEN automation, versioned with the repo

A clone must behave like a working machine. This directory holds the automation
surface that used to live only in `~/.config/opencode`, so `bootstrap.sh` /
`install_automations.py` can put it on any new machine.

| Path | Installed to | Purpose |
|---|---|---|
| `config/RULES.md` | `~/.config/opencode/RULES.md` | engine rules 1-28 (scope, disk-first, loop, monitor, brain, TOP, doctrine) |
| `config/AGENTS.md` | `~/.config/opencode/AGENTS.md` | model routing, advisor/worker roles, parallelism cap |
| `plugins/vault-autosync.ts` | `~/.config/opencode/plugins/` | stop/idle sync, brain/advisor ensure, guard |
| `plugins/advisor-feed.ts` | `~/.config/opencode/plugins/` | inject live advisor + TOP context into the next prompt |
| `plugins/auto-fallback.ts` | `~/.config/opencode/plugins/` | model fallback on 429/403 |
| `bin/advisor_ensure.sh` | `~/.config/opencode/` | keep advisor daemon alive (cron) |
| `bin/mcp_guard_ensure.sh`, `bin/mcp_guard.py` | `~/.config/opencode/` | keep MCP config valid |
| `bin/caido_start.sh`, `bin/caido_login.sh` | `~/.config/opencode/` | proxy lifecycle |
| `bin/aiyzen-sync` | `~/.local/bin/` | hub regeneration |
| `bin/sync-harnesses.sh` | `~/.config/opencode/` | mirror state to harnesses |
| `config/CLAUDE.md` | `~/.claude/CLAUDE.md` | master operating context (phases, evidence labels, falsification) |
| `bin/aiyzen-hub` | `~/.local/bin/` | hub CLI (serve/feed/app) |
| `bin/opencode-snapshot-health.sh` | `~/.local/bin/` | keeps the edit-snapshot pipeline healthy |
| `cron/aiyzen.cron.template` | crontab (idempotent merge) | keepers + feeder + skill sync |

## Install

```bash
python3 scripts/install_automations.py          # install + cron + verify
python3 scripts/verify_install.py               # prove everything exists (exit 1 + list)
```

Skills are linked from `skills/` into the harness, the `instructions` list is
updated to load the copied `RULES.md`/`AGENTS.md`, and cron lines are stripped and
re-added so re-running never duplicates them. Existing files are backed up first.

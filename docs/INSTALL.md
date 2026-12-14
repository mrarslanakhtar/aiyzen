

## Install the skills only

```bash
git clone https://github.com/mrarslanakhtar/aiyzen.git ~/aiyzen
~/aiyzen/scripts/link.sh
~/aiyzen/scripts/opencode-commands.sh
python3 ~/aiyzen/scripts/validate-skills.py
```

`link.sh` is idempotent. It replaces symlinks. If a harness already has a real directory for a skill, it moves that directory to `~/.aiyzen-backup/<harness>/<name>.<timestamp>` and links the AIYZEN copy. Set `AIYZEN_BACKUP` to change the backup root.

Build a distributable archive:

```bash
~/.aiyzen/scripts/package.sh
# dist/aiyzen.tar.gz and .sha256
```

| Harness | Skill root |
|---|---|
| omp / agents | `~/.agents/skills` |
| Claude Code | `~/.claude/skills` |
| Codex | `~/.codex/skills` |
| OpenCode | `~/.config/opencode/skills` |
| Hermes | `~/.hermes/skills` |

Restart the harness after install so it rescans skill roots and commands.

### Updating the imported layer

```bash
git -C /path/to/Claude-BugHunter pull
python3 ~/.aiyzen/scripts/import_claude_bughunter.py --src /path/to/Claude-BugHunter
python3 ~/.aiyzen/scripts/import_recon_skills.py --src /path/to/recon-skills
~/.aiyzen/scripts/link.sh
~/.aiyzen/scripts/opencode-commands.sh
```

The importer keeps the upstream body intact, refreshes the hardening overlay, and records provenance. Maintenance details are in [`docs/MAINTENANCE.md`](docs/MAINTENANCE.md).


## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Slash commands missing | harness not restarted | restart after `opencode-commands.sh` |
| Skill not listed | symlink missing | run `link.sh`, check the root |
| Scope check rejects everything | no allow rule matched | inspect `scope.json`, fix the input file |
| Allowed host rejected | pattern is exact | use `*.domain` or `**.domain` |
| Campaign does not advance | phase artifact missing | read `campaign.json` history and `next` |
| Audit always incomplete | state not logged | every test must call `state_log.py append` |
| Round adds nothing | surface saturated for now | use forced pivots, then audit again |
| Report linter fails | path or shape issue | fix the first error, rerun |
| Package does not reproduce | external path | embed the file, rebuild hashes |
| Vault note stale | sync not run | run `obsidian_sync.py` after the audit |


## Never shipped

Three things stay local, never in git: **API keys** (`env`, `.env`, `~/.aiyzen/env`), **project/campaign data** (`state/`, `Targets/`, `*.duckdb|kuzu|sqlite|db`, vaults), and **Caido binaries** (`tools/caido/`). They are all in `.gitignore`.

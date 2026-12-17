## Full engine install

Short OpenCode prompt: [`INSTALL-PROMPT.md`](../INSTALL-PROMPT.md). It runs the manual command below, enforces `ready.py`, and stops at READY.

Manual install command (one command installs the CLI, the rules, the plugins, the keepers, the skill catalogue and the commands, then runs the ready gate):

```bash
git clone https://github.com/mrarslanakhtar/aiyzen.git && cd aiyzen && ./install.sh
# or, non-interactive: curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/aiyzen/master/install.sh | bash
```

| Flag | Default | Meaning |
|---|---|---|
| `--home DIR` | `~/.aiyzen` | install root (engine copy, launcher target) |
| `--bin DIR` | `~/.local/bin` | where the `aiyzen` launcher is written |
| `--vault DIR` | `<home>/aiyzen-vault` | Obsidian vault |
| `--no-skills` | off | do not link skills into harness roots |
| `--no-deps` | off | skip system/Python dependency installation |
| `--no-tools` | off | skip the recon toolchain download (subfinder, dnsx, httpx, naabu, katana, tlsx, asnmap, mapcidr, gau, waybackurls + optional recon extras) |
| `--no-obsidian` | off | skip the Obsidian vault and MCP entry |
| `--uninstall` | - | remove the launcher, keepers, plugins, managed cron and skill links (data is kept) |
| `--source DIR` | the script's repo | install from another checkout |

`bootstrap.sh` is `install.sh` plus the optional Neo4j/Affine docker stack, the ARTEX bridge and a smoke test (`bash bootstrap.sh [--no-docker] [--artex-url URL]`).

After install:

```bash
cp ~/.aiyzen/env.example ~/.aiyzen/env     # add model keys (or: opencode auth login)
python3 ~/.aiyzen/scripts/ready.py         # must print: AIYZEN IS CONFIGURED AND READY TO USE
python3 ~/.aiyzen/scripts/ready.py --fix   # run the safe fixes, then re-check
python3 ~/.aiyzen/scripts/verify_install.py  # the same checks without the ready wrapper
```

`ready.py` names every defect with the command that fixes it and never prints the READY line when anything is missing. A reinstall is idempotent, including on a machine that already has campaigns.

A `pip install .` ships the CLI and the engine data under `<prefix>/share/aiyzen`; the skill catalogue is installed by `install.sh` into the harness roots, not by pip.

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

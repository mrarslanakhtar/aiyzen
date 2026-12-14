# Obsidian vault setup and troubleshooting

This page exists so the vault and MCP problem is fixed once, not rediscovered every session. If the Obsidian MCP stops working, read this first.

## Where the vault lives

The vault lives in WSL, inside the engagement, never in a Windows Documents folder.

| Scope | Path |
|---|---|
| Per engagement | `<engagement>/<Target> vault`, for example `/home/arslan/rapyd/rapyd-vault` |
| Gartenhaus example | `/home/arslan/zenguard_identity/work/outputs/gartenhaus-2026-001/gartenhaus-vault` |
| Shared engine | `/home/arslan/.aiyzen/aiyzen-vault` |

`obsidian_sync.py` defaults `--vault` to `<target_dir>/<Target> vault`. The vault folder is always named after the engagement, for example `rapyd-vault`, hyphenated and space-free, for example `rapyd-vault`, never a bare `vault`. The installer creates the shared vault and any engagement vault it finds.

Open a WSL vault from Windows Obsidian with:

```
\\wsl.localhost\Ubuntu\home\arslan\rapyd\rapyd-vault
```

Do not copy the vault to `/mnt/c`.

## The Obsidian MCP must be started correctly

`obsidian-mcp` requires a `serve` subcommand and one `--vault id=path` pair per vault, maximum ten.

```json
{
  "mcp": {
    "obsidian": {
      "type": "local",
      "command": [
        "obsidian-mcp", "serve",
        "--vault", "main=/home/arslan/.aiyzen/aiyzen-vault",
        "--vault", "rapyd=/home/arslan/rapyd/vault",
        "--vault", "gartenhaus-2026-001=/home/arslan/zenguard_identity/work/outputs/gartenhaus-2026-001/vault"
      ],
      "enabled": true
    }
  }
}
```

A bare `["obsidian-mcp"]` command is the most common cause of a dead MCP. The server starts, finds no vault, and exposes no tools. The installer writes the correct command.

## Every vault needs a `.obsidian` directory

`obsidian-mcp` refuses a vault that has no `.obsidian` directory and reports `VAULT_NOT_INITIALIZED`. Create it, or open the folder once in Obsidian.

```bash
mkdir -p /home/arslan/rapyd/vault/.obsidian
echo '{}' > /home/arslan/rapyd/vault/.obsidian/app.json
```

## Verify before blaming the client

```bash
obsidian-mcp doctor \
  --vault main=/home/arslan/.aiyzen/aiyzen-vault \
  --vault rapyd=/home/arslan/rapyd/vault
```

Each vault must report `readable: true` and `writable: true`.

## Common failures and fixes

| Symptom | Cause | Fix |
|---|---|---|
| MCP loads but no obsidian tools | command is `obsidian-mcp` without `serve --vault id=path` | write the full command, restart OpenCode |
| `VAULT_NOT_INITIALIZED` | vault has no `.obsidian` directory | create `.obsidian`, or open once in Obsidian |
| Vault appears under Windows Documents | old default `~/Documents/Obsidian/Main` | use the engine vault `~/.aiyzen/aiyzen-vault` |
| A new engagement is missing from the tools | vault not in the MCP command | run the installer again, or add `--vault id=path` |
| More than ten vaults | MCP limit | keep ten or fewer, merge older engagements into the shared vault |
| Tools work, edits do not persist | vault path is read only, or points at `/mnt/c` | move the vault into WSL |

## Repair in one pass

```bash
aiyzen install --no-deps   # or: ./install.sh --no-deps
obsidian-mcp doctor --vault main=$HOME/.aiyzen/aiyzen-vault
```

Then restart OpenCode so it reloads `opencode.json`.

## Sync the hub

```bash
aiyzen obsidian --target rapyd --base /home/arslan
aiyzen obsidian --target gartenhaus-2026-001 --base ~/zenguard_identity/work/outputs
```

Each run writes or refreshes `Work Hub.md`, `Vault Setup.md`, the target overview, findings, identities, evidence index, reports, analysis and sessions inside that engagement's vault.


## Memory and context

`obsidian-memory` mirrors the campaign into:

```text
Vault/Targets/<target>/Overview.md
Vault/Targets/<target>/Sessions/YYYY-MM-DD.md
Vault/Targets/<target>/Findings/
Vault/Targets/<target>/Dead-Ends.md
Vault/Targets/<target>/Decisions.md
```

Run it after every audit:

```bash
python3 ~/.aiyzen/scripts/obsidian_sync.py --target acme
```

The machine state in `~/recon/acme/` remains authoritative. The vault is the readable mirror for a new session, a handoff, or a human reviewer. Obsidian is local Markdown, so it survives session resets, compaction and vendor changes. NotebookLM or another research tool can summarize external sources, but it is not the operational memory.

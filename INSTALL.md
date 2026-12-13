# Install AIYZEN (fully automated, any harness)

Paste this to an agent in any harness that can run shell, or run it yourself. The
bootstrap is idempotent and sets up the engine, the **AIYZEN-HUB** stack
(notes + mapper + grapher + Obsidian + hub app + HackMap + Neo4j), the vault, the
autosync plugin and the CLI. Nothing is filed.

## One command
```bash
git clone https://github.com/mrarslanakhtar/aiyzen && cd aiyzen
bash bootstrap.sh
# optional: Claw/ARTEX already running locally ->
bash bootstrap.sh --artex-url http://127.0.0.1:8787/mcp
# no docker:
bash bootstrap.sh --no-docker
```

## What the agent should do
1. Confirm `git`, `python3`, `pip3` exist; `docker` optional.
2. Run `bash bootstrap.sh` (add `--artex-url` only if the user has ARTEX running,
   add `--no-docker` if docker is unavailable).
3. If pip fails under a PEP-668 error, rerun with `--break-system-packages`.
4. Tell the user to **restart the harness** so MCP servers and the `Stop` plugin load.
5. Verify: `aiyzen-hub status` and `bash apps/aiyzen-hub/tests/smoke.sh`.

## Manager the user gets: `aiyzen-hub`
```
aiyzen-hub up | down            # graph DB stack
aiyzen-hub feed <target>        # aggregate leads + sync ALL backends + feed next skills
aiyzen-hub serve <target>       # http://127.0.0.1:8788/lead_hub.html
aiyzen-hub paths <target>       # attack-path / hub queries
aiyzen-hub gate <target>        # stale-vault guard
```
`feed` is also run automatically at every skill handoff (item 2) and every 5 test
rounds, so the hub is always current and every next skill reads it as an input.

## ARTEX (optional MCP bridge)
`python3 scripts/artex_connect.py --url http://127.0.0.1:8787/mcp [--token JWT]`
registers ARTEX as a remote MCP server. Remove with `--remove`. AYZEN runs fine
without it.

## Notes
- Engine vault: `~/.aiyzen/aiyzen-vault`. One vault per project under
  `<project>/03_vaults/<project>_obsidian_vault` (created by `vault_registry.py`).
- Neo4j: `http://127.0.0.1:7474` (credentials in `apps/aiyzen-hub/.env`).
- The operator files findings; the engine drafts.

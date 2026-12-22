# Zenguard Engine

A recon-focused offensive-security engine, built **one step up from
[AIYZEN](https://github.com/mrarslanakhtar/aiyzen)**: AIYZEN is the generic engine,
Zenguard is the recon specialization.

What the recon layer adds on top of the generic engine:

- **42 recon skills** with a machine-checked contract graph (`skill_contract.json`):
  every skill declares what it consumes and produces, and the graph is validated
  (`orphans=0 dead_ends=0 order_violations=0`).
- **Discovery-first execution order**: scope -> estate/company graph -> asset
  sources -> resolution -> archives -> JS surface -> API surface -> triage.
- **Loop automation**: `recon_matrix.py` (resumable skill x model matrix with
  per-cell provenance and flock on every writer), `supervisor.py` (corrector tick),
  `feed_daemon.py` (deduplicated hub feed), `process_guard.py`, `recon_governor.sh`.
- **Model rotation** (`model_rotation.py`): a free-only allowlist, live probing,
  cooldowns, per-model caps, in-place fallback (the cell keeps its identity).
- **Source resilience** (`source_fetch.py`): CT/reverse-IP/archive sources with
  cache, health table and a retry queue, plus a local PTR fallback.
- **Green gate** (`green_gate.py`): the deterministic definition of "automation
  green" (ready, loop monitor, vault graph, skill graph, matrix evidence, crontab,
  secret scan, crash loop, disk, advisor items dispositioned).
- **Diffing pipeline**: historical vs live JS sets, zombie endpoints, param and
  AST drift, chunk-manifest reconstruction, GraphQL operation recovery.

## Layout

```
automations/loop/      the runnable loop and its tools
automations/resume/    new-machine bootstrap, cron template, secret scan
automations/host/      service keeper, log rotation, browser launcher
automations/harness/   MCP guard, fallback plugin
automations/lib/       the shared parameter resolver
skills/                the recon skills (SKILL.md each)
opencode/              the OpenCode config template (placeholders only)
```

Every script resolves its parameters from the environment, then a `campaign.env`
found up-tree, then a documented default (`lib/lib.sh`, `loop_paths.py`).

## Quick start

```bash
git clone <this repo> && cd zenguard-engine
cp automations/loop/campaign.env.example automations/loop/campaign.env   # edit
bash automations/resume/install_campaign_cron.sh /path/to/campaign
python3 automations/loop/model_rotation.py probe --workers 2
python3 automations/loop/green_gate.py
```

## Authorized use only

This engine is for security testing inside a written scope (bug bounty program,
pen test engagement, your own systems). It enforces bounded requests (1 request
per second per host, no DoS, no brute force), records evidence on disk before
any claim, and never submits anything: the operator files.

## License

MIT for this content, with the upstream AIYZEN notices kept (see `NOTICE.md`).

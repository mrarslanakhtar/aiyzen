# kit - the generic layer

Everything here is project-agnostic. Parameters come from env or `campaign.env` (`automations/lib/lib.sh`).

```
kit/
  install.sh            install into any campaign: --campaign DIR [--target N] [--cron] [--vault] [--config]
  automations/
    loop/               rotation, matrix, supervisor, feed daemon, process guard, governor, handover, r2 miners
    resume/             cron template + installer, bootstrap, secret scan, RESUME template
    host/               service keeper, log rotation, Brave + Caido launcher
    harness/            OpenCode MCP guard, auto-fallback plugin
    silverbullet/       MCP token refresh
    lib/lib.sh          the shared parameter resolver
  skills/               expanded skills: estate-discovery, osint-footprint, url-js-harvest
  install_skills.sh     copy them into the engine (backs up the old SKILL.md)
  opencode/
    opencode.json.template   config with {{HOME}} {{CAMPAIGN}} {{TARGET}} and ${PROVIDER_API_KEY} placeholders
    agents/ commands/ plugins/ DOCTRINE.md RULES.md AGENTS.md keepers
```

## Quick use

```bash
bash kit/install.sh --campaign ~/work/acme --target acme --cron --vault --config
```

The installer copies the loop scripts into `<campaign>/01_working/loop/`, writes `<campaign>/zenguard/campaign.env`, optionally installs cron, registers the vault and renders the OpenCode config. It never touches campaign data.

## Rules the kit encodes

- Free models only, from the ranked allowlist (`model_rotation.py top`).
- 5 subagents parallel, 2 per model, 2 skills per worker.
- One writer per shared file (flock), one daemon per job (pidfile + lock).
- Pause (`state/PAUSE_MATRIX`) and disk (<5 GB) guards on every launch path.
- Disk-first evidence; the hub feed is deduplicated.
- **Everything in the bucket:** no scope hard caps and no data-possession cap. Customer-facing and shared interfaces are testable; real user data is touched only with minimum proof (one record plus a count, redacted), never bulk-extracted. Availability limits (1 rps, no DoS, no destructive writes, no auth brute force) stay.
- **Scope is not a cap:** every asset associated with the target is in scope (wildcards, aliases, subsidiaries, acquisitions, parents, target-owned ASNs/IPs). An out-of-scope label is a scope-expansion trigger, never a close reason. Shared infrastructure of an unrelated third party needs that party's authorization and stays an authorization-blocked lead, never a dead one.
- Discovery first: step 0 of every campaign is knowing the target. `recon_matrix.py` orders `scope-policy`, `osint-footprint`, `asset-harvest`, `host-coverage`, `historical-sweep`, `url-js-harvest`, `url-normalization`, `js-endpoint-mining`, `js-deobfuscation` before any other recon skill (`DISCOVERY_FIRST`, `reorder` command).
- `estate_map.py --campaign <dir>` builds `state/estate.json` (companies/brands, domains, wildcard status, IPs, ASNs, apps, gap list) from the scope contract and the corpus. Offline by default; `--online` adds bounded whois/ASN lookups. Run it first, then the matrix.

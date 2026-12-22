# Zenguard recon layer — integrated into AIYZEN

## 2026-12-22 update (current)

- **Canonical store is this clone:** `~/.aiyzen/zenguard`. The duplicate `~/.aiyzen/automations/recon-loop` was archived under `~/.aiyzen/.stale/`.
- **Engine CLI:** `aiyzen recon` (wrapper `~/.aiyzen/scripts/recon_loop.py`): `install`, `init`, `status`, `probe`, `run --minutes N`, `stop`, `green`.
- **Matrix shape is locked:** 42 skills x 5 primary slots = **210 cells**; the 23-lane fallback order fills a failed slot. The old "798 cells" line below is superseded.
- **Local patches** to the loop are documented in `PATCHES.md` (free-lane detection, 503 as limited, legacy migration, orphan worker reaping, 5 primary slots, fallback order storage, live-probed model order).
- **`/home/arslan/kraken`:** loop installed, legacy 280-cell matrix migrated (106 done imported), 210-cell matrix, cron installed (15 markers) and **paused** with `state/PAUSE_TESTING` + `state/PAUSE_MATRIX`.
- **Green gate:** only `vault_graph` is red (pre-existing dangle/orphan drift in the campaign vault). All other checks pass.
- **Cron is installed but paused.** Remove the two PAUSE files to let the governor start the matrix.

---

## 2026-12-21 (initial integration)

Global pieces (available to every campaign/project):

- `~/.aiyzen/zenguard/` — the full Zenguard recon layer store (automations, contract, skills, opencode template).
- Skills: the 42 recon skills live in `~/.aiyzen/skills/` and `~/arsenal-skills/skills/`, and are
  symlinked in `~/.config/opencode/skills/` (OpenCode harness).
- Categories: `build_categories.py` (both roots) now classifies all 42 recon skills under
  `recon` (the 8 new: cloud-recon, code-leak-recon, content-discovery, estate-discovery,
  graphql-ws-grpc-recon, js-bundle-diffing, takeover-recon, tech-cve-triage).
  `categories.json` in both roots has recon=42; harmonize --check OK (skills=206).
- Campaign installer: `~/.aiyzen/scripts/zenguard_install_campaign.sh` (also copied to
  `~/arsenal-skills/scripts/`).

Use on any campaign (idempotent):

```bash
~/.aiyzen/scripts/zenguard_install_campaign.sh /path/to/campaign --target <name> [--init] [--cron]
```

It copies `automations/loop` + `lib` + `resume` into `<campaign>/01_working/`,
copies `state/skill_contract.json`, writes `01_working/loop/campaign.env`,
registers the campaign base in `~/.aiyzen/config.json`, and with `--init`
builds `state/recon_matrix.json` (42 skills x free models = 798 cells).

Applied to `/home/arslan/taps_im` (--target taps_im --init):
- loop in `01_working/loop/` (54 files), `campaign.env`, `state/skill_contract.json`,
  `state/recon_matrix.json` (42 x 19 = 798 cells),
- `state/scope.json` and `state/scope.md` symlinked to `02_scope/` (campaign used 02_scope layout),
- config.json bases: `taps_im = /home/arslan`.

Verify:
```bash
cd /home/arslan/taps_im
export AIYZEN_CAMPAIGN=$PWD AIYZEN_TARGET=taps_im AIYZEN_BASE=/home/arslan AIYZEN_HOME=/home/arslan/.aiyzen
python3 01_working/loop/recon_graph.py --check     # skills=42 edges=188 orphans=0 dead_ends=0 order_violations=0
python3 01_working/loop/recon_matrix.py status      # 0/798 cells terminal (not started)
python3 01_working/loop/model_rotation.py plan
```

Notes:
- Cron NOT installed yet (cron lines exist in `01_working/resume/campaign.cron`; install with `--cron`).
  No PAUSE files present; adding cron may start unattended recon runs.
- Start the matrix: `cd <campaign> && python3 01_working/loop/recon_matrix.py run` (probe models first:
  `python3 01_working/loop/model_rotation.py probe --workers 2`).
- Per-campaign loop copy: `01_working/loop/` in each campaign; the canonical source stays in
  `~/.aiyzen/zenguard/automations/loop/` (updates: replace by re-running the installer).

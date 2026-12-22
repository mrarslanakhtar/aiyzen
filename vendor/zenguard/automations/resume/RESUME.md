# RESUME - taps_im campaign (session: "Aiyzen recon loop for example.com")

Read this first on a new machine. It carries the state, the automations and the open work.

## What this campaign is

Bug bounty recon on the example-messenger estate (example.com and proven affiliates). The operator directive is that anything owned, operated, affiliated with or connected to example-messenger is in scope. The strict program list matters only for submission claims. Program: https://example.com/security/bug-bounty.

## Where things are

| Thing | Path |
|---|---|
| Campaign root | `$HOME/work/taps_im` (repo root) |
| Scope contract | `state/scope.json` (48 entries), human copy `scope.md` |
| Vault | `03_vaults/taps_im_obsidian_vault` (Brain DB inside `Brain/`) |
| Engine state | `08_state/state/` (reachable as `state/` through a relative symlink) |
| Engine stores | `04_engine/{audit,deob,disclosure,evidence,findings,identity,mine,osint,recon,urls}` (root aliases are relative symlinks) |
| Loop scripts | `01_working/loop/` |
| Plans and doctrine | `00_memory/` |

## Current state

- Recon matrix: `state/recon_matrix.json`, 595 cells (35 skills x 17 free lanes). Held by `state/PAUSE_MATRIX` while the automation assessment runs; resumes only on green plus agent approval (`state/RESUME_APPROVED`).
- Findings: `state/findings.jsonl` (4: ign-001 high Ignition precondition, modstatus-001, phpinfo-001, cfbypass-001), each with proof and a hard-gate escalation row in `state/escalations.jsonl`.
- Leads: `state/leads.jsonl` (2355+), brain views in the vault `Brain/`.
- SubQ council: `state/subq/decisions.jsonl` and `latest_tick.txt`.

## Automations built (all in 01_working/loop unless noted)

| Script | Job |
|---|---|
| `model_rotation.py` | free-only model allowlist (`TOP_FREE`), probe, rotation, caps, cooldowns |
| `recon_matrix.py` | skill x model matrix, resumable, flock, LAND/rc/reason, live pool pick |
| `run_skill.sh`/`run_skill.sh` | one skill headless with rotation and matrix marks |
| `auto.sh` | category batch orchestrator (legacy path, matrix guard) |
| `feed_daemon.py` | deduplicated auto-feed after landings, self-reload on code change |
| `process_guard.py` | reaps dangling processes (certutil, caido electron, ollama runner, duplicate daemons) |
| `recon_governor.sh` | cron ensure/resume, pause + disk guard, detached probe |
| `handover_artex.sh` | ARTEX handover bundle (dry run, never dispatches by itself) |
| `~/.local/bin/ensure_services.sh` | keeps SilverBullet 3000, browse relay 19988, Caido 8081 up |
| `~/.local/bin/rotate_logs.sh` | log rotation |

Campaign cron lines: `01_working/resume/campaign.cron`.

## Resume on a new machine

1. `bash 01_working/resume/bootstrap_new_machine.sh` (checks prerequisites, registers the vault, rebuilds the Brain, optionally installs cron, verifies).
2. Re-probe the model pool, because lane availability differs per machine: `python3 01_working/loop/model_rotation.py probe --workers 2`.
3. Read `state/subq/latest_tick.txt` for the council's last view.
4. When the automation is green and the agent approves (`state/RESUME_APPROVED`), remove `state/PAUSE_MATRIX` and pick a mode (`echo detached > state/recon_matrix.mode` for fully human-less, or `tui` to drive subagents in the session).
5. Verify: `python3 ~/.aiyzen/scripts/ready.py`, `loop_monitor.py --target taps_im`, `vault_graph.py --vault 03_vaults/taps_im_obsidian_vault --check`, `recon_matrix.py status`.

## Open work and gates

- Matrix: 591 cells pending, held by `PAUSE_MATRIX` until green + approval.
- Newgine BOLA and `return_to` tests: need two dedicated test accounts and written cross-account permission.
- Ignition execution proof: needs operator approval and scope confirmation.
- Federation audience binding: needs a second-audience test token.
- Consent lanes (`beam-contributor`, `iceman-contributor-free`): consent is on, fallback chain excludes them by default (`AIYZEN_CONSENT_LANES=1`).
- Raw evidence is committed in this private repo. Do not make the repo public.

## Rules that must not drift

- Free models only, from the `TOP_FREE` allowlist. Never a paid lane for subagents.
- Max 5 subagents in parallel, 2 per model, 2 skills per worker.
- RECON ONLY unless a hunt is explicitly launched. 1 request/second per host.
- The agent drafts, the operator files. Never submit anything.
- Data handling: every interface is testable, including customer-facing ones. Real user data: one record plus a count, redacted, never bulk-extracted (operator rule; the old customer-tenant cap was removed).

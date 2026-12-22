# Local patches vs upstream Zenguard

Upstream: `mnadeem2074/zenguard-engine` (MIT, AIYZEN notices kept).
Vendored at `~/.aiyzen/zenguard/automations/loop/`.

## loop/model_rotation.py

1. `free_lane()` now decides from an explicit zero-cost entry, a `-free`/`:free`
   id, the SubQ provider, or the OpenCode Go subscription group. It no longer
   infers "free" from a provider's marketing or a bare model name.
   `opencode/big-pickle` is an explicit zero-cost entry because its id has no
   `-free`.
2. `TOP_FREE` is replaced with lanes live-verified on this machine
   (2026-12-21): SubQ, OpenCode Go free, OpenCode free chat, CrowLLM
   uncensored. Unverified or dead lanes are not probed.
3. Probe classification: 5xx, overloaded, unavailable and timeout are
   `limited` (transient), not `dead`. Only 404, auth rejection and an explicit
   refusal to serve are `dead`.

## loop/recon_matrix.py

4. `init` migrates the legacy `recon_rotate.py` matrix
   (`target/skills/models/done`) into the new `matrix` format before any
   pruning. Completed cells are preserved; rows for models outside the new
   allowlist are archived to `state/recon_matrix_history.jsonl`.

## loop/process_guard.py

5. New rule `orphan-matrix-worker`: an `opencode run ... matrix ...` process
   whose parent is gone (`ppid=1`) and is older than 10 minutes is killed by
   process group. Previously matrix workers were explicitly exempt, so they
   survived a killed runner and kept sending requests.

## harness/auto-fallback.ts

6. The retry hook honours `AIYZEN_NO_FALLBACK=1` and
   `OPENCODE_NO_FALLBACK=1`, so a model probe sees the real model answer
   instead of a fallback model's answer.

## scripts/recon_loop.py (engine wrapper)

7. New engine-level CLI, exposed as `aiyzen recon`: `install`, `init`,
   `status`, `probe`, `run --minutes`, `stop`, `green`.
   `run --minutes` bounds a run AND stops every worker it started, which a
   plain `timeout` cannot do.

## Model order (2026-12-22)

8. `TOP_FREE` now follows the operator order file
   `working-models-2026-12-21.md`, filtered by a live probe:
   - 22 working lanes kept in the file's order
   - 1 limited lane (`crowllm/glm-5.3-flash:free`, timeout) kept last
   - 2 dead lanes removed (`tokenrouter/deepseek/deepseek-v4.1-flash-1214-free`,
     `crowllm/particle-1-uncensored:free`)
   - 1 paid id excluded (`openrouter/deepseek/deepseek-v4.1-flash-1017`, no `:free`)
   - 1 router alias excluded (`openrouter/openrouter/free`, not free by the rule)
9. `recon_matrix.py init` stores `d["fallback"] = TOP_FREE`, so a cell can
   run on the next live lane without changing its identity.

## Fallback launching (2026-12-22)

10. Pending cells were collected only for models in the live pool
    (`if m not in live: continue`), so a dead lane's cells never launched even
    when a fallback lane was idle, and the runner sat in "WAIT: no live model".
    Now every pending cell is collected; at launch `_run_model()` decides the
    lane (own or next live fallback) and records `ran_on`, keeping the cell
    identity unchanged.
11. The per-model cap (`PER_MODEL`) now applies to the model that actually runs
    (`_rm`), and `running_children()` counts it too, so a fallback cannot stack
    past its cap.
12. `_run_model()` now picks the LEAST-LOADED live fallback (ties keep the
    rotation order) instead of always the first live one. Before, every cell
    whose own lane was down resolved to the same lane, hit its per-model cap
    and left 3 of the 5 parallel slots idle while many models were live. The
    primary columns and the fallback order still share one rotation list by
    design; only the selection is now load-aware.

## Supervisor: self-managing failed cells (2026-12-22)

13. A failed cell used to stay failed forever unless its reason matched the
    TRANSIENT list, so the operator had to reset cells by hand. The supervisor
    now retries any failed cell while a lane (own or fallback) can actually run
    it, still bounded by MAX_RETRY per cell. Auth/scope stops (`HARD_STOP`: 401,
    403, forbidden, unauthorized, scope violation, prohibited, destructive
    testing) are never retried. A cell whose lane is gone is parked as
    "lane unavailable: ..." and reopens by itself (section 1b now checks the
    effective run lane, not only the cell's own model) when a lane returns.

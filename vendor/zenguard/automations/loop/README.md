# Subagent launch and model rotation

This folder is the local implementation of the AIYZEN model rules for subagent launches.

## Rules it enforces

| Rule | Value |
|---|---|
| Workers in parallel | 5 |
| Workers per model | 2 |
| Skills per worker | 2 |
| Model choice | free-first, then the task lane |
| Diversity | round-robin, so a model is not asked twice while another working model is idle |
| Failure | rotate to the next working model, never loop on a dead one |

Lanes: `general`, `long` (4M-context work), `aggressive` (offensive pushes), `decision` (never used for subagents).

## Free allowlist rule (hard, no count cap)

Only lanes on the ranked free allowlist may ever be dispatched. The list is `TOP_FREE` in `model_rotation.py` and `model_rotation.py top` prints it with live status. It mixes providers (SubQ, OpenCode Go, TokenRouter, OpenCode) and grows as new free lanes are verified; there is no fixed number. A model that is not on the list is refused by `next`, `batch`, the probe (unless overridden for diagnostics) and by `run_skill.sh` before it launches. Paid models are never used. If a lane is down, the rotation skips it and uses the next free lane; the list changes only by editing the rule.

## Working pool

`model_pool.json` (in the campaign `state/`) holds one row per model: status `working`, `limited`, `dead` or `untested`, latency, last probe, lane, free flag, successes and failures.

The pool starts from a shortlist taken from `opencode models` on this machine and is refreshed by a real probe call, never by a pricing page:

```bash
python3 01_working/loop/model_rotation.py probe --workers 2
python3 01_working/loop/model_rotation.py pool
```

## Using it

```bash
# one model for one skill
python3 01_working/loop/model_rotation.py next --lane general --batch round3

# a full batch of 5 workers, 2 skills each
python3 01_working/loop/model_rotation.py batch --size 5 --skills-per 2 \
  --skills asset-harvest,historical-sweep,osint-footprint,host-coverage

# what the pool looks like per lane
python3 01_working/loop/model_rotation.py plan

# reset the per-model counters of a batch
python3 01_working/loop/model_rotation.py reset --batch round3
```

`run_skill.sh <skill> auto <round>` asks the rotation for a model, runs the skill headless, and on a rate limit or error rotates to the next working model (three attempts max). `auto.sh` passes `auto` for every worker.

## Notes

- The pool is per campaign: it lives in this campaign's state, never a shared file.
- A probe is one cheap completion ("Reply with exactly: OK"); a model is `working` only after it answers.
- The caps are applied by this script and by `auto.sh`, because the harness `subagent` tool itself does not enforce them.
- A model the operator removes is marked `removed` in the pool and dropped from the shortlist. It is never probed or launched again. `ollama/qwen2.5:14b` was removed on 2026-12-17 (operator deleted it; the PC was overloaded).

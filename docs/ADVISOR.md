# Advisor

ONE advisor, operator-invoked only. It is a one-shot round, never a daemon: it studies a
project, writes the round files and exits. It is global - it works for any task/project,
not only AIYZEN campaigns.

## Command

```bash
aiyzen advisor --project <dir>            # the global entry point
python3 scripts/subq_advisor.py --project <dir>   # same runner, from a checkout
aiyzen advisor --project <dir> --no-model # deterministic inventory only
aiyzen advisor --project <dir> --model <id> --timeout 900
```

Launch it **only when the operator asks** ("launch advisor", "advisor launch", "run advisor").
It never runs in the background, never auto-starts for a project and leaves no process
behind. The rule is global (RULES.md section 25 / AGENTS.md) and applies to every task.

## What it does

`scripts/subq_advisor.py`:

1. Walks the project directory (bounded: 4000 files / 25 MB, skips `.git`, `node_modules`,
   caches) and parses the campaign state it finds: `scope.json`, `leads.jsonl`,
   `lead_status.jsonl`, `findings.jsonl`, `escalations.jsonl`, `chains.jsonl`,
   `lead_graph.json`, the vault, brain notes, test reports.
2. Builds the deterministic skeleton: targets (exhausted / needs_more, with applicable
   skills), leads (origin, status, potential target, chainable findings, expand-via skills,
   actionable, next action, evidence refs), counts and the eight questions.
3. Asks the model once - tool-enabled so it can read the task directory deeply - to refine
   and extend that skeleton. A failed or timed-out model call never loses the round: the
   deterministic inventory is written with `model_status` naming the failure.
4. Writes both files atomically and exits.

## Output

In the project/task directory root, auto-incrementing (`kraken` project shown):

```
kraken_SUBQ_ADVISOR_ROUND_1.md      human readable: tables, every lead + mapping, connections, next actions
kraken_SUBQ_ADVISOR_ROUND_1.json    canonical machine-readable round
```

Round numbering scans existing `<PROJECT>_SUBQ_ADVISOR_ROUND_*.md|.json` files
case-insensitively and takes max+1. The `.json` is the canonical copy; the `.md` renders it.

JSON keys: `round`, `project`, `generated_at`, `targets` (`target`, `state`
`exhausted|needs_more`, `skills`), `leads` (`id`, `origin`, `status`,
`potential_target`, `chain_with_findings`, `expand_via`, `skills`, `actionable`,
`next_action`, `evidence_refs`), `counts`, `questions_answers` (the eight questions),
`actionable_leads`, `model_status`, `model`.

The eight questions: fully exhausted targets with skills; targets needing more work with
skills; lead count and status per lead; lead origins; what each lead points to; which
lead chains with which findings; how to chain and expand; and what the vault/graph nodes
say about the connections.

## After a round (main agent)

Consume the `.json` `actionable_leads` and run the engine automations on them: the mapped
skill against the lead's potential target, `escalation_log.py` for every premise tried,
`chain-hunt` for the leads that list `chain_with_findings`, then re-test. The advisor only
advises; the main agent executes.

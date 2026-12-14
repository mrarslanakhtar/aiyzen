# Advisor

ONE advisor, operator-invoked only. It is a one-shot round, never a daemon: it studies one
project, writes one JSON round and exits. It is global - it works for any task/project, not
only AIYZEN campaigns - but a single launch is strictly scoped to the one project given.

## Command

```bash
aiyzen advisor --project <dir>                      # global entry point
python3 scripts/subq_advisor.py --project <dir>     # same runner from a checkout
aiyzen advisor --project <dir> --timeout 900
```

Launch it **only when the operator asks** ("launch advisor", "advisor launch", "run advisor").
It never runs in the background, never auto-starts for a project, and leaves no process behind.
The rule is global (RULES.md section 25 / AGENTS.md) and applies to every task.

## Isolation (structural)

- Every read is jailed to the project: `inside()` resolves the real path and refuses anything
  outside; symlinked files that escape the project are skipped; the walk never follows links out.
- The model runs as the `subq-advisor` agent, which has every filesystem/tool permission denied
  (`read`, `grep`, `glob`, `list`, `bash`, `edit`, `write`, `patch`, `webfetch`, `task`, ...).
  It sees only the bounded, project-only context the runner collects inline.
- Round numbering scans only that project directory; the output path is re-validated to be inside
  the project before writing. There is no merge or global mode: one launch, one project.

## Model and session header

- The model is forced: `opencode-go/subq-savant-1.4-free`. `--model` is accepted only for that
  exact id; anything else is refused. The `auto-fallback` plugin is disabled for the run
  (`AIYZEN_NO_FALLBACK=1`) so no silent model switch can happen.
- The OpenCode Go endpoint sometimes needs `x-opencode-session`. Every attempt gets a unique
  session id (`ses_advisor<uuid>`), sent as provider headers through
  `OPENCODE_CONFIG_CONTENT` (`provider.opencode-go.options.headers`) and as the CLI
  `--session`. The runner verifies the merged header with `opencode debug config --standalone`
  before calling the model, exports the session with `opencode session export` afterwards and
  checks the recorded model. On any failure (rejection, wrong model, empty reply) it retries
  once with a fresh session and then fails loudly - no round file is written.

## What it does

1. Walks the project (bounded: 4000 files / 25 MB, skips `.git`, `node_modules`, caches) and
   parses the state it finds: `scope.json`, `leads.jsonl`, `lead_status.jsonl`,
   `findings.jsonl`, `escalations.jsonl`, `chains.jsonl`, `lead_graph.json`, the vault, brain
   notes, test reports.
2. Builds the deterministic skeleton: targets (exhausted / needs_more with applicable skills),
   leads (origin, status, potential target, chainable findings, expand-via skills, actionable,
   next action, evidence refs), counts and the eight questions.
3. Asks the forced model once, with bounded file contents from the project inlined, to refine
   and extend the skeleton. Prior advisor rounds are excluded from the context.
4. Merges, recomputes the canonical counts and `actionable_leads`, then writes the round
   atomically and exits.

## Output

In the project directory root, auto-incrementing, JSON only:

```
kraken_SUBQ_ADVISOR_ROUND_1.json
kraken_SUBQ_ADVISOR_ROUND_2.json
```

Round numbering scans existing `<PROJECT>_SUBQ_ADVISOR_ROUND_*.json` (and legacy `.md`)
case-insensitively and takes max+1. Top-level keys: `round`, `project` (absolute path),
`project_name`, `task_id`, `generated_at`, `targets`, `leads`, `counts`,
`questions_answers`, `actionable_leads`, `model`, `model_provider`, `model_enforced`,
`model_verified`, `session`, `session_header`, `tokens`, `attempts`.

The eight questions: fully exhausted targets with skills; targets needing more work with
skills; lead count and status per lead; lead origins; what each lead points to; which lead
chains with which findings; how to chain and expand; what the vault/graph nodes say about
the connections.

## After a round (main agent)

Consume the `actionable_leads` and run the engine automations on them: the mapped skill
against the lead's potential target, `escalation_log.py` for every premise tried, `chain-hunt`
for the leads that list `chain_with_findings`, then re-test. The advisor only advises; the
main agent executes.

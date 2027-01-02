# Humanization pass: deterministic scan, manual rewrite, cold read

Every outgoing base report runs this three-step pass before packaging. It is the
authoring-side companion to `hostile-gate-runner` and `hostile-gate-judge`.

## Step 1 - Deterministic scan (machine)

Run from the AIYZEN repository root (or `$AIYZEN_ROOT`):

```bash
R=10_reports/<bundle>/<slug>_p<sev>.md
python3 skills/report-director/scripts/report_semantic_scan.py --report "$R" --json
python3 skills/report-director/scripts/base_template_check.py --report "$R"
python3 scripts/report_pack.py lint --report "$R" --platform bugcrowd --package "$(dirname "$R")"
python3 scripts/report_pack.py lint --report "$R" --platform hackerone --package "$(dirname "$R")"
python3 scripts/hostile_gate.py --report "$R" --package "$(dirname "$R")"
```

Hard failures (semantic scan `hard` > 0, base template errors, hostile gate P0/P1) must be zero.
The semantic scan now counts **AI-work signals** in `hard`:
bold-lead openers, repeated `verbatim`, meta disclaimers (`not a condition for disclosure`,
`not a hypothetical exposure`, `included here`, `these pages`), hedged intent inference
(`consistent with an intended`), `reproducible from the commands`, `harness` (for example
`reproducible local harness`, `harness files`, `embedded harness`) and `expected observation`.

## Step 2 - Manual rewrite (human)

Fix every flagged line BY HAND. Never run an automated rewriter or "humanizer" on the report:
Kraken's policy makes automated / AI-generated reports ineligible, and an automated rewrite can
change exact evidence, numbers, request/response bodies or placeholders.

Rewrite rules:
- Replace bold-lead paragraph openers with plain prose or a `###` subheading.
- Replace `verbatim` labels or drop them where the quote is already printed.
- Delete meta disclaimers and self-assurance lines; state the fact instead.
- Rewrite hedged intent inference (`consistent with an intended ...`) as the observed fact.
- Keep every number, URL, status code, request, response and quoted policy line exactly as captured.
- Do not introduce hedge words, em dashes, arrows, emojis, first-person singular, internal references.
- Re-run Step 1 after every edit.

## Step 3 - Cold read (fresh-context reader)

Give the report to a reader with no context: a fresh subagent, another model, or the formal
`hostile-gate-judge`. Only the report and the bundle exist. Ask:

- Is the claim understandable without the chat?
- Is it in scope?
- Is it adequately evidenced (exact request, response, status, control)?
- Is it overstated or understated?
- Does the TLDR reflect the actual findings (no understatement, no overstatement)?
- What is the single weakest sentence?

Output: `COLD_READER_VERDICT` plus the weakest sentence and the fix. Fix the weakest sentence in
the report by hand, then re-run Step 1 and the cold read until the weakest sentence is no longer a
defect.

Machine check for the cold-read verdict: the `hostile-gate-judge` machine contract
(`audit/hostile-<finding>.json`) must have `accept_valid: true` and `reproduce: "yes"` before the
bundle is promoted.

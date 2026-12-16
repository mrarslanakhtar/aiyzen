# Trimming the base report into the Bugcrowd description

This skill does not author the report. It takes the full/base report produced by
`report-director` (unlimited length) and derives the one file Bugcrowd accepts:
the description paste body.

| File | Owner | Length |
|---|---|---|
| Base report (`<slug>_p<sev>.md`) | `report-director` | No limit |
| Bugcrowd description (`bugcrowd_description_<slug>_p<sev>.md`) | this skill | target 24,100 to 24,500 characters; hard max 25,000 |

## Keep the core spine, add what the finding needs

The report-04 spine is the base: Summary, The target, Steps to Reproduce, Impact, Remediation, with an optional Bounty request. It is a floor, not a cage. Add sections the finding earns, for example a Timeline for a multi-day chain, a Chained impact section when two bugs combine, a Regulatory section for a data-protection duty, or a Detection subsection when the detection story is part of the impact. Keep the Summary and Impact backbone first; put the optional Bounty request last if you use it.

Do not add a section to look thorough. Add it only when it carries a number, a proof or a consequence the core sections cannot hold.

## Never cut

- The C-level Summary paragraph. It is the verdict.
- The Impact backbone: what the attacker gets, what was exposed, the worst case, severity.
- The end-to-end proof: the chain from the first primitive to the final payoff, with the numbers.
- The negative control that isolates the mechanism.
- The remediation that names the exact fix.
- The Bounty request, if present, with its severity, sensitivity, proof, regulation and standards bullets. It is optional.

## Compress

- Long command blocks: keep the command that proves the step, drop repeated flags and output that another step already shows.
- Per-step prose: keep the observation, the relevance and the one consequence. Two sentences, not six.
- Evidence tables: keep the rows that carry a number; drop the descriptive rows.
- The target section: one paragraph plus one table. Do not restate the architecture twice.
- Step count: merge steps that share one proof into one step, as long as the chain stays complete.

## Drop

- Full logs and raw output dumps. Keep the line that matters.
- Repeated screenshots of the same state.
- Any "what is not claimed", duplicate differentiation, or OOS rebuttal. Those belong in the engine ledger and the README filing notes and are forbidden in the body.
- Internal IDs, ticket numbers, author names, and tool chatter.
- Explanation of how the report was produced, or what the reader is about to read.

## Screenshots: optional, not a slot

Do not add an empty figure to every step. A screenshot earns its place only when it proves something text cannot: a rendered page, a UI state, a terminal output that is hard to read as a code block, or a timing result. When you add one, capture it at the moment of proof, label what it shows and the input that produced it, and redact cookies, tokens and other users' PII. Otherwise a code block or a sentence is stronger and costs fewer characters. The full report carries the screenshot set; the description carries only the one or two that carry weight.

## Measure and lint

```bash
python3 -c "import sys; print(len(open(sys.argv[1]).read()))" "$DESCRIPTION"
python3 scripts/check_description.py "$DESCRIPTION" --package "$BUNDLE"
```

Target 24,100 to 24,500 characters as a cautionary band. The Bugcrowd form's HARD LIMIT is
25,000 characters, and the lint errors only above 25,000. Outside the band the linter prints a
FLAG for the operator, not a warning for the writer: the agent adjusts only on an explicit
operator directive, otherwise the file is left as is. Never pad with filler to reach the band.
CVSS belongs to the full/base report only; the paste carries VRT and the P-level, never a CVSS
score or vector. The full report keeps the detail that was cut; the description is the paste.

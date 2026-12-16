# Bugcrowd Report Template

A portable report-writing skill for Bugcrowd submissions. VRT-first classification, P1–P5 severity, evidence discipline, humanization, OOS and duplicate rebuttals, and a linter.

Community project. Not affiliated with Bugcrowd.

---

## Why this exists

Most Bugcrowd reports fail for predictable reasons:

- the VRT category is wrong or too broad;
- the P-level is inflated, or the VRT default underrates a real impact;
- the target is wrong;
- the impact is asserted, not shown;
- the reproduction depends on the author's machine;
- the report is closed as OOS or duplicate because it did not address the obvious clause.

This skill turns those into gates. It is designed to be forked, adapted, and shared.

---

## Quick start

```bash
git clone https://github.com/<your-org>/bugcrowd-report-template.git
cd bugcrowd-report-template
./install.sh
```

`install.sh` copies the skill into the Agent Skills directories it finds:

- `~/.agents/skills`
- `~/.claude/skills`
- `~/.codex/skills`
- `${XDG_CONFIG_HOME:-~/.config}/opencode/skills`
- `~/.hermes/skills` (if Hermes is present)
- `~/.gemini/config/skills` (if Gemini is present)

Use `--link` to symlink instead of copy; `git pull` then updates every harness. Use `--dest DIR` for a custom skills directory.

No personal paths are hardcoded. The skill works on Linux, macOS, and WSL.

---

## Harness compatibility

| Harness | Skill directory | Covered by installer |
|---|---|---|
| Claude Code | `~/.claude/skills` | Yes |
| Codex | `~/.codex/skills` and `~/.agents/skills` | Yes |
| OpenCode | `${XDG_CONFIG_HOME:-~/.config}/opencode/skills` and `~/.agents/skills` | Yes |
| Hermes | `~/.hermes/skills` | Yes, if present |
| Gemini CLI | `~/.gemini/config/skills` | Yes, if present |
| OMP | Reads the shared `.agents` and `.claude` pack roots | Yes |
| Cursor / OpenClaw | Reads `~/.agents/skills` | Yes |

The skill is a directory with `SKILL.md` at its root, so any Agent Skills-compatible harness can load it.

---

## Usage

Load the skill by name:

```text
skill: bugcrowd-report
```

Or run the linter directly:

```bash
python3 scripts/check_report.py 10_reports/03_tenant-idor-invoices_p2/tenant-idor-invoices_p2.md --package 10_reports/03_tenant-idor-invoices_p2 --tier full
```

Workflow:

1. Read `SKILL.md`.
2. Choose the VRT category with `references/vrt-and-severity.md`.
3. Pick a class in `references/vuln-classes.md`.
4. Draft from `templates/full-report.md` or `templates/quick-report.md`.
5. Run the linter.
6. Fix errors; justify warnings.
7. Hand off to the operator. The agent never files.

---

## What is inside

| Path | Purpose |
|---|---|
| `SKILL.md` | Protocol, phases, non-negotiables, gates |
| `references/spine.md` | Section-by-section rules and Bugcrowd field mapping |
| `references/vrt-and-severity.md` | VRT selection, P1–P5, CVSS, severity rationale |
| `references/evidence-and-repro.md` | Proof levels, determinism, clean sandbox, attachments |
| `references/voice-and-ai-triage.md` | Humanization and AI-triage resistance |
| `references/duplicate-and-oos.md` | Duplicate taxonomy, OOS rebuttals, severity downgrade counters |
| `references/submission-fields.md` | Bugcrowd form fields and checklist |
| `references/vuln-classes.md` | VRT examples, proof bars, P-level anchors per class |
| `templates/full-report.md` | Full-tier skeleton |
| `templates/quick-report.md` | Quick-tier skeleton |
| `templates/metadata-block.md` | Target / VRT / Severity block |
| `examples/worked-p2.md` | Anonymized full report, lints clean |
| `scripts/check_report.py` | Structural, VRT, evidence, tone, and CVSS lint |
| `install.sh` | Portable harness installer |

---

## Design principles

- **VRT first.** The category is chosen deliberately; the P-level is argued against the default.
- **Three-part backbone:** Summary and Impact open with 2 to 4 lines of C-level impact, then a technical paragraph, then bullets or subheadings.
- **Plain prose:** no em dashes, arrows, emoji, section signs, or decorative symbols in reports.
- **Tiered.** Quick for clear P4/P5; full for P1–P3 or contested findings.
- **One root cause.** Two mechanisms means two reports.
- **Evidence ledger.** Every impact is executed or labeled inferred.
- **Self-contained steps.** No package references inside the reproduction.
- **Say what you do not claim.** Limitations are credibility.
- **Pre-empt OOS and duplicates.** Name the clause and the nearest sibling.
- **Portable.** No personal paths, no engagement IDs, no dependencies beyond Python 3.

---

## Linter

The linter checks:

- title length, hedging, severity words, `>`;
- heading hierarchy and section separators;
- required Bugcrowd sections;
- `**Target:**`, `**VRT:**`, `**Severity:**` presence;
- VRT default vs P-level, and the severity rationale when they differ;
- CVSS 3.1 vector/score consistency;
- step self-containment and `Proves:` length;
- unresolved backticked paths;
- banned vocabulary, placeholders, internal IDs, table integrity;
- summary length, weak impact language, sentence/paragraph caps.

Exit code 1 on errors. Warnings are advisory unless `--strict`.

---

## Publishing to GitHub

This directory is already the repo root. To publish it:

```bash
cd bugcrowd-report
git init
git add .
git commit -m "Initial commit: Bugcrowd report template skill"
gh repo create bugcrowd-report-template --public --source=. --remote=origin --push
```

Or create the repository in the GitHub UI and follow its push instructions. Colleagues can then:

```bash
git clone https://github.com/<your-org>/bugcrowd-report-template.git
cd bugcrowd-report-template
./install.sh
```

Keep the repository root identical to the skill directory so `SKILL.md` stays at the top level.

---

## Adapting it

- Change the VRT table in `references/vrt-and-severity.md` as the taxonomy evolves.
- Add a class to `references/vuln-classes.md`.
- Add your program-specific OOS clauses to `references/duplicate-and-oos.md`.
- Keep the spine stable; change the modules.

Pull requests welcome. Keep the skill portable: no personal paths, no engagement-specific identifiers.

---

## License

MIT. See `LICENSE`.

## Description template

The canonical Bugcrowd description template is `templates/bugcrowd-description.md`, with `templates/trimming-guide.md`. The skill must read that file before writing and follow its spine, while allowing the situational additions the template explicitly permits. The operator-authored original and its provenance are kept at `references/bugcrowd-description-template-original.md` and `references/bugcrowd-description-template-source.md`. It derives the paste body from the base report and is linted by `scripts/check_description.py`. LENGTH: the Bugcrowd form hard limit is 25,000 characters; the working band is 24,100 to 24,500 as a cautionary buffer for manual pre-filing edits. Outside 24,100 to 24,500 the linter raises a FLAG for the operator only, and the agent adjusts only on an operator directive. Above 25,000 is an error. CVSS belongs to the full/base report only, never to the Bugcrowd copy.

This replaces the separate `bugcrowd_report_template` skill. That skill is now a pointer to this one; the template files live here, under the skill that owns the whole Bugcrowd workflow.

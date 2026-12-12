# HackerOne Report Template

A portable report-writing skill for HackerOne submissions. One root cause per report, impact with numbers, package-only reproduction, conditional severity, and prose that reads like an engineer wrote it.

Community project. Not affiliated with HackerOne.

---

## Why this exists

Most HackerOne reports fail for predictable reasons:

- the root cause is vague, so the report reads as a duplicate;
- the impact is asserted, not shown;
- the reproduction depends on the author's machine;
- the severity is inflated, or a conditional path is hidden;
- the report reads like generated text.

This skill turns those into gates. It is designed to be forked, adapted, and shared.

---

## Quick start

```bash
git clone https://github.com/<your-org>/hackerone-report-template.git
cd hackerone-report-template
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
skill: hackerone-report
```

Or run the linter directly:

```bash
python3 scripts/check_report.py 10_reports/03_tenant-idor-invoices_p2/tenant-idor-invoices_p2.md --package 10_reports/03_tenant-idor-invoices_p2 --tier full
```

Workflow:

1. Read `SKILL.md`.
2. Pick the class module in `references/modules/`.
3. Draft from `templates/full-report.md` or `templates/quick-report.md`.
4. Run the linter.
5. Fix errors; justify warnings.
6. Hand off to the operator. The agent never files.

---

## What is inside

| Path | Purpose |
|---|---|
| `SKILL.md` | Protocol, phases, non-negotiables, gates |
| `references/spine.md` | Section-by-section rules |
| `references/title-and-severity.md` | Title formulas, CVSS per metric, conditional matrix |
| `references/evidence-and-repro.md` | Proof levels, determinism, clean sandbox |
| `references/voice-and-ai-triage.md` | Humanization and AI-triage resistance |
| `references/duplicate-and-falsify.md` | Root-cause diff, defender and cold-reader passes |
| `references/h1-fields.md` | Submission field mapping and checklist |
| `references/modules/*.md` | Vuln-class impact vocabulary and proof bars |
| `templates/*.md` | Full, quick, and metadata skeletons |
| `examples/worked-critical.md` | Anonymized full report, passes the linter |
| `scripts/check_report.py` | Structural, evidence, tone, and CVSS lint |
| `scripts/sync.sh` | Optional mirror helper |
| `install.sh` | Portable harness installer |

---

## Design rules

- **Tiered:** quick for clear Low/Medium, full for High/Critical or contested.
- **Three-part backbone:** Summary and Impact open with 2 to 4 lines of C-level impact, then a technical paragraph, then bullets or subheadings.
- **Plain prose:** no em dashes, arrows, emoji, section signs, or decorative symbols in reports.
- **One root cause:** two mechanisms means two reports.
- **Two scores when conditional:** the assumed path and the unconditional floor.
- **Self-contained PoC:** no references to package paths inside the proof.
- **Say what you do not claim:** limitations are credibility, not weakness.
- **Anchor lexicon:** unique nouns per finding, so the report is not merged with a sibling.
- **Portable:** no personal paths, no engagement IDs, no dependencies beyond Python 3.

---

## Linter

The linter checks:

- title length, hedging, severity words, `>`;
- heading hierarchy and section separators;
- required sections;
- unresolved backticked paths;
- PoC self-containment and `Proves:` length;
- banned vocabulary, placeholders, internal IDs, table integrity;
- summary length, weak impact language, sentence/paragraph caps;
- CVSS 3.1 vector/score consistency.

Exit code 1 on errors. Warnings are advisory unless `--strict`.

---

## Publishing to GitHub

This directory is already the repo root. To publish it:

```bash
cd hackerone-report
git init
git add .
git commit -m "Initial commit: HackerOne report template skill"
gh repo create hackerone-report-template --public --source=. --remote=origin --push
```

Or create the repository in the GitHub UI and follow its push instructions. Colleagues can then:

```bash
git clone https://github.com/<your-org>/hackerone-report-template.git
cd hackerone-report-template
./install.sh
```

Keep the repository root identical to the skill directory so `SKILL.md` stays at the top level.

---

## Adapting it

- Change the title and severity rules in `references/title-and-severity.md`.
- Add a class module in `references/modules/`.
- Keep the spine stable; change the modules.

Pull requests welcome. Keep the skill portable: no personal paths, no engagement-specific identifiers.

---

## License

MIT. See `LICENSE`.

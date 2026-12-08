# Maintenance notes

Internal notes for maintainers. The public guide is `README.md`; this file records the decisions that keep it stable.

## Versioning

Public files do not carry version numbers. Skills use frontmatter with name, description, author, license and platforms only. The validator does not require a version. The package archive is `aiyzen.tar.gz` without a version suffix. Release history lives in git, not in the files.

When a change affects users, update the README and the relevant skill. Do not add release numbers to headings or prose.

## Skill ownership

One job, one skill. When an imported skill duplicated an engine skill, the engine skill became the owner and the duplicate was removed.

| Removed | Owner |
|---|---|
| `bug-bounty` | `campaign-autopilot` plus `bb-local-toolkit` |
| `bb-methodology` | `campaign-autopilot` |
| `hunt-dispatch` | `campaign-autopilot` |
| `web2-recon` | `asset-harvest` plus `url-js-harvest` |
| `offensive-osint` | `osint-footprint` |
| `osint-methodology` | `osint-footprint` |
| `report-writing` | `report-director` plus the platform standards |
| `bugcrowd-reporting` | `bugcrowd-report` |
| `hunt-source-leak` | `info-disclosure` |
| `hunt-spa-api` | `js-endpoint-mining` |
| `hunt-misc` | the class skills |
| `round-audit` | `what-did-imiss` per-round mode |

The `EXCLUDE` set in `scripts/import_claude_bughunter.py` prevents a future import from restoring a removed skill. Add a name there before deleting a directory.

## Import process

```bash
git -C /path/to/Claude-BugHunter pull
python3 scripts/import_claude_bughunter.py --src /path/to/Claude-BugHunter
scripts/link.sh
scripts/opencode-commands.sh
python3 scripts/validate-skills.py
python3 scripts/check_public.py
```

Two importers exist:

- `scripts/import_claude_bughunter.py` for the main bundle;
- `scripts/import_recon_skills.py` for the selected chain, framework and stack classes from `uphiago/recon-skills`.

The main importer:

1. reads each upstream `SKILL.md`;
2. skips names in `EXCLUDE`;
3. preserves the body between `<!-- upstream-body:start -->` and `<!-- upstream-body:end -->`;
4. regenerates the category overlay;
5. writes provenance fields (`upstream`, `upstream_commit`, `arsenal`);
6. regenerates `docs/imported-skills.md`.

Do not hand-edit an imported `SKILL.md` body. Change the overlay template or the upstream source.

## Advisor and hostile gates

`deep_check.py` decides when an independent advisor pass is due. `advisor-consult` runs it as a subagent with a factual snapshot. The hostile gate is the `hostile-triager` orchestrator, backed by `sandbox-triager-mock-run` (isolated reproduction engine) and `hostile-triager-mock` (judgment persona). Both feed anchored defects back to the owning skill.

## Attack chains

`chain-hunt` owns compound-path reasoning. It writes `state/chains.jsonl` through `scripts/chain_log.py`, runs after validation in the campaign loop, and is audited by `round_audit.py` for orphan findings and unverified transitions.

## Validation

`scripts/validate-skills.py` checks:

- frontmatter name and description;
- required sections for engine skills;
- overlay and provenance markers for imported skills;
- referenced tools on `PATH`;
- `bash -n` on code blocks. Imported syntax issues are warnings because upstream examples sometimes use placeholders.

`scripts/hostile_gate.py` checks a report package before the hostile gate: sums, self-containment, required sections, request evidence, placeholders and unresolved paths.

`scripts/check_public.py` checks tracked text files for:

- private corpus paths and strings;
- literal passwords and token shapes;
- native-skill report links;
- unexpected email domains.

Both run in CI (`.github/workflows/validate.yml`).

## Public content

Native skills use placeholders for domains, emails, people and credentials. Imported skills keep public upstream references. The policy and review questions are in `PUBLIC_CONTENT.md`.

Before a release, run:

```bash
python3 scripts/check_public.py
python3 scripts/validate-skills.py
scripts/package.sh
```

## Packaging

`scripts/package.sh` builds `dist/aiyzen.tar.gz` plus a SHA256 file. The archive excludes `.git`, `dist`, `recon`, caches and bytecode.

## Adding an engine skill

1. Create `skills/<name>/SKILL.md` with frontmatter: name, description, author, license, platforms.
2. Add the anchors: MISSION, IRON RULES, DEPTH CONTRACT, OUTPUT and GATES or SEVERITY.
3. Keep one job for the skill; if it overlaps an existing owner, merge instead.
4. Add the skill to the README entry-point table only if it is a new top-level job.
5. Run the validator, public guard, link and command generation.

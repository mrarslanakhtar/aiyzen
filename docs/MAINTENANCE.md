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

`deep_check.py` decides when an independent advisor pass is due. `advisor-consult` runs it as a subagent with a factual snapshot. The hostile gate is the `hostile-gate-runner` orchestrator, backed by `sandbox-triager-mock-run` (isolated reproduction engine) and `hostile-gate-judge` (judgment persona). Both feed anchored defects back to the owning skill.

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

## Known limitations (honest register)

These are real gaps found in the engine audit. They are recorded, not silently
ignored. Each has a closure condition so it can be picked up later.

- **Scope enforcement is advisory, not wrapped.** `scope_check.py` is a solid
  deterministic gate, but `campaign_loop` trusts the agent to call it before each
  request; nothing wraps the agent's actual traffic. `scope.rules` (`max_rps`,
  `max_concurrency`) are parsed into `scope.json` but no script reads them yet.
  Closure: have `campaign_loop` run `scope_check.py filter` over live hosts between
  rounds and fail the round on out-of-scope hits, or state plainly that enforcement
  is advisory.
- **`resolve_base` can be hijacked by a same-named home directory.** If `~/<target>`
  exists for unrelated reasons, base resolution points at `$HOME` and two engagements
  can collide. Closure: require a marker file (e.g. `state/campaign.json`) inside the
  candidate directory, or drop the heuristic.
- **`gate` picks the "latest package" lexicographically.** `sorted(...)[-1]` is only
  correct when package directory names are zero-padded or ISO-ordered. Closure: sort
  by mtime, or require `--report`.
- **Dead code and unused loads.** Several `cmd_*` functions load `cfg` and never use
  it; `campaign_loop.PHASES` is defined but unused by the transition logic; running
  `campaign_loop` directly ignores the persisted budget. Closure: delete or wire up.
- **Obsidian sync keys notes by frontmatter `name`.** Two skills sharing a `name`
  would clobber each other's hub note. `validate-skills` enforces `name == dirname`,
  but the sync does not enforce uniqueness itself. Closure: key by directory name or
  error on collision.
- **The shared engine vault is never smoke-tested.** `write_parts_and_skills` only
  runs when a target sync succeeds, so the shared vault can sit empty. Vault ids are
  derived from the parent directory name, which can produce odd ids. Closure: run a
  smoke sync during install and sanitize vault ids from the vault directory name.
- **`--uninstall` is incomplete.** It removes the launcher and skill symlinks, but
  leaves the `obsidian` MCP entry it wrote into `opencode.json` and the vault itself.
  Links created by running `link.sh` from a clone also point at the clone, so
  uninstall misses them. Closure: restore `opencode.json.bak-aiyzen` or remove the
  `mcp.obsidian` key, and document the vault location.

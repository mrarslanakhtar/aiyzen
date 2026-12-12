---
name: obsidian-memory
part: notes
description: "Turn the whole ongoing engagement into an interconnected Obsidian work hub and graph: Work Hub map of content, one note per target, finding, identity, evidence index, session, part and skill, with wikilinks and graph color groups. Machine state stays in ~/recon; the vault is the readable, low-context mirror."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# obsidian-memory

## MISSION
Keep the engagement understandable after the chat is gone. Every round writes a short, factual note into the vault. A new session or a different operator can read the target overview and the latest session note, then continue from `~/recon/<target>/` without re-reading the whole transcript.

## IRON RULES
1. **Two stores, one truth.** `~/recon/<target>/` is authoritative. Obsidian is the readable mirror.
2. **Write after every round, not after every request.** One session note entry per round.
3. **Notes are factual.** Counts, decisions, dead ends, next actions. No speculation.
4. **Link, do not duplicate.** Link to `state/loop.jsonl`, `audit/round-N.md`, `findings/`.
5. **No secrets in the vault.** Reference the evidence file; redact tokens, cookies and PII.
6. **One target, one folder.** Never mix targets in a note.
7. **A dead end is a result.** Record the killing request, not just "no".
8. **Sync is idempotent.** Re-running updates the overview and appends one session entry.

## DEPTH CONTRACT
- **M1** ensure the vault and target folder exist.
- **M2** write or update `Targets/<target>/Overview.md` with scope, phase, round, host count, findings and latest audit.
- **M3** append one entry to `Sessions/YYYY-MM-DD.md` with round, coverage, top follow-ups and decisions.
- **M4** link the machine artifacts.
- **M5** verify a new reader can answer: what is in scope, what was tested, what was found, what is next.

## VAULT LOCATION

The vault lives in WSL, inside the engagement, not in a Windows Documents folder.

- Per engagement: `<engagement>/<Target> vault`, named after the engagement. Rapyd is `/home/arslan/rapyd/rapyd-vault`. Gartenhaus is `/home/arslan/zenguard_identity/work/outputs/gartenhaus-2026-001/gartenhaus-vault`. Hyphenated, no spaces, for example `rapyd-vault`. Never a bare `vault` folder and never a space.
- Shared engine vault: `~/.aiyzen/aiyzen-vault`.
- `obsidian_sync.py` defaults `--vault` to `<target_dir>/<Target> vault`, so the folder is named after the engagement and notes land inside it by default.
- Open a WSL vault in Obsidian with `\\wsl.localhost\Ubuntu\home\arslan\...`, not a `/mnt/c` path.
- `obsidian-mcp` must be started with `serve --vault <id>=<absolute-path>`, one pair per vault, maximum ten. A bare `obsidian-mcp` command is the common cause of a dead MCP.
- Every vault needs a `.obsidian` directory. The installer and sync create it, and Obsidian can also initialize it on first open.

## VAULT STRUCTURE

The vault is one interconnected work hub, not a log. Everything links from `Work Hub.md`.

```text
Main/
  Work Hub.md                 map of content, links every part and target
  Parts/
    00 - Parts.md             six lifecycle parts
    01 - Recon.md ... 06 - Triager Audit.md
  Skills/<skill>.md           one note per skill, linked to its part
  Targets/<target>/
    Overview.md               scope, status, links to findings, identities, sessions
    Findings/<id title>.md    one note per finding
    Identities/<email>.md     one note per claimed or observed identity
    Evidence/Evidence Index.md
    Sessions/YYYY-MM-DD.md    one entry per round
  .obsidian/graph.json        graph color groups and force settings
```

## COMMANDS

```bash
# build the per-engagement hub and graph (default vault is the engagement)
aiyzen obsidian --target rapyd --base /home/arslan

# same through the script
python3 ~/.aiyzen/scripts/obsidian_sync.py --target rapyd --base /home/arslan

# explicit vault and base
python3 ~/.aiyzen/scripts/obsidian_sync.py \
  --target gartenhaus-2026-001 \
  --base ~/zenguard_identity/work/outputs \
  --vault ~/zenguard_identity/work/outputs/gartenhaus-2026-001/vault
```

With an Obsidian MCP server the same files are available through read, write, search, append and link tools. Direct file writes work without the MCP and survive every session.

## NOTE PROTOCOL
Every session entry answers five questions in order:
1. **Round and phase.** What was the controller doing?
2. **Coverage.** Hosts tested, endpoints proved, parameters queued, bundles processed, cells pending.
3. **Evidence.** New findings, new dead ends, and the files that hold the proof.
4. **Decision.** What changed in the plan and why.
5. **Next.** The top three owned actions with the skill that owns each one.

## GRAPH VIEW

The graph is the second brain. Build it, keep it connected, keep it readable.

1. Open `Work Hub.md`, then Graph View with Ctrl or Cmd + G.
2. Colors come from `.obsidian/graph.json`: targets blue, findings red, identities orange, sessions green, evidence teal, skills grey, parts purple, hub gold.
3. Every note links to its parent and to at least one sibling. Orphans mean a broken note.
4. Use local graph around a finding to see its target, evidence and report in one hop.
5. Tags mirror folders, so a tag search and a folder search return the same set.

Rules:

- One note per thing. A finding, an identity, a session, an artifact.
- Link, never paste. The target note links the finding, the finding links the evidence.
- Keep notes short. The note is an index into `~/recon`, not a copy.
- Unresolved links are allowed only for links you will create this round.

## CONTEXT OFFLOAD

The chat is a workspace, not storage. The vault is storage.

1. When a round produces facts, write them to the target note and the session note, then drop them from working memory.
2. Read back by link, not by re-reading the transcript.
3. A new session starts at `Work Hub.md`, then the target overview, then the latest session.
4. If the transcript is gone, the hub, the overview and the machine state restore the campaign.

## TROUBLESHOOTING

If the Obsidian MCP exposes no tools, or the vault is in the wrong place, fix it here. Full page: `docs/OBSIDIAN.md`.

| Symptom | Cause | Fix |
|---|---|---|
| MCP loads, no obsidian tools | `obsidian-mcp` started without `serve --vault id=path` | write the full command, restart OpenCode |
| `VAULT_NOT_INITIALIZED` | vault has no `.obsidian` directory | create `.obsidian`, or open the folder once in Obsidian |
| Vault under Windows Documents | old default `~/Documents/Obsidian/Main` | use the WSL per-engagement path `<engagement>/vault` |
| New engagement missing | vault not in the MCP command | rerun the installer, or add `--vault id=path` |
| Edits not persisting | vault on `/mnt/c` or read only | move the vault into WSL |
| More than ten vaults | MCP limit | keep ten or fewer, merge older ones into the shared vault |

Always verify with `obsidian-mcp doctor --vault id=path`. The vault lives in WSL inside the engagement, and the installer writes the correct MCP command plus `.obsidian`.

## RECOVERY
A new session starts with:
```bash
sed -n '1,120p' "$HOME/recon/<target>/audit/round-<N>.md"
cat "$HOME/recon/<target>/audit/followups.jsonl"
# then read the Obsidian overview and the latest session note
```
If the transcript is gone, those three reads restore the campaign. If the vault is gone, the machine state still restores it.

## GATES (routing, never decorative)
| Gate | Signal | Action |
|---|---|---|
| A | No vault path | use the default, create `Targets/<target>` |
| B | Overview older than the latest round | re-run the sync |
| C | Session note has a secret | redact and reference the evidence file |
| D | Note contradicts `state/campaign.json` | machine state wins; fix the note |
| E | A round has no entry | append before the next round |
| F | A new reader cannot answer the five questions | rewrite the entry |

## OUTPUT

```text
Work Hub.md
Parts/00 - Parts.md and the six part notes
Skills/<skill>.md
Targets/<target>/Overview.md
Targets/<target>/Findings/<id>.md
Targets/<target>/Identities/<email>.md
Targets/<target>/Evidence/Evidence Index.md
Targets/<target>/Sessions/YYYY-MM-DD.md
.obsidian/graph.json
```

## EVIDENCE AND FALSE-POSITIVE DISCIPLINE

1. **A finding is a request, a response and a control.** Without the control, it is a hypothesis.
2. **Label the evidence.** OBSERVED, DERIVED, INFERRED, HYPOTHESIS.
3. **A 200 is not success.** Parse the body; error bodies and silent discards return 200.
4. **Minimum proof.** One record plus a count, never a bulk extract.
5. **No impact, no finding.** If it cannot chain and cannot demonstrate a consequence, it is a note.

## ROUTING AND BOUNDARY

**This skill owns:** Turn the whole ongoing engagement into an interconnected Obsidian work hub and graph: Work Hub map of content, one note per target, finding, identity, evidence index, session, part and skill, with wikilinks and graph col.

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
|---|---|
| the vault needs a refresh | `obsidian-memory` |
| the campaign needs a next path | `total-kill` |
| a finding landed | `escalation-on-landing` |

## AGGRESSION HOOK

Notes are the memory the next session reads. Record the decision and the reason, not the activity.

**Planner output:** `state/notes/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF
`campaign-autopilot` calls the sync after every audit. `report-director` reads the overview for the case narrative. A human operator reads the overview first. NotebookLM or another research tool may summarize external sources, but it is not the operational memory.

## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If another section says submit, send or share, read it as prepare for the operator.
- Test actions defined by the skill, such as registering an account or receiving mail in a mailbox you control, are not filing.

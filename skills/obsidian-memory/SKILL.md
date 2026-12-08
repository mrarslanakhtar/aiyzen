---
name: obsidian-memory
part: triager-audit
description: "Durable campaign memory in an Obsidian vault. Mirrors target state into one overview note and one session note per day, so context survives session resets, compaction and handoffs. Machine state stays in ~/recon; Obsidian is the readable mirror. 中文触发词：笔记、记忆、上下文、Obsidian、会话、交接"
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

## VAULT STRUCTURE
```text
Main/Targets/<target>/
  Overview.md          scope, status, findings, latest audit
  Scope.md             optional human copy of the contract
  Recon.md             optional host and surface summary
  Findings/            one note per finding
  Dead-Ends.md         what was killed and the killing request
  Decisions.md         corrective-path decisions
  Sessions/
    YYYY-MM-DD.md      one entry per round
```

## COMMANDS
```bash
# default vault: ~/Documents/Obsidian/Main
python3 ~/.aiyzen/scripts/obsidian_sync.py --target target.tld

# custom vault and base
python3 ~/.aiyzen/scripts/obsidian_sync.py \
  --target target.tld \
  --vault "$HOME/Documents/Obsidian/Main" \
  --base "$HOME/recon"
```

With an Obsidian MCP server, the same files are available through its read, write, search, append and link tools. Direct file writes work without the MCP and survive every session.

## NOTE PROTOCOL
Every session entry answers five questions in order:
1. **Round and phase.** What was the controller doing?
2. **Coverage.** Hosts tested, endpoints proved, parameters queued, bundles processed, cells pending.
3. **Evidence.** New findings, new dead ends, and the files that hold the proof.
4. **Decision.** What changed in the plan and why.
5. **Next.** The top three owned actions with the skill that owns each one.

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
```
Targets/<target>/Overview.md
Targets/<target>/Sessions/YYYY-MM-DD.md
```

## HANDOFF
`campaign-autopilot` calls the sync after every audit. `report-director` reads the overview for the case narrative. A human operator reads the overview first. NotebookLM or another research tool may summarize external sources, but it is not the operational memory.

## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If another section says submit, send or share, read it as prepare for the operator.
- Test actions defined by the skill, such as registering an account or receiving mail in a mailbox you control, are not filing.

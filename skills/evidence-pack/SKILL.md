---
name: evidence-pack
part: verification
description: "Capture, redact and package evidence for a finding: request and response pairs, screenshots, HAR, logs, hashes, chain of custody, and a self-contained zip that reproduces without the author's machine. Use before report-director and before any submission."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# evidence-pack

## MISSION
Make the finding provable from the package alone. Capture the minimum that proves the claim, redact what must not leave the engagement, and build a deterministic bundle with hashes. A triager should be able to run the proof, see the same result, and find every cited artifact without asking a question.

## IRON RULES
1. **Capture at test time.** A reconstructed screenshot is weaker than a recorded one.
2. **Request and response together.** A response without the request is not evidence.
3. **One finding, one folder.** No shared screenshots across findings.
4. **Redact before sharing.** Cookies, tokens, emails, names, phone numbers and account ids.
5. **Screenshots include the input.** Crop to the relevant response but keep the request or URL visible.
6. **HAR is sanitized.** Remove `Cookie`, `Set-Cookie` and `Authorization` values, then verify.
7. **Hash the package.** `SHA256SUMS.txt` covers every file.
8. **The steps run from the package.** No author-machine paths, no missing dependency.
9. **A negative control is included.** Show that the check fails when the condition is removed.
10. **Evidence is not the report.** The report cites it; the package contains it.

## DEPTH CONTRACT
- **E1** define the claim and the exact observation that proves it.
- **E2** capture the request, response, status, headers and body.
- **E3** capture the second observation: identity B, tenant B, version B, or the negative control.
- **E4** redact and verify redaction.
- **E5** write the finding note with reproduction steps and `Proves:` lines.
- **E6** build the package, hash it and run it in a clean directory.

## CAPTURE
```bash
O="$HOME/recon/target.tld"; F="$O/findings/idor-001"; mkdir -p "$F/poc" "$F/logs" "$F/evidence" "$F/screenshots"

# reproducible request and response
curl -sS -D "$F/logs/response.headers" -o "$F/logs/response.body" \
  -H 'Authorization: Bearer <token>' \
  'https://api.target.tld/api/v2/users/1234' | tee "$F/logs/curl.txt"

# save the exact request for the package
printf '%s\n' \
  'GET /api/v2/users/1234 HTTP/1.1' \
  'Host: api.target.tld' \
  'Authorization: Bearer <redacted>' \
  > "$F/evidence/request.txt"

# hash every artifact
find "$F" -type f ! -name SHA256SUMS.txt -exec sha256sum {} \; > "$F/SHA256SUMS.txt"
```

## REDACTION
| Artifact | Redact | Keep |
|---|---|---|
| Cookie header | value | name and scope |
| Authorization | token | scheme and expiry shape |
| User object | email, phone, address | id, role, tenant |
| Screenshot | unrelated sidebar and PII | URL, request, response marker |
| HAR | cookie and auth values | request method, URL, status, body shape |
| Logs | tokens and paths under home | status, timing, error class |

Verification: search the package for `eyJ`, `Bearer `, `@`, `session=`, `token=` and the user's email before zipping. A hit is not automatically a failure, but it must be intentional.

## PACKAGE LAYOUT
```text
<slug>_p<sev>.md   the main report, named after the vulnerability (never REPORT.md)
README.md
poc/            scripts and sources used by the steps
logs/           raw command output
evidence/       request, response, headers, notes
screenshots/    rendered excerpts
attachments/    HAR, video, zip if needed
SHA256SUMS.txt
```

Build and lint:
```bash
python3 ~/.aiyzen/scripts/report_pack.py pack \
  --report "$REPORT" --platform hackerone --out dist/idor-001 \
  --poc "$F/poc" --logs "$F/logs" --evidence "$F/evidence" --screenshots "$F/screenshots"

python3 ~/.aiyzen/scripts/report_pack.py lint \
  --report "$REPORT" --platform hackerone --package dist/idor-001
```

## CLEAN-SANDBOX RUN
```bash
tmp=$(mktemp -d)
cp -r dist/idor-001 "$tmp/package"
cd "$tmp/package"
sha256sum -c SHA256SUMS.txt
# run the steps from the main report only; do not use anything outside the package
```

## GATES (routing, never decorative)
| Gate | Signal | Action |
| A | Response without request | recapture both together |
| B | Single identity | capture the second identity or tenant |
| C | No negative control | add the control observation |
| D | Unredacted secret | redact and rehash |
| E | Step references an external path | embed it in the package |
| F | Clean-sandbox run fails | fix the package, not the report wording |
| G | Missing hash | rebuild `SHA256SUMS.txt` |
| H | Data-disclosure claim with no public-counterpart control | capture the vendor's own public page/API response for the same data and the differential |

## OUTPUT
```
findings/<id>/poc/
findings/<id>/logs/
findings/<id>/evidence/
findings/<id>/screenshots/
findings/<id>/SHA256SUMS.txt
dist/<id>/<slug>_p<sev>.md
dist/<id>/SHA256SUMS.txt
```

## EVIDENCE AND FALSE-POSITIVE DISCIPLINE

1. **A finding is a request, a response and a control.** Without the control, it is a hypothesis.
2. **Label the evidence.** OBSERVED, DERIVED, INFERRED, HYPOTHESIS.
3. **A 200 is not success.** Parse the body; error bodies and silent discards return 200.
4. **Minimum proof.** One record plus a count, never a bulk extract.
5. **No impact, no finding.** If it cannot chain and cannot demonstrate a consequence, it is a note.

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| findings | the validated set and their evidence | what is reportable |
| engine state | `state/reports/`, triage verdicts | what is ready |
| vault | `Reports/`, `Evidence/`, `Root Causes/` | the narrative and the leaf links |
| platform rules | scope, severity model, caps, exclusions | the format |
| gate output | `hostile-gate-runner` verdict | whether it may be delivered |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## ROUTING AND BOUNDARY

**This skill owns:** Capture, redact and package evidence for a finding: request and response pairs, screenshots, HAR, logs, hashes, chain of custody, and a self-contained zip that reproduces without the author's machine.

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
|---|---|
| the mechanism is not yet proven | `escalation-on-landing`, `escalation-attempts` |
| the impact needs a second finding | `chain-hunt` |
| the evidence package is thin | `evidence-pack`, `evidence-hygiene` |
| duplicate or scope doubt | `triage-validation`, `triage-audit` |
| the gate passes | `report-director` |
| the kill is not finished | `total-kill` |
| the package must pass the adversarial gate | `hostile-gate-runner` |
| the proof is not clean yet | `verification-gate` |
## AGGRESSION HOOK

A gate that passes on an inference is worse than no gate. Prove the mechanism, then the reach, then the impact. If any of the nine answers is inferred rather than observed, the verdict is open, not passed.

**Planner output:** `state/verify/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF
`report-director` reads the package to write the evidence index and the "what is not claimed" section. `triage-validation` reads the request and response to pass the 7-Question Gate. The operator receives the package and the lint result.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If another section says submit, send or share, read it as prepare for the operator.
- Test actions defined by the skill, such as registering an account or receiving mail in a mailbox you control, are not filing.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `report-director` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).

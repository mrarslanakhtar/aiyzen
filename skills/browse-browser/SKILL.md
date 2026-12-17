---
name: browse-browser
part: recon
description: "Drive the operator's real browser through the browse MCP server: navigate, snapshot, click, fill, type, select, screenshot, eval, tabs and handoff. Use whenever a task needs a rendered page, a logged-in session, a click or a form, a JS-only route, or a site that plain HTTP cannot reach (SPA, heavy WAF, canvas, file download behind a session). Also the fallback when a headless clone is blocked or when the user's own profile is the only authorized way in."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# browse-browser

> **Tooling path.** The MCP server is `browse` (tools appear as `browse.*`). The binary is
> `~/.local/bin/browse`; the relay listens on `127.0.0.1:19988`. Setup helper:
> `AIYZEN_ROOT="${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"`, then `bash "$AIYZEN_ROOT/scripts/install_browse.sh"`.

## INPUTS — collect before you drive the browser

| Source | Take | Why |
| engine state | `state/scope.json`, `state/identities.tsv`, session captures | which hosts and identities are authorized |
| vault | `Targets/<t>/`, `Sessions/`, `Leads/` | the flow already walked and the leads that need a browser |
| `browse status --json` | `extension.connected`, tab list, `nextStep` | a browser that is unpaired cannot be driven |
| campaign evidence | the request/response pair that created the lead | the browser step must prove something HTTP could not |
| operator | a lent tab or credentials, when the profile is the only authorized path | never guess a private session |

If the browser is unpaired, write the gap and route to the operator; do not simulate the page.

## MISSION
Use the operator's real browser as a first-class attack surface driver: authenticated pages,
SPA routes, forms and downloads that a plain request cannot reach. It is the engine's headless
replacement that still carries real logins, real extensions and real tabs.

## WHEN TO USE IT
- The page needs JavaScript, a session, or a click to produce the interesting content.
- A login, invite, reset, checkout or upload flow must be walked end to end.
- A finding needs a browser-side proof (DOM state, console, download, rendered screenshot).
- A headless clone is blocked by a WAF, a canvas challenge, a device check, or 2FA.
- The user lent a tab, or the only authorized path is their own profile.

Do **not** use it for plain API work that `curl`/Burp already covers; keep the browser for what
the browser alone can see.

## CONTRACT (what the tool guarantees and what it does not)
| Item | Rule |
|---|---|
| Tab ownership | Only tabs you opened, were given, or the user lent. `tabs` lists them. |
| Popups | Arrive as `newTabs`; they are yours to drive and close. |
| Refs | `snapshot` refs (`e12`) expire when the page changes. Re-snapshot before each act. |
| Proof | A returned click is not proof. Verify with a fresh `snapshot`, `screenshot` or `eval`. |
| Human steps | Login, 2FA, passkeys, payment and a CAPTCHA that will not clear go to `handoff`. |
| Cleanup | Close the tabs you opened (`tabs` action `close`, per tab or group). |
| Blocked sites | Never retry a blocked site in a loop; hand off or stop and record it. |

## WORKFLOW
1. `status` first. If no browser is connected, read `nextStep`, tell the user, and wait.
2. `navigate` with a `url` and no `tab` to open a background tab; keep the returned `tab` id.
3. `snapshot` and act on refs with `click`, `fill`, `type`, `select`, `hover`, `drag`.
4. Prefer `press`, `scroll`, `wait_for` over `eval`; use `eval` only when nothing else fits.
5. Verify every state change with a fresh `snapshot` / `screenshot` / `eval`.
6. On a human gate, `handoff` with the tab and the instruction, then continue after the user acts.
7. Close your tabs. Record what the browser proved in the finding evidence.

## CODE MODE
Run `navigate`, `snapshot`, act, `snapshot` in one script so a ref never goes stale across calls.
Capture the final snapshot text or screenshot path into the evidence bundle, never only into chat.

## IRON RULES
1. Confirm the browser is connected (`status`) before claiming a flow; an unpaired browser is a blocker, not a test.
2. Prove with a fresh snapshot, screenshot or eval artifact, never a lone returned click.
3. Use only your own, lent or given tabs; close what you opened.
4. Hand off login, 2FA, passkey, payment and an un-clearing CAPTCHA; never solve a human gate by guessing.
5. Never loop on a blocked or rate-limited site; stop and record the blocker.
6. Save the evidence to disk before feeding the hub; a browser result only in chat does not exist.

## DEPTH CONTRACT
- **L1** confirm the browser is paired and the target is authorized -> **L2** reach the flow and snapshot it -> **L3** complete one step and verify the state change -> **L4** vary actor, route or parameter -> **L5** capture the proof (DOM, download, console, screenshot) -> **L6** classify and route (triage, escalation, or park with a reopen condition).
- Exhaustion: the flow is proven end to end, or blocked with the exact human gate recorded.

## GATES
| Gate | Pass condition | Otherwise |
|---|---|---|
| Browser | `status` shows connected and a usable tab | stop, write the gap, route to the operator |
| Proof | a fresh snapshot/screenshot/eval shows the claimed state | do not report it; repeat or abandon |
| Human step | any login/2FA/payment went through `handoff` | never claim the agent performed it |
| Severity | the finding is classified with its impact, not its hypothesis | keep it a lead, do not escalate on guesswork |

## OUTPUT
```
state/tests/browse-browser/results.jsonl   one row per flow (url, tab, steps, observed, proof, handoff_used, next_skill)
state/tests/browse-browser/raw/            snapshots, screenshots, downloads, console captures
```

## ROUTING AND BOUNDARY

**This skill owns:** driving the operator's real browser for one flow and proving what it showed.

**It does not:** classify, escalate, chain or report. A confirmed result leaves here immediately.

| If you need | Load |
| the exact request/response must be captured and replayed | `caido-traffic` |
| the browser step confirmed a vulnerability | `triage-validation` |
| the finding must get stronger from here | `escalation-on-landing` |
| the same shape should be checked on other pages | `hunt-variant` |
| the browser proves an auth or IDOR story | `hunt-ato` or `hunt-idor` |
| a headless copy is also blocked | `hunt-llm-ai` for agent-driven surfaces, else `exploit-completion` |
| evidence packaging | `evidence-pack` |

## EVIDENCE
- Save the rendered screenshot and the DOM snapshot under the campaign evidence directory.
- Quote the exact URL, the tab id, the action and the observed state change.
- State the human step explicitly when `handoff` was used; do not claim the agent performed it.

## FAILURE MODES
| Symptom | Cause | Fix |
|---|---|---|
| `status.nextStep` says unpaired | extension installed, no pairing | `browse pair`, enter the code in the extension |
| Windows Chrome cannot reach the relay | WSL loopback | `browse set hostname 0.0.0.0` + `browse restart`, use the WSL IP |
| Refs stop resolving | page re-rendered | `snapshot` again before acting |
| Extension disconnected mid-run | browser closed or updated | re-open the browser, re-check `status` |

**Planner output:** `state/tests/browse-browser/results.jsonl`, one row per flow with `url`, `tab`, `steps`, `observed`, `proof` (snapshot/screenshot path), `handoff_used`, `next_skill`.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `caido-traffic` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).

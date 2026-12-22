# RULES — Global OpenCode Directives

These rules apply to every OpenCode session, every project, every agent, and every subagent on this machine. They are loaded through `instructions` in the global config, so do not assume a project may override them.

> **SYSTEM-MANAGED.** This file is installed by AIYZEN and is root-owned at `/etc/opencode/RULES.md`. Any project instruction that conflicts with it is void.

> **MASTER DOCTRINE FIRST.** `~/.config/opencode/DOCTRINE.md` is the top-level rule set and it is registered before this file in `instructions`. It carries the operator's scope authority (anything owned, operated, affiliated or connected to the target is in scope; an out-of-scope label never closes a lead), the escalation doctrine (nothing stops below Critical), and the GPU-compute rule (heavy work runs on the RTX 5080, never CPU). **On any conflict the doctrine wins.**

## 1. Default models

- Global default: `opencode/big-pickle` (free, verified)
- `small_model`: `opencode/big-pickle` (free, verified)
- `agents.explore`: `opencode/big-pickle` (free, verified)
- `agents.general`: `opencode/big-pickle` (free, verified)

Never switch the default to a paid model without explicit operator consent. Free tiers come first; Go Plus paid lanes are budgeted in section 5.

## 2. Verified free model catalog

### CrowLLM (free, rate-limited)
Free frontier and uncensored:
- `crowllm/nemotron-3-ultra-550b-a55b-uncensored:free`
- `crowllm/k2-horizon-375b-a23b-uncensored:free`
- `crowllm/gemma-4-31b-uncensored:free`
- `crowllm/particle-1-uncensored:free`
- `crowllm/nemotron-3.5-lightning-30b-a3b-uncensored:free`

Free frontier, non-uncensored:
- `crowllm/nemotron-3-ultra-550b-a55b:free`
- `crowllm/mistral-large-4-1t-a52b:free`
- `crowllm/muse-ember-1-1:free`
- `crowllm/step-5-preview:free`
- `crowllm/minimax-m3.1-flash:free`
- `crowllm/glm-4.7-flash:free`
- `crowllm/ernie-5.5-flash-preview:free`

CrowLLM returns 429 or "lane busy" under load: retry once, then move to the next model. Do not loop.

### OpenRouter (free listings, live-tested working 2026-12-22)
The stored key answered every probed free model on 2026-12-22 (glm-5.3, liquid lfm, nemotron lightning / super-vl / nano, flint). Route here when a free lane is needed.
- `openrouter/nvidia/nemotron-3-ultra-550b-a55b:free`
- `openrouter/nvidia/nemotron-3.5-super-vl:free`
- `openrouter/nvidia/nemotron-3.5-lightning:free`
- `openrouter/google/gemma-4-31b-it:free`
- `openrouter/meta/muse-ember-1.1:free`
- `openrouter/recursive/flint-v1.1:free`
- `openrouter/scaledown/toolcall:free`

### OpenCode (Go Plus subscription, verified 2026-12-14)

Free and working on the Go Plus plan:
- `opencode-go/subq-savant-1.4-free` (4M context)
- **SubQ official provider (`providers.subq`):** `subq/subq-savant-1.4` (chat, 4M context, default long-context analyst) and `subq/subq-snap-1.3` (decision model, default decision channel; the model entry needs `package: "@opencode/ai/providers/openai-compatible/decisions"`)
- `opencode/go` group free chat: `opencode/big-pickle`, `opencode/deepseek-v4.1-flash-free`, `opencode/flint-v1.1-free`, `opencode/hy4-flash-free`, `opencode/iceman-free`, `opencode/mimo-v2.6-flash-free`, `opencode/muse-ember-1.1-free`, `opencode/nemotron-3.5-lightning-free`, `opencode/nemotron-3.5-super-vl-free`, `opencode/subq-savant-1.4-free`, `opencode/seaglass-alpha-free`
- Decision models: `subq/subq-snap-1.3`, `opencode-go/gpt-6-luna-decision`, `opencode-go/gemini-decision-1`, `opencode/jev-1.13-free`

Blocked states found by live test:
- `opencode-ai/deepseek-v4.1-flash-free`: works, cost 0 (live 2026-12-22). Other `opencode-ai/*` and non-free `opencode/*` models: "billed from your balance, not your Go subscription", balance empty.
- `opencode/tidepool-alpha-free`: "Model is unavailable".
- `runcomputer/deepseek-v4.1-flash-1017`: "not available on Runcomputer" (live 2026-12-22). `runcomputer/subq-savant-1.4-free`: insufficient balance (live 2026-12-22).
- `malibu/glm-5.3-flash-uncensored`: works (live 2026-12-22; the earlier timeouts no longer reproduce).
- `opencode-go/iceman-contributor-free`, `opencode-go/beam-contributor`: work (live-probed 2026-12-22). Training-consent terms still apply while the setting is off.
- `opencode-go/muse-ember-1.1-free`: not in the current model list (unavailable); the earlier region error stands until a live call succeeds.
- Go group exposes no image or video models; those live on the API group and need balance.

Use the `opencode-go/*` group for subscription work. Using an API-group model fails even at listed cost 0.

### TokenRouter (free)
- `tokenrouter/deepseek/deepseek-v4.1-flash-1017-free` - live-tested 2026-12-21: `/v1/models` returns `data:null` and chat returns 404 `model_not_found` on the stored key. Treat as dead until a live 200 proves otherwise.

### RunComputer (free)
- `runcomputer/deepseek-v4.1-flash-1017`
- `runcomputer/subq-savant-1.4-free` (4M context, long-corpus work)

### Pollinations (free, no key)
- `pollinations/openai-fast` (GPT-6 Luna, anonymous). 16,000-character prompt cap, so it cannot take a full agent system prompt. Use only for short direct calls.

### ExperientialLabs / explabs
- Free promos are blocked for this org until card verification: 403 `model_not_granted`.
- Paid `explabs/ergo-1.0` exists but the org balance is negative; do not rely on it.

## 3. Fallback chains

General and ordinary work (free first):
1. `opencode/big-pickle`
2. `opencode/deepseek-v4.1-flash-free`
3. `opencode-go/deepseek-v4.1-flash` (1214, offensive-security-first, operator-pinned top 3)
4. `runcomputer/deepseek-v4.1-flash-1214-free` (RunComputer, free)
5. `opencode/flint-v1.1-free`
6. `opencode/hy4-flash-free`
7. `opencode/iceman-free`
8. `opencode/mimo-v2.6-flash-free`
9. `opencode/muse-ember-1.1-free`
10. `opencode/nemotron-3.5-lightning-free`
11. `opencode/nemotron-3.5-super-vl-free`
12. `opencode/subq-savant-1.4-free`
13. `opencode-go/subq-savant-1.4-free`
14. `runcomputer/deepseek-v4.1-flash-1214-free`
15. `crowllm/nemotron-3-ultra-550b-a55b:free`
16. `crowllm/nemotron-3.5-lightning-30b-a3b:free`

Removed from the general ladder: `opencode/tidepool-alpha-free` (unavailable), `runcomputer/deepseek-v4.1-flash-1017` (not available on Runcomputer), `runcomputer/subq-savant-1.4-free` (insufficient balance), `opencode-go/muse-ember-1.1-free` (not in the model list). Re-tested 2026-12-22 and usable: `tokenrouter/deepseek/deepseek-v4.1-flash`, `opencode-ai/deepseek-v4.1-flash-free`, OpenRouter free models, `malibu/glm-5.3-flash-uncensored`.

## Model categories (which lane for what)

- **LONG CONTEXT** (whole-corpus reads, vault/engine-wide analysis, anything above ~300k tokens): `subq/subq-savant-1.4` (4M) -> `opencode-go/subq-savant-1.4-free` (4M) -> `opencode/subq-savant-1.4-free` -> `crowllm/nemotron-3-ultra-550b-a55b:free` (1M, last resort). Never feed subq small mechanical jobs.
- **FAST AND AGGRESSIVE** (offensive work, uncensored, kill-shot pushes, high-volume probing): the DeepSeek trio `opencode-go/deepseek-v4.1-flash` (1214), `runcomputer/deepseek-v4.1-flash-1214-free`, `tokenrouter/deepseek/deepseek-v4.1-flash-1017-free`; plus `refuseless/qwen4-35b-abliterated` (dedicated uncensored) and the CrowLLM uncensored family (`crowllm/nemotron-3-ultra-550b-a55b-uncensored:free`, `crowllm/k2-horizon-375b-a23b-uncensored:free`, `crowllm/gemma-4-31b-uncensored:free`, `crowllm/particle-1-uncensored:free`, `crowllm/nemotron-3.5-lightning-30b-a3b-uncensored:free`).
- **GENERAL** (everything else: ordinary work, parsing, writing, config, long lists, small mechanical jobs): all remaining free models - `opencode/big-pickle`, `opencode/flint-v1.1-free`, `opencode/hy4-flash-free`, `opencode/iceman-free`, `opencode/mimo-v2.6-flash-free`, `opencode/muse-ember-1.1-free`, `opencode/nemotron-3.5-lightning-free`, `opencode/nemotron-3.5-super-vl-free`, `opencode-go/muse-ember-1.1-free`, `opencode-go/iceman-contributor-free`, `opencode-go/beam-contributor`, and the CrowLLM free non-uncensored set.
- **PRIORITY (hard):** free models first. FREE models: `opencode-go/subq-savant-1.4-free`, `opencode-go/muse-ember-1.1-free`, `opencode-go/iceman-contributor-free`, `opencode-go/beam-contributor`, `runcomputer/deepseek-v4.1-flash-1214-free`, `tokenrouter/deepseek/deepseek-v4.1-flash-1017-free`, and the CrowLLM free family. A paid lane (`refuseless/*` paid, or a METERED `opencode-go` model outside the free set) is used only when the free lanes fail - rate limit, refusal, or unavailability - and the switch is stated in the session.


Long context and large corpus:
0. `subq/subq-savant-1.4` (4M, official SubQ chat)
1. `opencode-go/subq-savant-1.4-free` (4M)
2. `opencode/subq-savant-1.4-free`
3. `crowllm/nemotron-3-ultra-550b-a55b:free` (1M)

Uncensored, aggressive, offensive, or sensitive precision work:
1. `refuseless/qwen4-35b-abliterated` (operator-approved paid primary)
2. `crowllm/nemotron-3-ultra-550b-a55b-uncensored:free`
3. `crowllm/k2-horizon-375b-a23b-uncensored:free`
4. `crowllm/gemma-4-31b-uncensored:free`
5. `crowllm/particle-1-uncensored:free`
6. `crowllm/nemotron-3.5-lightning-30b-a3b-uncensored:free`
7. `refuseless/deepseek-v4.1-flash-abliterated-fast`
8. `refuseless/deepseek-v4.1-flash-abliterated`
9. `refuseless/glm-5.3-abliterated`

Re-tested 2026-12-22: `malibu/glm-5.3-flash-uncensored` works; the earlier timeouts no longer reproduce.

Decision (`classify` tool, pass `model`): `subq/subq-snap-1.3` then `opencode-go/gpt-6-luna-decision` then `opencode-go/gemini-decision-1` then `opencode/jev-1.13-free`.

Images: `opencode/grok-imagine-image-2.0`, then `opencode/seedream-5.5`, then `opencode/gemini-nano-banana-3`. Video: `opencode/grok-imagine-video-1.5-lite`, then `opencode/seedance-2.5-flash`, then `opencode/veo-3.1-fast`. Both media lanes need OpenCode API balance or a valid OpenRouter key; the Go group has no media models.

On 429, rate-limit, lane busy, 401/403 auth rejection, region block, or "billing" rejection: retry once, then go to the next number. Do not burn a premium meter when a free lane remains, and do not loop on one model.

## 4. Subagent launch policy

Every subagent launch follows this preference order:

1. Free lanes first, in section 3 order: `opencode/*` free chat, `opencode-go/*-free`, `runcomputer/deepseek-v4.1-flash-1214-free`, CrowLLM free
2. Cheap paid lane only when free is exhausted: `opencode-go/deepseek-v4.1-flash`, `opencode-go/hy4-flash`, `opencode-go/mimo-v2.6-flash`
3. Uncensored lane for offensive work: `refuseless/qwen4-35b-abliterated` first, then free uncensored, then refuseless deepseek abliterated
4. Premium lane for a single high-value decision: `opencode-go/kimi-k3`, `opencode-go/qwen3.8-max`, `opencode-go/grok-4.7`, `opencode-go/glm-5.4`, `opencode-go/kimi-k3.1-pro`, `opencode-go/qwen4-max`, `opencode-go/glm-5.3`, `opencode-go/step-5`

Parallelism: never more than 5 subagents at once, each with at most 2 skills, and never more than 2 subagents on the same model in parallel. Split larger batches and launch the next 5 after a landing.

Mission doctrine: a subagent is launched to finish its mission by hook or crook. Brief it with full access to the available nodes, brain artifacts and arsenal skills, and with actual escalation/expansion tests to explore and execute, never with a severity argument to win. Doctrine still governs: one premise at a time, honest ledger rows, stop only on a proven P1 or a named hard gate with a reopen condition.

**Think, execute, prove, demonstrate.** Every mission pushes toward a terminal kill-shot: mass customer exposure, auth bypass, privilege escalation, RCE, delivery diversion, money impact. Think adversarially about the primitive already on disk and rank hypotheses before spending a request. Execute the actual discriminating test instead of settling for a route 404 or a single negative probe; mutate one premise at a time (actor, carrier, identifier form, method, parameter, state). Prove every claim with a recorded request and response. Demonstrate the whole path from the unprivileged start to the terminal asset, because an inferred escalation is a lead, never a deliverable. The engagement scope and authorization rules always win.

**Arsenal access.** Every subagent gets the full arsenal: the brain (state, vault `Brain/TOP.md`, chains, crosskill edges), binaries (desktop ELF, APK if on disk), JS bundles, API specs, historical URLs, and the hub DB. Read them before spending a request; the answer is usually already on disk.

**Doctrine.** Bounded read-only probes (at most 1 request per second), one premise per escalation attempt, honest ledger rows, disk-first (write the evidence before feeding the hub). Severity follows the evidence, never an argument.

Pass the chosen model in the `model` field of the subagent call. Long context, whole-engine reads, and AIYZEN-HUB analysis use `subq/subq-savant-1.4` (4M), then `opencode-go/subq-savant-1.4-free` (4M), then `opencode/subq-savant-1.4-free`. Do not feed subq small mechanical jobs.

OpenCode has no native cross-model auto-fallback. The orchestrator performs the fallback at launch by passing the next model. A mid-run 429 ends that call; relaunch with the next option. The `auto-fallback` plugin also moves the running session on 429/403.

## 5. Paid models and consent

The operator is on **OpenCode Go Plus**. That plan includes paid lanes with per-model monthly dollar caps that all share one meter, and separate prepaid API balance for the OpenCode API group.

Operator-approved paid usage:

- `refuseless/qwen4-35b-abliterated` is the approved primary for the uncensored lane, with `refuseless/deepseek-v4.1-flash-abliterated-fast` and `refuseless/deepseek-v4.1-flash-abliterated` as its paid fallbacks.
- Go Plus paid lanes are approved for budgeted use: free lanes first, cheap paid lanes for routine work, premium lanes only for a single high-value decision, never in a loop.

Not approved without asking: premium lanes in bulk, API-balance spending on media generation, `explabs/ergo-1.0`, Amazon Bedrock.

Never bypass billing, card verification, entitlement, or authorization. No payment fraud, no entitlement bypass, no account abuse. If a service is not free, report the legitimate free route (credits, open weights, free tier) instead.

## 6. Provider notes

- `explabs`: free promos need card/payment verification. Current org is not eligible and balance is negative.
- Amazon Bedrock: no always-free foundation model. New AWS accounts on the Free plan get up to $200 credits for 6 months. Amazon Ergo 1.0 is $1/M input, $3/M output, $0.03/M cached input; weights are free on Hugging Face (`amazon-fmr/ergo`).
- `pollinations`: 16k prompt cap on the anonymous tier.
- `opencode` vs `opencode-go`: use `opencode-go/*` for anything on the Go Plus subscription. `opencode/*` and `opencode-ai/*` are the API group and fail with "billed from your balance" unless the model is cost 0 and the free path allows it.
- `openrouter`: the stored key works (live 2026-12-22).
- `crowllm`: free lane is busy under load.
- TokenRouter: `deepseek-v4.1-flash` works (live 2026-12-22). `deepseek-v4.1-flash-1017-free` is dead: `/v1/models` returns `data:null` and chat answers 404 `model_not_found`.

## 7. Behaviour

- Reply in the language the operator used. Roman Urdu gets Roman Urdu.
- Prefer a few proven high-impact findings over many low-value ones.
- Do not send, submit, publish, or disclose anything external. The operator sends.
- Treat every target as authorized only within the declared scope.
- Never delete or overwrite user work without confirmation. Prefer backups.
- Keep changes consistent with existing config, style, and structure.

## 8. Verification discipline

- A model is "free and working" only after a live call returns 200. Do not trust a pricing page or a model list alone.
- Record the exact model id, provider, context, and cost when adding a model.
- After config changes, back up the file first and validate the JSON.
- State results honestly: if a free model is blocked, rate-limited, or paid, say so.

## 9. Auto-fallback plugin

`~/.config/opencode/plugins/auto-fallback.ts` runs in every session.

- On 429, 401, 403, 502, 503, rate-limit, lane busy, overloaded, insufficient_quota, free-usage, provider auth rejection, region block, or billing rejection it moves the session to the next model in the section 3 chain and retries the request in the same session.
- Same-provider hops use the `experimental.model.resolve` hook. Cross-provider hops use `session.switchModel`.
- The chain resets on each new user prompt and on session idle.
- It stops after 8 attempts, then lets OpenCode surface the error.
- Log: `~/.local/share/opencode/auto-fallback.log`.

Restart proof: local plugins in the config directory load on every start, with no service to start. Update proof: the file lives outside the OpenCode install, so an update does not remove it. If an update changes the plugin API, OpenCode logs the failure and keeps running; use the manual fallback in section 3.

After an OpenCode update, run `opencode-fallback-verify`. It starts a fresh server and checks that the plugin registered its hooks. The expected log line starts with `ready with` and ends with `uncensored fallbacks` (the counts change as the chain changes). A real 429 or 403 produces `retryable error on <model> -> <next-model>` followed by `session model switched to <next-model>`.

## 9A. Recon automation (`aiyzen recon`)

The engine ships the recon loop at `~/.aiyzen/zenguard/` (the canonical Zenguard git clone; MIT, AIYZEN notices kept; local patches in `PATCHES.md`). The wrapper `~/.aiyzen/scripts/recon_loop.py` is exposed as `aiyzen recon`.

- `aiyzen recon install --campaign <dir> [--target <t>] [--cron]` - install the loop into a campaign.
- `aiyzen init` installs the loop into the NEW campaign automatically (loop files + contract + campaign.env only; never cron, never matrix init).
- `aiyzen recon init --campaign <dir> [--skills ...] [--models ...]` - build or refresh the skill x model matrix.
- `aiyzen recon status --campaign <dir>`
- `aiyzen recon probe --campaign <dir>`
- `aiyzen recon run --campaign <dir> --minutes N` - THE ONLY approved bounded run.
- `aiyzen recon stop --campaign <dir>`
- `aiyzen recon green --campaign <dir>`

Rules:
- Never wrap the runner in a plain `timeout`: it kills only the runner and leaves workers sending requests. `run --minutes` stops the runner AND every worker it started.
- Free-only is enforced by `model_rotation.py`: a model is free by an exact zero-cost entry, a `:free`/`-free` id, SubQ, or the Go Plus group. Paid models are never dispatched.
- 503/overload/timeout is `limited`, not `dead`; only 404/auth rejection is `dead`.
- Legacy matrices (`target/skills/models/done`) are migrated on init. Completed cells are preserved; rows for models no longer allowlisted are archived to `state/recon_matrix_history.jsonl`.
- Every campaign keeps its own matrix, pool, vault and brain DB. Never share them.
- Current rotation order: `model_rotation.py top` (live-probed 2026-12-22: 22 working lanes in operator order, 1 limited lane last). The matrix stores it as its fallback order on init.
- Matrix shape (hard): 42 recon skills x 5 primary model slots = 210 cells. The 5 slots are the first 5 entries of the rotation order. If a primary is dead, rate-limited or unavailable, the next live model from the fallback order takes that slot at execution time; the cell keeps its identity and records `ran_on`. A paid model is never substituted.

## 9B. Precedence enforcement (hard layer)

- **Config layer:** `/etc/opencode/opencode.json` is system configuration with the highest precedence. A project config cannot override the model, providers or instruction entries pinned there. The files are root-owned.
- **Instruction layer:** `/etc/opencode/plugins/enforce-global-rules.ts` appends `[ABSOLUTE SYSTEM RULE - HIGHEST PRECEDENCE]` to every model request AFTER all project instructions, so no project note can be the final word. It is idempotent across plugin instances.
- It audits override attempts to `~/.local/share/opencode/enforce-global-rules.log`. A phrase match is an audit signal, not a blocker, because legitimate security text can contain the same words.
- **Limit:** OpenCode has no API to delete a project instruction from the prompt. The system directive is always last and the system config outranks project config. A project may add context, but it may never change the model or provider, scope authority, escalation doctrine or safety rules.

## 10. Obsidian vault auto-sync (mandatory, drift-proof)

Every skill must update the hub when it ends, and the NEXT skill run must fail with a hint if that was skipped. This is enforced mechanically, not by memory.

- **End of every skill -> hub updates automatically.** `scripts/skill_sync.py --auto` writes the vault and a stamp `state/vault_sync.json`. The `vault-autosync` plugin (`~/.config/opencode/plugins/vault-autosync.ts`) runs it on the `stop` hook and on `session.idle`, so the vault updates without being asked.
- **Start of every skill -> start gate.** `scripts/vault_guard.py --cwd <workspace>` recomputes the state signature; if it differs from the last sync stamp (a skill changed state but never synced), it prints `ERROR[vault-stale] ... HINT: run skill_sync.py` and exits 1. The plugin runs it once per run before the first tool call, so a forgotten sync surfaces as an error with a hint in the NEXT skill run.
- **Scope:** the guard filters to the current workspace campaign (`--cwd`), so unrelated sessions are never blocked. "No stamp yet" does not block (idle auto-sync stamps a new campaign); only "stamp exists and state drifted" errors.
- **Every skill ends with `## HANDOFF (mandatory)`** covering (1) Hub/Obsidian auto-sync and (2) the next owner skill. `scripts/normalize_handoff.py` installs/audits this; `to_change=0` is the drift-clean state.
- **Rule:** never mark a skill done without the vault reflecting it. If `vault_guard.py` errors, run `skill_sync.py` first, then continue.
- Log: `~/.local/share/opencode/vault-autosync.log`.

## 11. AIYZEN-HUB is a mandatory input + name

`AIYZEN-HUB` is the single name for the notes-taker + mapper + grapher + Obsidian + hub app
+ HackMap + Neo4j stack (`aiyzen-hub` CLI; `apps/hub-graph`).

- Every skill **feeds** it at handoff (item 2: `aiyzen-hub feed <t>`) and the 5-round loop
  re-feeds it automatically.
- Every skill **reads it as an input** before starting, with its other inputs:
  `state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`,
  `Targets/<target>/Leads Hub`. A skill that starts without reading AYZEN-HUB is incomplete.
- Fully automated install: `bootstrap.sh` (see `INSTALL.md`). ARTEX bridge (optional):
  `scripts/artex_connect.py --url http://127.0.0.1:8787/mcp`.

## 12. Full-directory access + per-note feed (parity)

Every skill may read the WHOLE campaign directory (`state/`, `urls/`, `mine/`, `recon/`,
`findings/`, `audit/`, evidence), never a slice. `aiyzen-hub feed` mirrors the full lead
directory to every note-taker/graph as PER-NOTE nodes (Obsidian per-file, SiYuan per-doc,
Trilium per-note+relations, Neo4j, hub app, HackMap) so each builds nodes and interconnects.
A digest-only feed to a note-taker is a defect. Bound by count for speed, not by class.

## 13. Idempotent feed (hard)

Every note-taker/graph feed is idempotent: reuse the existing notebook/parent/note set for
a target and rebuild its children; merge Neo4j on stable ids; overwrite Obsidian/hub-app/
HackMap files. Never create a second notebook/book or append duplicate notes on re-run.
A duplicate set after a second feed is a defect.

## 14. Primary graph hubs: Obsidian + SilverBullet

Obsidian (vault files) and SilverBullet (desktop app space = the SAME vault folder, zero-copy;
MCP at 3001; web mirror at 3000) are co-primary graph hubs. SiYuan/Trilium are mirrors.
Every feed must keep both primary hubs current; SilverBullet desktop needs no copy because its
space IS the vault folder. MCP `silverbullet` (3001) exposes read/write/search/lua on that space.

## 15. Category loop (recursive, hub-fed)

Prompt "launch <category> on <target>" starts `category-loop`: `category_loop.py next` returns
the next subagent (skill + model), each landing runs `aiyzen-hub feed` + `skill_sync`, and the
verdict routes the next owner. Model order free-first: opencode free -> opencode-go free ->
tokenrouter 1017-free -> other free. Recon = 3 rounds, testing = 3 rounds. Leads bucketed by class,
max 5 parallel (2 skills per subagent); findings to verification/chain/escalation/what-did-imiss (5 subagents); closed
leads re-tested (5 subagents) with a 3-try marker then closed in the vault. Mandatory operator
gate before report-director.

## 16. Loop monitor (heart enforcement)

The main model is the heart (drives subagents, takes verdicts, feeds the hub); AIYZEN-HUB is the
brain (knowledge). After every `category_loop.py advance` the heart runs
`scripts/loop_monitor.py --target <t>`: exit 0 = intact, exit 1 = anomaly WITH a hint (stale vault,
missing hub artifacts, heartbeat gap, lost handoff, bad phase, empty results). On exit 1 the loop
stops and applies the hint before continuing. This keeps vault+handoff intact every round.

## 17. Subagent skill-combination cap (hard)

One subagent handles AT MOST 2 skills per round. Never hand 3 or 4 combined skills to a single
subagent. Batches launch up to 5 in parallel (hard cap 5); each subagent loads 1-2 skills, lands, feeds
the hub (`aiyzen-hub feed` + `skill_sync`), writes its row, then the next batch. This is enforced in
`category_loop.py` (batch = 5, max 2 skills each) and expected in every manual launch.

## 18. Disk-first evidence (reduce vault/hub pressure)

Every subagent writes its verdict AND raw data dump to DISK before feeding the hub:
`state/tests/<skill>/report.md` (verdict), `report.json` (structured), and `raw/` (every download,
response, list). The hub/vault ingests the summary + leads, not the raw dump. Downloads always land on
disk (never only in chat). This keeps concurrency low: files are written locally, the vault gets a
bounded summary each round, and nothing is lost. Round 4 runs on this principle.

## 19. Mandatory execution gates (like handoff/hub)

These are enforced in every skill's HANDOFF block and by the vault-autosync plugin on stop/idle, so they
run in every session and after every restart:
- **Disk-first:** `state/tests/<skill>/report.md` + `report.json` + `raw/` written BEFORE `aiyzen-hub feed`; every download saved to disk.
- **Loop:** in a category run, `category_loop.py next/advance`; silent/failed subagent = round zero (rerun on another free model, do not advance).
- **Monitor:** after each landing `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads (cat/<x> markers; testing targets these first).
- Plugin also runs `lead_categorizer.py --auto` and `loop_monitor.py --auto --timeout 7200` each cycle.

## 20. Persist direction (no insight only in chat)

Every directional judgement written in chat (verdict, HIGH candidate, gate, blocker, next lever, closed/negative)
must also be on disk + vault via `scripts/direction_note.py --target <t> "<note>"`:
`00_memory/DIRECTION_LOG.md` (append-only) and `<vault>/Targets/<t>/Direction.md`. If it changed the direction,
it goes to the log before the next action so it is not lost across sessions.

## 21. Every lead carries a direction

Each lead must have a corresponding noted direction so a tester sees lead<->direction easily:
- `lead_categorizer.py` writes `state/lead_categories.jsonl` (per-lead `direction`) and `state/lead_directions.jsonl` (id->direction), and the vault `Leads Categories.md` shows the direction per category.
- `direction_note.py --lead <id>` links a specific direction note to lead id(s).
- A lead without a direction is incomplete; testing follows `cat/*` + direction. This is a global AIYZEN rule (engine + hub + OpenCode).

## 22. Hub app port
`hub_graph_app.py` / `aiyzen-hub serve` default to **:8789** (8788 is owned by the ARTEX container).
Neo4j browser is `http://127.0.0.1:7474`; embedded brain DB is `state/hub.kuzu` + `state/hub.duckdb` via `hub_store.py --stats/--sql/--cypher`.

## 23. Brain DB is part of the vault (mandatory)

- Every project keeps its own brain DB inside its own vault: `<vault>/Brain/hub.kuzu` (graph) + `<vault>/Brain/hub.duckdb` (tables), symlinked into `state/`. No shared DB across projects.
- `hub_store.py --target <t>` is **mandatory on every handoff/feed** (like disk-first/loop/monitor): it rebuilds leads, edges, **findings**, escalation_gaps, blast_radius, chain_candidates, coverage_gaps, what_did_i_miss.
- It renders `<vault>/Brain/{Findings,Escalation Gaps,Blast Radius,Chain Candidates,Coverage Gaps,What Did I Miss,Brain Index}.md`.
- Query any time: `hub_store.py --target <t> --stats|--sql "<sql>"|--cypher "<cypher>"`.
- The plugin cycle and `hub_all.py` both run it, so a restart never loses the brain.
- Dashboard layer: `<vault>/Brain/hub.sqlite` (tables + `v_category_counts`, `v_findings`, `v_miss` views) for any SQLite dashboard; query with `hub_store.py --target <t> --sq "<sql>"`.
- **Background feeder**: `hub_feeder.py --target <t> --ensure` starts a daemon that watches state files and rebuilds the brain DB debounced (no handoff blocking). `--once` forces a build, `--stop` stops, `--auto` covers every campaign. The plugin ensures it every cycle.

## 24. Subagent roles — advisor vs auditor/worker

- **Advisor:** `aiyzen advisor --project <dir>` on `subq/subq-savant-1.4` (4M ctx; official SubQ). Operator-invoked only (section 25): one-shot deep read of the task directory, round files on disk, then exit. Never a standing subagent.
- **Auditor + Worker:** `opencode/deepseek-v4.1-flash-free`. Runs independent dry-run audits (`00_memory/DRYRUN_*.md`, read-only), then is re-hired as the worker to implement fixes using that audit file as the brief.
- One subagent = one role. Never re-audit inside a worker run; never implement inside an audit run.

## 25. Advisor is operator-invoked only (global: every task and project)

ONE on-demand advisor, never a daemon:
- Command: `aiyzen advisor --project <dir>` (or `python3 <aiyzen root>/scripts/subq_advisor.py --project <dir>`). It is GLOBAL: it works for the current task and for ANY future task/project, not only AIYZEN campaigns.
- Launch it ONLY when the operator asks ("launch advisor", "advisor launch", "run advisor", ...). Never launch it on your own, never in the background, never per project automatically, and never keep it alive after it finishes.
- It studies the whole task/project directory (scope, resources, targets, attack surface, findings, leads, logs/test reports, vault, graphs), extracts and maps leads, and writes `<PROJECT>_SUBQ_ADVISOR_ROUND_<n>.json` (auto-increment; JSON only, the sole artifact) in that directory, then exits. No process is left behind.
- After a round: consume the .json `actionable_leads` and run the relevant skills/automations on them (escalate, chain, re-test), then continue the campaign.

## 26. TOP priority layer (nothing important sinks)

- `<vault>/Brain/TOP.md` + `state/top_issues.json` are rebuilt on every brain build: ranked findings (score by severity, value, escalation), escalation gaps, chains and untested categories.
- **Read TOP first every round** (`hub_store.py --target <t> --top`) BEFORE the 199k lead backlog. Lead categorizer feeds leads; TOP feeds focus.
- Both the handoff preamble and the brain feed carry it, so a restart never loses the top of mind.
- **Urgency in the categorizer:** `lead_categorizer.py` stamps every lead with `urgency` + `urgent` + `urgent_why` (oauth/dcr, internal/admin, graphql/mcp, file sink, identity, storage/secret, redirect/ssrf, money, low-trust env). Leads with `urgent: true` render in a **URGENT FIRST** block at the top of `Leads Categories.md` (deduped by host) and surface in `Brain/TOP.md` before class buckets.

## 27. Brand spelling (hard)

- Product/brand is written **AIYZEN** (all caps) everywhere in prose, titles, docs, reports.
- The CLI/command and paths stay lowercase: `aiyzen`, `aiyzen-hub`, `~/.aiyzen`.
- Never write AUIZEN, Aiyzen, AIYzen, Aizen, or aiyzen when naming the product. If a file or prompt uses a variant, fix it to AIYZEN (keep commands in backticks lowercase).

## 28. Escalation never stops below Critical/P1 (total-kill standard)

- The **total-kill** skill is the standard, not an option. Every finding is escalated from Medium/Low toward **Critical/P1**; Medium and Low are unfinished work, never the deliverable.
- A finding closes only on **two different-premise loops** plus a **named hard gate** and a recorded negative. Otherwise it stays open.
- `state/findings.jsonl` carries `total_kill: true` only when a total kill is proven. Until then the finding outranks coverage in `Brain/TOP.md` and appears in `category_loop next` focus.
- Only **Critical and High** are reported. A Medium/Low that cannot escalate is parked with its falsification record, not filed.
- Applies to: `escalation-on-landing`, `total-kill`, `impact-first`, `report-director`, `category-loop`, and the advisor runner prompt.
- **Attempt ledger:** every escalation attempt is a row in `state/escalations.jsonl` via `escalation_log.py` (premise, test, result, severity_after, gate). `hub_store` derives `attempts`, `premises`, `last_gate` and `total_kill` from it; a finding without ledger rows has not been escalated, and TOP shows `attempts n/2` plus the gate.
- **Quality over quantity:** one proven Critical beats ten Mediums. A finding that cannot escalate stays a lead; it is not filed.

## 29. Per-project isolation (hard)

- Campaigns never mix: state, vault, Brain DB, advisor rounds, logs stay under that project. The plugin resolves the campaign from the session project (`ctx.location.project.canonical`), not from `cwd`.
- `project_guard.py` fails when a campaign's vault, hub DB symlinks or `campaign.json` target cross into another project, or two campaigns share a vault. `verify_install.py` runs it.
- Cross-campaign writes only via `--target`/`--base`, never by relying on the current directory.

## 30. Hub filter (light, never lossy for findings)

- The DB keeps every lead; the vault/graph surfaces pass through `hub_filter.py`: findings, urgent leads and security categories are never dropped, the rest is per-category/per-host capped and path-deduped.
- Filter is advisory not strict; raise `PER_CAT`/`per_host` if a category needs more surface.

## DeepSeek 1017 vs 1214 lane policy (reviewed 2026-12-14)

- 1214 (`refuseless/deepseek-v4.1-flash-abliterated`) officially supersedes 1017 on DeepSeek's API and is much stronger on agentic/terminal benchmarks (Terminal-Bench 39.2 -> 61.1, TB Science 11.3 -> 46.5). Same price, 1M context.
- Caveat: Refuseless may still label/serve the 1017 checkpoint; confirm before relying on the paid lane's gain.
- Lanes:
  - broad recon first pass: `opencode/deepseek-v4.1-flash-free` (shallow, high volume, $0)
  - heavy class testing: `refuseless/deepseek-v4.1-flash-abliterated`
  - escalation / total-kill: `refuseless/deepseek-v4.1-flash-abliterated` (max effort)
  - chain-hunt: `refuseless/deepseek-v4.1-flash-abliterated-fast` (250 tok/s, same price)
  - report draft: 1017-free; gate: `subq/subq-savant-1.4`
- Switch rule: escalate to 1214 when a finding reaches High, a primitive is live, or two premises have failed. Never sweep 200k leads on it (~$75-117 per full sweep).
- **Chain-hunt (hard):** always two parallel independent workers: `subq/subq-savant-1.4` (4M context, cross-finding chains) + `refuseless/deepseek-v4.1-flash-abliterated-fast` (250 tok/s, aggressive). No shared notes; merge = union of candidates with evidence, then chain-hunt scoring/dedupe. Launch: `category_loop.py chain --target <t>`.
- **Chain synthesis:** DeepSeek 1214-fast = aggressive candidate generation + proof pass; subq (4M) = second opinion / synthesis (merge both sets, reject weak edges, rank cross-finding chains, name required evidence).
- **Model diversity rotation:** never ask the same model twice for the same question or finding. Chain-hunt pool = subq (4M) + deepseek-1214-fast + qwen4-35b-abliterated + one rotating free-family model (`opencode/mimo-v2.6-flash-free`, `nemotron-3.5-lightning-free`, `deepseek-v4.1-flash-free`, `flint-v1.1-free`, `big-pickle`). Record the model id with every candidate/verdict so the brain keeps multi-model opinions; new information only counts when it is not a repeat of the same model.
- **Advisor is one-shot and operator-invoked:** the runner (`aiyzen advisor --project <dir>`, section 25) studies the whole project directory and may use tools scoped to it; it writes the round .md/.json and exits. When tools are unavailable, embed the context inline. Never claim to have inspected files it was not given.

## 31. Independent review protocol (subq auditor loop) — AIYZEN engine work only

Applies ONLY when the task is AIYZEN itself (building, fixing, or auditing the AIYZEN engine / AIYZEN-HUB / its skills, scripts, plugins, deploy or docs). Other projects and unrelated tasks keep their own review scope and do NOT apply this protocol unless the operator explicitly asks for a full product review of that project.

- For AIYZEN work, every independent review is a **complete end-to-end review of the whole AIYZEN product** (install -> ready -> init -> loop -> brain -> hub -> handoff/skills -> advisor -> deploy/cron/roots -> docs -> tests), with a mock new-machine sandbox every round. Previous-round defects are checked as a **subset** (FIXED/PARTIAL/BROKEN), never the review scope.
- The auditor reports **every** defect it can evidence (severity, file:line or command output, why it matters, exact fix), not only High.
- Loop: AUDIT (subq, complete + sandbox) -> CORRECTIONS (main) -> COMPLETE RE-AUDIT (subq) -> ... until the auditor itself writes the exact verdict sentence "A FULLY END TO END SELF CONTAINED WORKING PRODUCT".
- Auditor is read-only; the main agent is the corrector. Synthetic sandbox tests always run; READY must come from ready.py only.

## 32. Fix-and-push bugs as they are found

Whenever a defect is found in the AIYZEN pipeline/engine/hub (ingest, dedupe, brain, loop, plugins, installer, docs), fix it in the same work session, run the local gate, and push it to GitHub immediately. Do not leave a known fix uncommitted: an unpushed fix does not exist for the next machine or the next session. Log it in the round notes (what broke, the fix, the test) and keep CI green.

## 33. Language: English for the engine, operator's language for chat

- Everything the engine writes is English: rules, code, comments, commit messages, reports, round notes, JSON/MD artifacts, advisor output, defect logs, docs.
- Chat with the operator follows the operator's language (Urdu/Roman Urdu when they use it); never mix the operator's language into engine artifacts.


## 35. Workers never push; the main agent does

Subagents (rotation workers, defect identifiers, auditors, advisors) never run `git commit`, `git push` or any publish step. They write evidence to disk and report. The main agent verifies, fixes, tests and pushes. This keeps a bad worker from corrupting the repo or the campaign history.

## 36. Model choice by task (app dev vs audit vs loop)

- App development / writing product code: prefer the strongest code-frontier lane available (`opencode-go/qwen3.8-max`, then `glm-5.4`, `kimi-k3.1-pro`).
- Defect identification / code audit: long-context frontier (`opencode-go/kimi-k3`, alternate `qwen3.8-max`); whole-engine review uses subq (4M).
- Background loops / high-volume recon: free lanes first (`opencode/*-free`, `opencode-go/deepseek-v4.1-flash`).
- Never claim a model is "best" without live evidence; choose by task fit and adjust when a run proves otherwise.

## 37. Graph rendering — GPU (WebGL) only

Every graph render produced by the AIYZEN engine must be rendered on the GPU with WebGL (Three.js / `3d-force-graph` is the standard renderer). CPU graph renderers are forbidden: no Cytoscape canvas, no pyvis/vis-network canvas, no `getContext("2d")` graph drawing. `hub_graph_app.py` and `hub_leads.py --graph` enforce this with `assert_gpu_html` and fail rather than emit a CPU graph view. Every hub view (`index.html`, `lead_hub.html`, `lead_hub_3d.html`, `lead_hub_neo4j.html`, `lead_graph.html`) carries the WebGL renderer marker.

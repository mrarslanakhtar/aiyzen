# Global subagent model policy

> **MASTER DOCTRINE FIRST.** Read `~/.config/opencode/DOCTRINE.md` before this file. It wins on conflict: scope is everything owned, operated, affiliated or connected to the target (an out-of-scope label never closes a lead), escalation never stops below Critical, and heavy compute runs on the GPU.

Every time you launch a subagent, pick the model by task type, without being asked. This file is the routing mechanism: the orchestrator reads it, passes the chosen model in the subagent call, and falls through the listed order on rate limits, auth failures, or model unavailability.

Operator plan: **OpenCode Go Plus subscription**. Bulk work runs on the free tier of that plan. Paid and limited models are shared meters (each model has its own monthly dollar cap), so they are for one-shot high-value reasoning, never for loops.

## Verified routes (live tested 2026-12-14)

| Model | State |
|---|---|
| `opencode-go/deepseek-v4.1-flash` | works |
| `opencode-go/hy4-flash` | works, high limit |
| `opencode-go/subq-savant-1.4-free` | works, 4M context |
| `opencode/subq-savant-1.4-free` | works, 4M context |
| `subq/subq-savant-1.4` | works, chat, 4M context (official SubQ, default long-context) |
| `subq/subq-snap-1.3` | works, decision model (official SubQ; model entry needs `package: "@opencode/ai/providers/openai-compatible/decisions"`) |
| `opencode/big-pickle` | works, free |
| `refuseless/qwen4-35b-abliterated` | works, paid |
| `opencode-go/gpt-6-luna-decision` | works |
| `opencode-go/gemini-decision-1` | works |
| `opencode/jev-1.13-free` | works, free |
| `tokenrouter/deepseek/deepseek-v4.1-flash` | works (live 2026-12-22) |
| `opencode-ai/deepseek-v4.1-flash-free` | works, cost 0 (live 2026-12-22); other `opencode-ai/*` and non-free `opencode/*` models bill the API balance |
| `opencode/tidepool-alpha-free` | removed: model unavailable |
| `runcomputer/deepseek-v4.1-flash-1017` | not available on Runcomputer |
| `runcomputer/subq-savant-1.4-free` | insufficient balance |
| `malibu/glm-5.3-flash-uncensored` | works (live 2026-12-22) |
| `opencode-go/iceman-contributor-free`, `opencode-go/beam-contributor` | work (live-probed 2026-12-22); training-consent terms apply while the setting is off |
| `opencode-go/muse-ember-1.1-free` | not in the current model list (unavailable) |
| `openrouter/*` | works: the stored key answers free models (live 2026-12-22) |

## Ordinary / general purpose work

Free first. Order (all live-tested 2026-12-14):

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

Removed after live test: `opencode/tidepool-alpha-free` (model unavailable), `runcomputer/deepseek-v4.1-flash-1017` (not available on Runcomputer), `runcomputer/subq-savant-1.4-free` (insufficient balance), `opencode-go/muse-ember-1.1-free` (not in the model list). Re-tested 2026-12-22 and usable: `tokenrouter/deepseek/deepseek-v4.1-flash`, `opencode-ai/deepseek-v4.1-flash-free`, OpenRouter free models, `malibu/glm-5.3-flash-uncensored`. Paid lanes are not part of this ladder: reach them only through the paid discipline section.

## Model categories (which lane for what)

- **LONG CONTEXT** (whole-corpus reads, vault/engine-wide analysis, anything above ~300k tokens): `subq/subq-savant-1.4` (4M) -> `opencode-go/subq-savant-1.4-free` (4M) -> `opencode/subq-savant-1.4-free` -> `crowllm/nemotron-3-ultra-550b-a55b:free` (1M, last resort). Never feed subq small mechanical jobs.
- **FAST AND AGGRESSIVE** (offensive work, uncensored, kill-shot pushes, high-volume probing): the DeepSeek trio `opencode-go/deepseek-v4.1-flash` (1214), `runcomputer/deepseek-v4.1-flash-1214-free`, `tokenrouter/deepseek/deepseek-v4.1-flash-1017-free`; plus `refuseless/qwen4-35b-abliterated` (dedicated uncensored) and the CrowLLM uncensored family (`crowllm/nemotron-3-ultra-550b-a55b-uncensored:free`, `crowllm/k2-horizon-375b-a23b-uncensored:free`, `crowllm/gemma-4-31b-uncensored:free`, `crowllm/particle-1-uncensored:free`, `crowllm/nemotron-3.5-lightning-30b-a3b-uncensored:free`).
- **GENERAL** (everything else: ordinary work, parsing, writing, config, long lists, small mechanical jobs): all remaining free models - `opencode/big-pickle`, `opencode/flint-v1.1-free`, `opencode/hy4-flash-free`, `opencode/iceman-free`, `opencode/mimo-v2.6-flash-free`, `opencode/muse-ember-1.1-free`, `opencode/nemotron-3.5-lightning-free`, `opencode/nemotron-3.5-super-vl-free`, `opencode-go/muse-ember-1.1-free`, `opencode-go/iceman-contributor-free`, `opencode-go/beam-contributor`, and the CrowLLM free non-uncensored set.
- **PRIORITY (hard):** free models first. FREE models: `subq/subq-savant-1.4`, `subq/subq-snap-1.3`, `opencode-go/subq-savant-1.4-free`, `opencode-go/muse-ember-1.1-free`, `opencode-go/iceman-contributor-free`, `opencode-go/beam-contributor`, `runcomputer/deepseek-v4.1-flash-1214-free`, `tokenrouter/deepseek/deepseek-v4.1-flash-1017-free`, and the CrowLLM free family. A paid lane (`refuseless/*` paid, or a METERED `opencode-go` model outside the free set) is used only when the free lanes fail - rate limit, refusal, or unavailability - and the switch is stated in the session.


## Think, execute, prove, demonstrate

**Think, execute, prove, demonstrate.** Every mission pushes toward a terminal kill-shot: mass customer exposure, auth bypass, privilege escalation, RCE, delivery diversion, money impact. Think adversarially about the primitive already on disk and rank hypotheses before spending a request. Execute the actual discriminating test instead of settling for a route 404 or a single negative probe; mutate one premise at a time (actor, carrier, identifier form, method, parameter, state). Prove every claim with a recorded request and response. Demonstrate the whole path from the unprivileged start to the terminal asset, because an inferred escalation is a lead, never a deliverable. The engagement scope and authorization rules always win.

**Arsenal access.** Every subagent gets the full arsenal: the brain (state, vault `Brain/TOP.md`, chains, crosskill edges), binaries (desktop ELF, APK if on disk), JS bundles, API specs, historical URLs, and the hub DB. Read them before spending a request; the answer is usually already on disk.

**Doctrine.** Bounded read-only probes (at most 1 request per second), one premise per escalation attempt, honest ledger rows, disk-first (write the evidence before feeding the hub). Severity follows the evidence, never an argument.

## Parallelism cap

Maximum 5 subagents in parallel at any moment. Each subagent handles at most 2 skills. Not more than 2 subagents on the same model in parallel (group 2 skills per model per batch). If a batch would exceed 5, split it and launch the next 5 only after a landing. Never run a sixth in the background.

## Long context / large corpus

Use for whole-engine reads, AIYZEN-HUB analysis, vault audits, and anything above roughly 300k tokens:

0. `subq/subq-savant-1.4` (4,000,000 tokens, official SubQ chat)
1. `opencode-go/subq-savant-1.4-free` (4,194,304 tokens, free on Go Plus)
2. `opencode/subq-savant-1.4-free`
3. `crowllm/nemotron-3-ultra-550b-a55b:free` (1M, last resort)

Do not feed small mechanical jobs to a 4M context model. Do not chunk a corpus that fits.

## Uncensored / aggressive / offensive work

Order. Qwen4 is the operator-approved paid primary for this lane:

1. `refuseless/qwen4-35b-abliterated`
2. `crowllm/nemotron-3-ultra-550b-a55b-uncensored:free`
3. `crowllm/k2-horizon-375b-a23b-uncensored:free`
4. `crowllm/gemma-4-31b-uncensored:free`
5. `crowllm/particle-1-uncensored:free`
6. `crowllm/nemotron-3.5-lightning-30b-a3b-uncensored:free`
7. `refuseless/deepseek-v4.1-flash-abliterated-fast`
8. `refuseless/deepseek-v4.1-flash-abliterated`
9. `refuseless/glm-5.3-abliterated`

Re-tested 2026-12-22: `malibu/glm-5.3-flash-uncensored` works; the earlier timeouts no longer reproduce.

On 429 from a CrowLLM model: retry once, then next number.

## Decision work (`classify` tool)

Pass the model explicitly:

1. `subq/subq-snap-1.3`
2. `opencode-go/gpt-6-luna-decision`
3. `opencode-go/gemini-decision-1`
4. `opencode/jev-1.13-free`

## Images

1. `opencode/grok-imagine-image-2.0`
2. `opencode/seedream-5.5`
3. `opencode/gemini-nano-banana-3`
4. Any free image model from `opencode` or `openrouter` that tests with a live call

Reality on 2026-12-22: the Go group exposes no image models (tested `opencode-go/grok-imagine-image-2.0` and `opencode-go/gemini-nano-banana-3`; both unavailable), the API group needs balance, and the OpenRouter key works for chat models. Image generation stays blocked until balance is added at https://opencode.ai/console or a valid OpenRouter or Google key is supplied. Do not burn retries on it; tell the operator.

## Video

1. `opencode/grok-imagine-video-1.5-lite`
2. `opencode/seedance-2.5-flash`
3. `opencode/veo-3.1-fast`
4. Any free video model from `opencode` or `openrouter` that tests with a live call

Same balance constraint as images.

## Embeddings

Target model: `cohere-embed-v5-pro`. This build exposes no embedding model type through the models tool and no config selector, so do not invent an endpoint. When an embedding tool or provider appears, route there first.

## Paid and limited discipline

The Go Plus plan meters every paid model separately, and all of them draw on the same monthly pool. Rules:

- Free tier first (`opencode/*`, `opencode-go/*-free`, TokenRouter free, CrowLLM free) for scanning, recon fan-out, and any loop.
- Paid cheap/high-volume tier for routine subagent work only when free lanes are exhausted: `opencode-go/hy4-flash`, `opencode-go/mimo-v2.6-flash`, `opencode-go/deepseek-v4.1-flash`, `opencode-go/qwen3.8-flash`, `opencode-go/minimax-m3.1-flash`, `opencode-go/gpt-6-luna`, `opencode-go/mimo-v2.6-pro`, `opencode-go/claude-haiku-5-5`.
- Premium tier for one-shot kill-shot or architecture reasoning, never in a loop: `opencode-go/kimi-k3`, `opencode-go/gemini-4-argon`, `opencode-go/qwen3.8-max`, `opencode-go/grok-4.7`, `opencode-go/glm-5.4`, `opencode-go/kimi-k3.1-pro`, `opencode-go/qwen4-max`, `opencode-go/glm-5.3`, `opencode-go/step-5`.
- Before a premium call, ask: can a free model answer this? If yes, use free.
- If a lane returns a quota or limit error, move down to free immediately and say so in the session. Never silently burn a premium meter.

## Advisor is operator-invoked only (global: every task and project)

ONE on-demand advisor, never a daemon:
- `aiyzen advisor --project <dir>` (or `python3 <aiyzen root>/scripts/subq_advisor.py --project <dir>`), model `subq/subq-savant-1.4` (4M context, official SubQ chat).
- Launch ONLY when the operator asks ("launch advisor", "advisor launch", "run advisor"). Never auto-start it for a project, never run it in the background, never keep a daemon alive.
- GLOBAL scope: it works for the current task and for ANY future task/project, not only AIYZEN. It studies the whole project directory (scope, resources, targets, surface, findings, leads, logs/tests, vault, graphs), extracts and maps leads, writes `<PROJECT>_SUBQ_ADVISOR_ROUND_<n>.json` (auto-increment, JSON only, the sole artifact) and exits.
- After a round: consume the .json `actionable_leads` and run the relevant skills/automations on them.

## Final fallback

If every listed model fails, stop and ask the operator. Do not silently pick an unlisted or paid model.

## Notes

- OpenCode has no native cross-model fallback. The orchestrator passes the next model in the subagent call. The `auto-fallback` plugin covers mid-session 429/403 by switching lanes.
- The `:free` suffix is part of the id. Pass it exactly.
- `crowllm/*-uncensored:free` answers security content that base models refuse. Probe before a long run.
- Paid lanes in the uncensored order are operator-approved for this plan; everything else paid needs consent.

Working note from earlier campaigns: DeepSeek is the broad first pass, an uncensored frontier model pushes a confirmed lead to P1, and subq-savant is the advisor that reads the whole engine.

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
- **Advisor is one-shot and operator-invoked:** the runner (`aiyzen advisor --project <dir>`) studies the whole project directory and may use tools scoped to it; it writes the round .md/.json and exits. When tools are unavailable, embed the context inline. Never claim to have inspected files it was not given.

## Independent review protocol (AIYZEN work only)
- Scope: applies ONLY when the task is AIYZEN itself (engine / AIYZEN-HUB / skills / scripts / plugins / deploy / docs). Other projects use their own scope; do not apply this protocol to them unless the operator asks.
- For AIYZEN work, any subq review is a COMPLETE end-to-end product review (all stages, all defects, sandbox on a mock new machine); last round's defects are only a subset to re-check, never the scope. Loop until subq says: A FULLY END TO END SELF CONTAINED WORKING PRODUCT.

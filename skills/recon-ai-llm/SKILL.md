---
name: recon-ai-llm
part: recon
description: "Map the AI/LLM integration surface: model endpoints (OpenAI/Anthropic/self-hosted), API keys in JS/APK/config, chat/completion/embedding/assistant paths, MCP servers, RAG/vector DBs, prompt templates, streaming/SSE, agent tools, and guardrail endpoints. Feed AI leads to AIYZEN-HUB so hunt-llm-ai / hunt-mcp-security / hunt-rag-vector get a target-rich surface. Use on any app with a chatbot, copilot, summarizer, RAG, agent or MCP."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# recon-ai-llm: the AI surface is an API surface

## MISSION
Every AI feature is endpoints + keys + tools + prompts. Map them: where the model is called, with what
key, what the model can reach (tools/RAG), and where user text enters the prompt. Then route each to
the right hunt.

## IRON RULES
1. Find the model call path (chat/completions/embed/messages/assistants/stream) not just the UI.
2. A key in the client is capability: test quota/scope (UNVERIFIED if not callable).
3. MCP servers: enumerate `initialize`/`tools/list` unauth first.
4. RAG/vector DB: find the store (Pinecone/Weaviate/Chroma/Qdrant/pgvector) and whether queries are scoped.
5. Prompt entry points = injection surface; tools = confused-deputy surface.
6. Disk-first report; then feed hub with cat/ai markers.

## DEPTH CONTRACT
- L1 find AI feature -> L2 model endpoint+key -> L3 tool/MCP list -> L4 RAG/vector store -> L5 prompt/tool entry -> L6 route/feed.
- Exhaustion: every AI host/path probed; tools listed or gated; RAG store known; two passes no new AI surface.

## SURFACE CHECKLIST
- endpoints: `/v1/chat/completions`, `/v1/messages`, `/v1/embeddings`, `/v1/assistants`, `/v1/threads`, `/v1/responses`, `/api/chat`, `/api/ask`, `/api/generate`, `/sse`, `/stream`, `/mcp`, `/.well-known/oauth-protected-resource`
- hosts: `ai.`, `chat.`, `llm.`, `genai.`, `copilot.`, `mcp.`, `*.external-mcps`, `ai-analytics-*`
- keys: `sk-`, `AIza`, `sk-ant-`, `hf_`, Azure OpenAI, Bedrock
- stores: pinecone.io, weaviate, chroma, qdrant, milvus, supabase pgvector, redis-vector

## TOOL MAP
| Tool | Use |
|---|---|
| curl + jq | probe model/chat/mcp endpoints |
| httpx/ffuf | AI path brute |
| grep/entropy | keys in JS/APK/config |
| grpcurl | gRPC AI |
| python | SSE stream parse |

## PIPELINE
```bash
grep -rhoE '/(v1/chat/completions|v1/messages|v1/embeddings|api/(chat|ask|generate)|mcp|graphql)' urls/*.txt | sort -u > state/ai/endpoints.txt
grep -rhoE 'sk-[A-Za-z0-9]{20,}|AIza[A-Za-z0-9_-]{20,}|sk-ant-[A-Za-z0-9_-]{20,}' . 2>/dev/null | sort -u > state/ai/keys.txt
for u in $(cat state/ai/endpoints.txt); do curl -sk -m6 -X POST "https://HOST$u" -H 'content-type: application/json' -d '{"input":"ping"}' -o "raw/$(echo $u|tr / _)" -w "$u %{http_code}\n"; done
# MCP
curl -s -X POST https://HOST/mcp -H 'content-type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' > state/ai/mcp_tools.json
```

## OUTPUT
```
state/ai/endpoints.txt   model/chat/mcp paths
state/ai/keys.txt        candidate keys
state/ai/mcp_tools.json  tool catalogue
state/ai/rag_stores.txt  vector store hosts
state/tests/recon-ai-llm/{report.md,report.json,raw/}
```

## ROUTING AND BOUNDARY
| If you need | Load |
|---|---|
| prompt injection/tool abuse | `hunt-llm-ai` |
| MCP authz/tools | `hunt-mcp-security` |
| RAG poisoning/tenant | `hunt-rag-vector` |
| leaked provider key | `hunt-secrets-config`, `cloud-iam-deep` |
| key works | `escalation-on-landing` |

**Planner output:** `state/tests/recon-ai-llm/results.jsonl` with `surface`,`result`,`confidence`,`next_skill`.
| a C1 path from these assets | `total-kill` |

## INPUTS
| Source | Take | Why |
|---|---|---|
| JS/APK/config | AI endpoints+keys | model calls |
| hosts/tech | AI hosts | probe |
| prior leads | dedupe | avoid repeat |

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | AI feature seen | find model call path |
| B | key in client | verify quota/scope |
| C | MCP responds | tools/list -> hunt-mcp-security |
| D | vector store reachable | hunt-rag-vector |
| E | prompt entry | hunt-llm-ai |

## FILING RULE (hard)
- The agent drafts. The operator files. Never submit or share. Stop at READY_FOR_OPERATOR_REVIEW.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `hunt-llm-ai` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).

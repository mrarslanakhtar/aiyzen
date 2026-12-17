---
name: omni-killchain
part: triager-audit
description: "Elite end-to-end offensive bug-bounty hunting orchestrator. ALWAYS activate for: full-scope recon, killchain, bug hunting strategy, target triage, attack surface mapping, 'find me a bug', 'hunt on $target', high-payout vuln hunting, P1/P2 bug discovery, $10K+ bounty hunting, account takeover (ATO), authentication bypass, IDOR/BOLA, SSRF→cloud-metadata, RCE chains, file upload to RCE, dependency co"
aiyzen: imported
---

## INPUTS

- campaign state (`state/`), vault notes, and the target surface named by the caller.

<!-- aiyzen-exhaustion-overlay:start -->
## AIYZEN EXHAUSTION OVERLAY (precedence: this section wins)

**Upstream:** `uphiago/recon-skills` · **AIYZEN wrapper:** exhaustion edition · **Change notice:** an overlay was added; the upstream body is preserved.

Read this file as an attack surface to exhaust, not a checklist to finish.

### Semantic override
- **"STOP"** in the upstream text kills a **claim**, not the **class**. Kill the claim, keep the surface open.
- **"move on"** moves to the next payload, identity, host or version variant, not to the next skill.
- **"quick", "timebox", "diminishing returns"** are hints, never exit conditions.
- **A block** (WAF, 401/403, captcha, rate limit, lockout) is data. Record it, change one dimension, resend.
- **A zero result** is a tool, input or filter failure until each is ruled out.

### Identity and version ladders
`anon -> user A -> user B -> staff/admin -> tenant B`
`current web -> legacy web -> mobile/API -> alternate host/port`

An endpoint tested in one state is untested.

### Exhaustion contract
Mark this skill done only when:
1. every discovered surface that matches the class has a request/response row;
2. every bypass row and variant in this file was attempted once in context;
3. the identity and version ladders were replayed;
4. every chain this class suggests was walked one level;
5. every dead end stores the exact request that killed it.

### Forced pivots when thin
- second-order sink: stored value rendered elsewhere, upload parsed, webhook fetched, token reused;
- parameter and method variants: duplicate keys, arrays, nested objects, GET/POST/PUT/PATCH/OPTIONS;
- identity and tenant replay: anon, user A, user B, staff, admin, tenant B;
- version and host drift: legacy path, mobile API, sibling host, alternate port;
- encoding and parser differentials: case, dots, unicode, double-encode, content-type;
- race and state ordering: parallel requests, repeat after expiry, replay after revocation.

### Evidence contract
- No finding without request + response + reproduction step; blind classes require OOB.
- A status code or pattern match is a lead, not a finding.
- Record capability, not suspicion: what can this identity read, write or spend?

### FILING RULE (hard)
- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If this file says submit, send or share, read it as prepare for the operator.
<!-- aiyzen-exhaustion-overlay:end -->

<!-- upstream-body:start -->
# OMNI-KILLCHAIN — Elite Bug Hunting Orchestrator

> **Scope reminder**: Authorization gate first. Confirm target is in-scope for an active bounty program / pentest / CTF before any active probing. If unclear, ask.

---

## PHILOSOPHY (read once, internalize forever)

1. **High payouts come from impact, not novelty.** A boring IDOR that exposes 10M users beats a clever XSS on a marketing page. Always ask: *who else does this affect, and what's the worst they can do?*
2. **Chains > single bugs.** $10K+ reports are almost always chains: `subdomain takeover → cookie scoping → ATO`, `SSRF → metadata → cloud creds → S3 read → source code → harder bugs`, `low IDOR → mass assignment → admin role → tenant pivot`.
3. **Boring features hide gold.** Import/export, bulk actions, integrations, webhooks, password reset, email confirmation, billing, file upload, OAuth callbacks, GraphQL, admin migration tools — these are where the real bugs live. Don't waste hours on the homepage search box.
4. **Verify, don't assume.** Memory of past programs ≠ current state. Re-recon before re-reporting.
5. **Document like a Tier-1 hunter.** Reproducible PoC, video/curl, impact statement, suggested fix, CVSS — see `references/report-writing.md`.

---

## PHASE 0 — TARGET TRIAGE (do this first, every time)

Classify the target before touching it. Different classes get different killchain routes.

```
SaaS multi-tenant web app   → IDOR/BOLA, mass assignment, tenant pivot, GraphQL, OAuth, billing logic
Devtool / SCM (GitLab-like) → import features, template injection, file read, git flag injection, plugin RCE
Marketplace / Two-sided     → seller<->buyer auth boundary, marketplace IDOR, escrow logic, payment flows
API-first / mobile-backend  → BOLA, mass assignment, JWT, GraphQL introspection, rate limit bypass
Identity provider / OAuth   → redirect_uri, state, PKCE, scope creep, account linking, SAML signature
File processor (PDF/img/AV) → ImageMagick, FFmpeg, Ghostscript, ExifTool, parser confusion, SSRF, XXE
E-commerce / payments       → race conditions, coupon stacking, refund logic, currency mismatch, IDOR on orders
Internal/admin panel exposed→ default creds, SSRF pivot, exposed actuators, debug endpoints
Self-hosted/on-prem         → version disclosure, supply chain, dependency confusion
Cloud infra (S3/IAM)        → public buckets, IAM misconfig, presigned URL leaks, metadata SSRF
```

If you can't classify in 60 seconds, you haven't done enough recon. Go to Phase 1.

---

## PHASE 1 — RECON KILLCHAIN

Read `references/recon-killchain.md` for full one-liners. Summary flow:

```
SCOPE -> SUBDOMAINS -> ASSETS -> HTTP PROBE -> SCREENSHOT -> JS HARVEST -> ENDPOINTS -> PARAMS -> SECRETS -> DECISION
```

**Passive (no traffic to target)**
- `subfinder -d $T -all -silent`, `amass enum -passive`, `chaos -d $T`
- `crt.sh`, `github-subdomains -d $T -t $GH_TOKEN`, `cero -c 1000 $T`
- `waybackurls $T`, `gau --threads 10 $T`, `katana -passive -list ...`
- `trufflehog github --org=$T --only-verified`, `gitleaks`, `noseyparker`

**Active**
- `httpx -silent -status-code -title -tech-detect -ip -cname`
- `naabu -top-ports 1000` then `nmap -sV -sC -p $PORTS`
- `katana -d 5 -jc -kf all -aff -fs fqdn`
- `gospider -d 5 -c 10 --js`
- `ffuf -w $WL -u https://$T/FUZZ -mc all -fc 404 -ac` (auto-calibrate)

**Decision criteria (move to Phase 2 only when):**
- >=10 live hosts mapped with tech stack
- >=1 admin/staging/dev subdomain identified
- JS bundles harvested + parsed for endpoints
- Auth flow understood (cookies, JWT, session, OAuth?)
- Existing CVEs for the stack catalogued

---

## PHASE 2 — ATTACK SURFACE MAPPING

Read `references/recon-killchain.md` § "Surface Mapping". Build this table for each target before attacking:

```
| Surface              | Examples                                      | Top bug classes                          |
| -------------------- | --------------------------------------------- | ---------------------------------------- |
| Auth                 | /login, /reset, /verify, /oauth/callback      | ATO, OAuth, password reset, SAML, JWT    |
| User-controlled IDs  | /user/{id}, /order/{id}, GraphQL node(id:...) | IDOR, BOLA, mass assignment              |
| Status/state siblings| /invitations/{challenged,unchallenged}, pending/accepted, active/archived | BOLA (per-variant authz gap → token+PII leak) |
| Import/Export        | /import, /migration, /backup, /clone          | File read, SSRF, RCE, data exfil         |
| File upload          | avatar, attachment, csv import, doc           | RCE, XSS, SSRF, XXE, polyglot            |
| Integrations         | webhooks, OAuth apps, slack/jira              | SSRF, OAuth scope, secret leak           |
| Billing              | checkout, refund, coupon, plan change         | Race, business logic, IDOR               |
| Admin/internal       | /admin, /staff, /internal, X-Forwarded-For    | Auth bypass, header smuggling            |
| GraphQL              | /graphql, /api/graphql                        | Introspection, batch, alias, IDOR        |
| Search/filter/sort   | ?q=, ?orderBy=, ?filter=                      | SQLi, NoSQLi, SSTI, sort injection       |
| URL fetchers         | url=, image=, callback=, return_to=           | SSRF, open redirect -> OAuth ATO         |
| Templating           | email templates, invoice PDF, markdown        | SSTI -> RCE, XSS                         |
| Crypto/JWT           | Authorization: Bearer ...                     | alg=none, kid traversal, weak secret     |
```

---

## PHASE 3 — PAYOUT-PRIORITY ROUTING

Hunt highest-EV first. From HackerOne data, these archetypes consistently pay $10K+ when impact is shown. Each links to a deep reference.

### TIER S ($20K–$50K) — Shoot for these
1. **Pre-auth RCE on production / VPN / SSO host** → `references/rce-archetypes.md` § "Pre-auth"
2. **Dependency confusion on internal package names** → `references/dependency-confusion.md`
3. **Account takeover via password reset / email confirmation flaw** — incl. username/identifier reuse: delete or rename account A, claim A's freed username/handle/email/org-slug, inherit A's orphaned resources/membership/links (ownership keyed on a mutable identifier instead of immutable user ID)
4. **GraphQL authorization bypass exposing private program/tenant data** → `references/graphql-deep.md`
5. **Exposed Kubernetes API / Jenkins / Zeppelin / Spring Actuator with creds** → `references/exposed-services.md`
6. **GitHub/GitLab/CI secrets leak with verified credentials** → `references/secrets-recon.md`
7. **SSRF → cloud metadata → IAM credentials → cross-account / S3 takeover** → `references/ssrf-killchain.md`
8. **HTTP request smuggling → mass session/cookie theft** → `references/request-smuggling.md`
9. **Supply chain: malicious PR / compromised release / build agent** → `references/dependency-confusion.md` § "Build pipeline"
10. **OAuth/SAML response_type or signature bypass → ATO across IdP**

### TIER A ($10K–$20K)
11. **Cache poisoning → stored XSS / session / DoS** → `references/cache-poisoning-deception.md`
12. **Web cache deception leaking auth tokens** → same file
13. **Server-side template injection (Kramdown, Jinja, Smarty, Velocity, Twig, FreeMarker)** → `references/ssti-rce.md`
14. **Java/PHP/Python/.NET unsafe deserialization** → `references/deserialization.md`
15. **File upload to RCE (polyglot, parser confusion, magic bytes, ZIP slip, GhostScript, ImageMagick MSL)** → `references/file-upload-rce.md`
16. **XXE in SOAP/SAML/SVG/DOCX/JPEG XMP/SVG-on-PDF** → `references/xxe-deep.md`
17. **GraphQL batch/alias/depth → DoS, brute-force, info disclosure** → `references/graphql-deep.md`
18. **Race condition on payment / coupon / refund / 2FA / rate limit** → `references/race-conditions.md`
19. **Privilege escalation via role/permission abuse on multi-tenant** → `references/idor-bola-mass-assignment.md`
20. **Subdomain takeover → cookie scope → ATO chain** → `references/subdomain-takeover.md`

### TIER B ($1K–$10K) — Bread and butter
21. IDOR / BOLA on /api/v\*/\*/{id}, GraphQL node(id:...)
22. Mass assignment on PUT/PATCH user/profile/account
23. Open redirect → OAuth code theft
24. Self-XSS → CSRF → stored XSS
25. CORS misconfig leaking auth tokens
26. Session fixation / cookie scoping on sibling subdomain
27. 2FA bypass (race, response manipulation, backup code reuse)
28. SSRF (blind, DNS rebinding, IPv6, URL parser confusion)
29. Reflected XSS in legacy/marketing site → cookie steal on main
30. Path traversal in export/download/zip features

---

## PHASE 4 — EXECUTION RULES

For every candidate vuln:

1. **Reproduce twice.** Different account, different IP, different browser. False positives kill credibility.
2. **Maximize impact before reporting.** A blind SSRF is $500. SSRF→metadata→cloud keys→S3 read→PII is $10K+. Always escalate.
3. **Chain across surfaces.** Subdomain X has reflected XSS. Domain Y sets cookies on `*.target.com`. Combine.
4. **Test rate limits and quotas with care.** Don't break prod. Use minimal payloads to confirm — then stop.
5. **Never exfil real data.** Use marker files / your own accounts / test buckets. Read enough to prove impact, no more.
6. **Capture everything.** Store HTTP requests/responses, screenshots, video. Use Burp Logger/Pro.
7. **Write the report when impact is provable, not before.** Half-impact reports get triaged as low.

---

## PHASE 5 — IMPACT MAXIMIZATION (the $10K multiplier)

Read `references/chaining-impact.md`. Quick mental checklist for every finding:

```
Q1. Can this affect another user (cross-user)?           -> IDOR/BOLA family
Q2. Can this affect another tenant (cross-tenant)?       -> Privilege escalation, big multiplier
Q3. Can this leak credentials/tokens/keys?               -> Secret exposure, big multiplier
Q4. Can this be triggered without auth?                  -> Pre-auth, big multiplier
Q5. Can this be triggered without user interaction?      -> 0-click, big multiplier
Q6. Can this persist (stored)?                           -> Stored XSS, persistent IDOR
Q7. Can this read internal services/cloud metadata?      -> SSRF chain
Q8. Can this read source code or config?                 -> Source disclosure -> harder bugs
Q9. Can this lead to RCE or SQLi?                        -> Critical
Q10. Can this be mass-exploited (batch/race/automation)? -> Mass-impact, big multiplier
```

Each "yes" raises payout tier. Aim for >=3 yeses before submitting.

---

## ROUTING — when to delegate

| Trigger | Delegate to |
|---|---|
| SQL injection signal (errors, time delay, ORDER BY) | `hunt-sqli` |
| XSS sink in DOM/markdown/HTML reflection | `hunt-xss` |
| Heavy JS bundles, source maps, big SPA | `js-endpoint-mining` |
| Broken Logic / business-logic / authz check pattern | `hunt-business-logic` |
| LLM/agent target, system prompt, AI feature | `hunt-llm-ai` |

For everything else — RCE, SSRF, ATO, OAuth, IDOR, upload, XXE, race, smuggling, cache, subdomain takeover, dependency confusion, exposed services, secrets — stay here and use the references below.

---

## REFERENCE INDEX

**Recon & surface**
- `references/recon-killchain.md` — full passive+active recon flow with one-liners
- `references/secrets-recon.md` — GitHub/GitLab/Postman/Docker/CI secret hunting
- `references/subdomain-takeover.md` — full dangling-CNAME provider catalog
- `references/exposed-services.md` — Jenkins, Kubernetes, Zeppelin, Spring Actuator, Drupal, Airflow, Grafana

**Server-side execution**
- `references/rce-archetypes.md` — every RCE archetype seen on H1 ($10K+ ones first)
- `references/ssti-rce.md` — Jinja2, Kramdown, Smarty, Twig, Velocity, FreeMarker, Handlebars, Pug, Mako
- `references/deserialization.md` — Java, PHP (phar/wakeup), .NET, Python, Node (node-serialize), Ruby
- `references/file-upload-rce.md` — polyglot, parser confusion, ImageMagick, GhostScript, ZIP slip, XSLT, ExifTool
- `references/dependency-confusion.md` — npm/pip/RubyGems/Maven/Go substitution, build pipeline RCE

**Server-side request abuse**
- `references/ssrf-killchain.md` — cloud metadata (AWS/GCP/Azure/Alibaba/DO), DNS rebinding, IPv6, parser tricks
- `references/xxe-deep.md` — SOAP, SAML, SVG, DOCX, OOXML, JPEG XMP, blind/OOB extraction

**HTTP layer**
- `references/request-smuggling.md` — CL.TE, TE.CL, TE.TE, h2c, response queue desync
- `references/cache-poisoning-deception.md` — unkeyed input, fat GET, web cache deception
- `references/cors-postmessage.md` — CORS misconfig, postMessage origin abuse

**Authorization & logic**
- `references/idor-bola-mass-assignment.md` — IDOR, BOLA, mass assignment, prototype pollution sinks
- `references/race-conditions.md` — Turbo Intruder, single-packet attack, financial logic
- `references/graphql-deep.md` — introspection, batch, alias, depth, suggestions, IDOR

**Maximization**
- `references/chaining-impact.md` — low->critical recipes from $10K+ H1 reports
- `references/report-writing.md` — H1/Bugcrowd/Intigriti templates, CVSS, impact statements

**Payloads & cheatsheets**
- `payloads/rce-payloads.md`
- `payloads/ssrf-payloads.md`
- `payloads/ssti-payloads.md`
- `payloads/cmd-injection.md`
- `cheatsheets/waf-bypass.md`
- `cheatsheets/oneliners.md` — copy-paste commands per phase
- `cheatsheets/encoding-tricks.md`

---

## QUICK START — when the user says "hunt $TARGET"

1. Confirm scope authorization.
2. Run Phase 1 recon (passive first; ask before going active).
3. Triage findings into the Phase 2 surface table.
4. Prioritize by Phase 3 tier (TIER S → A → B).
5. Pick the top 3 candidates, dig deep with the relevant `references/*.md`.
6. For each candidate, run the Phase 5 impact checklist.
7. Only write the report when >=3 impact answers are "yes".
8. Use `references/report-writing.md` for the submission.

Stay paranoid. Stay scoped. Stack chains. Hunt the $10K+ tier first.
## ROUTING AND BOUNDARY

| route | target |
|---|---|
| after landing | `route-skills` |
| escalate | `escalation-on-landing` |
| prove | `verification-gate` |
| chain | `chain-hunt` |

Planner output: emit the next owner skill and its inputs; never end on a loose note.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `route-skills` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).

# 01 - RECON

42 skills.

| Skill | Purpose |
|---|---|
| `api-recon` | Use when collecting a website's API endpoints and parameter surface: static JS harvest, credentialed-free runtime harvesting, permission-tree recon... |
| `api-spec-recon` | Discover and pull every API specification an estate exposes - OpenAPI/Swagger (live + wayback), GraphQL introspection, gRPC server reflection, Asyn... |
| `asset-harvest` | Aggressive whole-estate asset acquisition, not the apex: CT logs, crt.sh, CertSpotter, OTX, ASN/CIDR, DNS brute, permutations, certificate SANs, PT... |
| `bb-local-toolkit` | Use the full bug bounty workflow when you also need the local path of a tool, wordlist, or clone (SecLists, jhaddix, ffuf, dalfox, ghauri, truffleh... |
| `bbot-recon` | Invoke this skill when a hunt task needs breadth-first recon on an authorized target: subdomain enumeration, subdomain-takeover surface, archived U... |
| `browse-browser` | Drive the operator's real browser through the browse MCP server: navigate, snapshot, click, fill, type, select, screenshot, eval, tabs and handoff.... |
| `caido-traffic` | Capture, read and replay HTTP traffic through the headless Caido instance (127.0.0.1:8081) without a human opening a proxy UI. Use when a test need... |
| `cloud-recon` | Discover the target's cloud storage and static hosting: S3, GCS, Azure Blob, DigitalOcean Spaces, Backblaze, R2 and Firebase Storage, from brand/su... |
| `code-leak-recon` | Mine public code and package registries for the target's internals: GitHub orgs/users/gists, npm/PyPI/RubyGems/Maven/Go namespaces, Docker Hub and... |
| `content-discovery` | Find the files nobody links: directories, backups, config and source leftovers, admin panels and virtual hosts on every live host, with a calibrate... |
| `estate-discovery` | Step 0 of every campaign: turn the scope file into the full target estate before any other skill runs. Parses the scope contract, builds the compan... |
| `graphql-ws-grpc-recon` | Map the non-REST API surface: GraphQL (introspection, schema from JS operations, field suggestions), WebSocket endpoints (handshake, subprotocols,... |
| `historical-sweep` | Historical and archived asset sweep across every related root, not just the main domain: aliases, parent company, subsidiaries, acquisitions and br... |
| `host-coverage` | Aggressive completeness audit that proves NO host was skipped: per-host CT recursion, wildcard algebra, SAN mining, PTR/vhost/port surface, origin... |
| `hub-lead-nodes` | The hub/leads engine that runs every 5 test rounds and is called at every skill handoff. Aggregates every lead from every source (subagent/worker l... |
| `hunt-metrics-exposure` | Hunt public /metrics, /health, and actuator endpoints leaking AI usage, DB pools, and operational intelligence. |
| `hunt-shadow-api` | Hunt shadow / zombie / undocumented API surface (OWASP API9 Improper Inventory Management) — enumerate the full API version history (v1/v2/beta/leg... |
| `info-disclosure` | Aggressive sensitive-data exposure hunt across every host: VCS repos, sourcemaps, backups, env files, CI/IaC, debug and actuator endpoints, API doc... |
| `js-bundle-diffing` | Diff historical against live JavaScript bundles to recover endpoint, parameter, header and GraphQL drift: routes that left the UI but still exist s... |
| `js-deobfuscation` | Aggressive source recovery from every bundle: eight-rung sourcemap ladder, webpack/vite/rollup unpacking, beautify, AST rename, string-table extrac... |
| `js-endpoint-mining` | Aggressive recursive mining of every JS bundle on every host: endpoints, route strings, parameters, GraphQL operations, websocket and cloud URLs, s... |
| `mobile-recon` | Recon for mobile and desktop apps, not just the web. Acquire Android APK / iOS IPA / desktop bundle, decompile, and mine the API surface (base URLs... |
| `osint-footprint` | Aggressive company, personnel and breach footprint: subsidiary and domain graph, email-pattern discovery, employee and username enumeration, docume... |
| `playwright-cli` | Automate browser interactions with playwright-cli: navigate, snapshot, click, fill, sessions, storage state, tracing, video and request mocking; he... |
| `recon-ai-llm` | Map the AI/LLM integration surface: model endpoints (OpenAI/Anthropic/self-hosted), API keys in JS/APK/config, chat/completion/embedding/assistant... |
| `recon-binary-apps` | Acquire and mine EVERY binary app surface - Android APK, iOS IPA, desktop (Electron/Tauri/native). Decompile, extract base URLs, API paths, deeplin... |
| `recon-injection-mapping` | Map every injection-candidate endpoint and input BEFORE class hunts run: params, JSON body fields, headers, cookies, path segments, file/XML/templa... |
| `recon-ledger` | Per-host and per-asset reconnaissance coverage ledger: sources tried, assets found, endpoints discovered, what remains untested, and the closure co... |
| `recon-oauth-dcr` | Map OAuth/OIDC client-registration (DCR) and client surface: authorization-server metadata, dynamic client registration endpoint, redirect_uri vali... |
| `recon-push-notifications` | Map the push/notification surface: FCM/APNs/OneSignal/WonderPush keys and sender IDs, push token registration endpoints, topic/subscription APIs, n... |
| `recon-scope-triage` | Triage ASM/recon output for ownership before testing — separate the target's real assets from namespace-collision noise. Automated recon keyword-ma... |
| `recon-secrets-config` | Hunt high-value secret/config/data leaks that other skills skim: .env, .config, config.json, .db/.sqlite/.sql, .git, backups, terraform state, JWKS... |
| `redteam-mindset` | Red-team operator discipline — the mindset corrections that separate offensive testing from defensive WAPT. Built from authorized red-team work whe... |
| `regression-hunting` | Use when re-testing a target you've hunted before, on a retainer/continuous-scope program, or any time the question is "what changed since last tim... |
| `scope-policy` | Ingest a scope or policy file and turn it into a deterministic engagement contract: in-scope assets, out-of-scope assets and paths, seeds, excluded... |
| `scopesentry` | Manage the security scanning platform (projects, tasks, templates, assets, nodes) through the ScopeSentry MCP. Invoke this skill when the task need... |
| `supply-chain-attack-recon` | External recon for software supply-chain attack surface — package-namespace squatting candidates, dependency-confusion vulnerabilities, GitHub Acti... |
| `takeover-recon` | Find dangling DNS that can be claimed: CNAME/NS/MX records pointing at deprovisioned third-party services, with provider fingerprint matching and c... |
| `tech-cve-triage` | Turn disclosed product versions into ranked CVE leads without exploiting anything: collect versions from headers, JS, health endpoints, sourcemaps,... |
| `url-js-harvest` | Aggressive recursive URL and JavaScript discovery across EVERY host and port: archives, live crawl with JS execution, sitemap/robots/well-known, fo... |
| `url-normalization` | Aggressive URL canonicalization and parameter-surface mapping at every recursion round: role split, socket preservation, parameter typing, path tem... |
| `visual-tech-recon` | Fingerprint the surface visually and by stack: httpx tech-detect + whatweb stack, gowitness/aquatone screenshots clustered into app families, favic... |

# AIYZEN skill categories and full skill list

AIYZEN ships **207 skills** in **6 categories**:

| # | Category | Skills | What it covers |
|---|---|---|---|
| 1 | **Recon and surface** (`recon`) | 42 | Map the estate before testing. |
| 2 | **Testing** (`testing`) | 93 | Every vulnerability class hunt. |
| 3 | **Findings, escalation, chain, kill** (`findings`) | 13 | Turn results into proven impact and kills. |
| 4 | **Reporting and hostile gate** (`reporting`) | 13 | Base report, platform fields, hostile gate. |
| 5 | **Orchestration** (`orchestration`) | 10 | Loop, roles, dispatch, category-loop. |
| 6 | **Hub, memory and tooling** (`hub-tooling`) | 36 | Graph hub, notes, capture tooling. |
| | **Total** | **207** | |

## Recon and surface (42)

Map the estate before testing.

Entry point: `asset-harvest`

| Skill | Purpose |
|---|---|
| [`api-recon`](../skills/api-recon/SKILL.md) | Use when collecting a website's API endpoints and parameter surface: static JS harvest, credentialed-free runtime harvesting, permission-tree reconstruction and the merged API r... |
| [`api-spec-recon`](../skills/api-spec-recon/SKILL.md) | Discover and pull every API specification an estate exposes - OpenAPI/Swagger (live + wayback), GraphQL introspection, gRPC server reflection, AsyncAPI for websockets - then dif... |
| [`asset-harvest`](../skills/asset-harvest/SKILL.md) | Aggressive whole-estate asset acquisition, not the apex: CT logs, crt.sh, CertSpotter, OTX, ASN/CIDR, DNS brute, permutations, certificate SANs, PTR, vhosts, JS-derived hosts, O... |
| [`bb-local-toolkit`](../skills/bb-local-toolkit/SKILL.md) | Use the full bug bounty workflow when you also need the local path of a tool, wordlist, or clone (SecLists, jhaddix, ffuf, dalfox, ghauri, trufflehog). |
| [`bbot-recon`](../skills/bbot-recon/SKILL.md) | Invoke this skill when a hunt task needs breadth-first recon on an authorized target: subdomain enumeration, subdomain-takeover surface, archived URLs, parameter mining, IP/ASN... |
| [`browse-browser`](../skills/browse-browser/SKILL.md) | Drive the operator's real browser through the browse MCP server: navigate, snapshot, click, fill, type, select, screenshot, eval, tabs and handoff. |
| [`caido-traffic`](../skills/caido-traffic/SKILL.md) | Capture, read and replay HTTP traffic through the headless Caido instance (127.0.0.1:8081) without a human opening a proxy UI. |
| [`cloud-recon`](../skills/cloud-recon/SKILL.md) | Discover the target's cloud storage and static hosting: S3, GCS, Azure Blob, DigitalOcean Spaces, Backblaze, R2 and Firebase Storage, from brand/subdomain permutations and JS/co... |
| [`code-leak-recon`](../skills/code-leak-recon/SKILL.md) | Mine public code and package registries for the target's internals: GitHub orgs/users/gists, npm/PyPI/RubyGems/Maven/Go namespaces, Docker Hub and GHCR images, Postman workspaces. |
| [`content-discovery`](../skills/content-discovery/SKILL.md) | Find the files nobody links: directories, backups, config and source leftovers, admin panels and virtual hosts on every live host, with a calibrated 404 baseline so a soft-404 o... |
| [`estate-discovery`](../skills/estate-discovery/SKILL.md) | Step 0 of every campaign: turn the scope file into the full target estate before any other skill runs. |
| [`graphql-ws-grpc-recon`](../skills/graphql-ws-grpc-recon/SKILL.md) | Map the non-REST API surface: GraphQL (introspection, schema from JS operations, field suggestions), WebSocket endpoints (handshake, subprotocols, message schemas), and gRPC (se... |
| [`historical-sweep`](../skills/historical-sweep/SKILL.md) | Historical and archived asset sweep across every related root, not just the main domain: aliases, parent company, subsidiaries, acquisitions and brand domains are all swept for... |
| [`host-coverage`](../skills/host-coverage/SKILL.md) | Aggressive completeness audit that proves NO host was skipped: per-host CT recursion, wildcard algebra, SAN mining, PTR/vhost/port surface, origin discovery, disposition ledger... |
| [`hub-lead-nodes`](../skills/hub-lead-nodes/SKILL.md) | The hub/leads engine that runs every 5 test rounds and is called at every skill handoff. |
| [`hunt-metrics-exposure`](../skills/hunt-metrics-exposure/SKILL.md) | Hunt public /metrics, /health, and actuator endpoints leaking AI usage, DB pools, and operational intelligence. |
| [`hunt-shadow-api`](../skills/hunt-shadow-api/SKILL.md) | Hunt shadow / zombie / undocumented API surface (OWASP API9 Improper Inventory Management) — enumerate the full API version history (v1/v2/beta/legacy paths, header- and subdoma... |
| [`info-disclosure`](../skills/info-disclosure/SKILL.md) | Aggressive sensitive-data exposure hunt across every host: VCS repos, sourcemaps, backups, env files, CI/IaC, debug and actuator endpoints, API docs, directory listings, logs, c... |
| [`js-bundle-diffing`](../skills/js-bundle-diffing/SKILL.md) | Diff historical against live JavaScript bundles to recover endpoint, parameter, header and GraphQL drift: routes that left the UI but still exist server-side (zombies), dropped... |
| [`js-deobfuscation`](../skills/js-deobfuscation/SKILL.md) | Aggressive source recovery from every bundle: eight-rung sourcemap ladder, webpack/vite/rollup unpacking, beautify, AST rename, string-table extraction, chunk-graph recursion, d... |
| [`js-endpoint-mining`](../skills/js-endpoint-mining/SKILL.md) | Aggressive recursive mining of every JS bundle on every host: endpoints, route strings, parameters, GraphQL operations, websocket and cloud URLs, source maps, secrets with live... |
| [`mobile-recon`](../skills/mobile-recon/SKILL.md) | Recon for mobile and desktop apps, not just the web. |
| [`osint-footprint`](../skills/osint-footprint/SKILL.md) | Aggressive company, personnel and breach footprint: subsidiary and domain graph, email-pattern discovery, employee and username enumeration, document metadata, code-repo and clo... |
| [`playwright-cli`](../skills/playwright-cli/SKILL.md) | Automate browser interactions with playwright-cli: navigate, snapshot, click, fill, sessions, storage state, tracing, video and request mocking; headless scripted browser work t... |
| [`recon-ai-llm`](../skills/recon-ai-llm/SKILL.md) | Map the AI/LLM integration surface: model endpoints (OpenAI/Anthropic/self-hosted), API keys in JS/APK/config, chat/completion/embedding/assistant paths, MCP servers, RAG/vector... |
| [`recon-binary-apps`](../skills/recon-binary-apps/SKILL.md) | Acquire and mine EVERY binary app surface - Android APK, iOS IPA, desktop (Electron/Tauri/native). |
| [`recon-injection-mapping`](../skills/recon-injection-mapping/SKILL.md) | Map every injection-candidate endpoint and input BEFORE class hunts run: params, JSON body fields, headers, cookies, path segments, file/XML/template inputs, and where each reac... |
| [`recon-ledger`](../skills/recon-ledger/SKILL.md) | Per-host and per-asset reconnaissance coverage ledger: sources tried, assets found, endpoints discovered, what remains untested, and the closure condition. |
| [`recon-oauth-dcr`](../skills/recon-oauth-dcr/SKILL.md) | Map OAuth/OIDC client-registration (DCR) and client surface: authorization-server metadata, dynamic client registration endpoint, redirect_uri validation behaviour, scope catalo... |
| [`recon-push-notifications`](../skills/recon-push-notifications/SKILL.md) | Map the push/notification surface: FCM/APNs/OneSignal/WonderPush keys and sender IDs, push token registration endpoints, topic/subscription APIs, notification payload deep-links... |
| [`recon-scope-triage`](../skills/recon-scope-triage/SKILL.md) | Triage ASM/recon output for ownership before testing — separate the target's real assets from namespace-collision noise. |
| [`recon-secrets-config`](../skills/recon-secrets-config/SKILL.md) | Hunt high-value secret/config/data leaks that other skills skim: .env, .config, config.json, .db/.sqlite/.sql, .git, backups, terraform state, JWKS, service-account JSON, key ma... |
| [`redteam-mindset`](../skills/redteam-mindset/SKILL.md) | Red-team operator discipline — the mindset corrections that separate offensive testing from defensive WAPT. |
| [`regression-hunting`](../skills/regression-hunting/SKILL.md) | Use when re-testing a target you've hunted before, on a retainer/continuous-scope program, or any time the question is "what changed since last time?" rather than "what's here?". |
| [`scope-policy`](../skills/scope-policy/SKILL.md) | Ingest a scope or policy file and turn it into a deterministic engagement contract: in-scope assets, out-of-scope assets and paths, seeds, excluded bug classes, method and rate... |
| [`scopesentry`](../skills/scopesentry/SKILL.md) | Manage the security scanning platform (projects, tasks, templates, assets, nodes) through the ScopeSentry MCP. |
| [`supply-chain-attack-recon`](../skills/supply-chain-attack-recon/SKILL.md) | External recon for software supply-chain attack surface — package-namespace squatting candidates, dependency-confusion vulnerabilities, GitHub Actions injection openings, contai... |
| [`takeover-recon`](../skills/takeover-recon/SKILL.md) | Find dangling DNS that can be claimed: CNAME/NS/MX records pointing at deprovisioned third-party services, with provider fingerprint matching and claim-proof discipline (never c... |
| [`tech-cve-triage`](../skills/tech-cve-triage/SKILL.md) | Turn disclosed product versions into ranked CVE leads without exploiting anything: collect versions from headers, JS, health endpoints, sourcemaps, mobile and error pages, map t... |
| [`url-js-harvest`](../skills/url-js-harvest/SKILL.md) | Aggressive recursive URL and JavaScript discovery across EVERY host and port: archives, live crawl with JS execution, sitemap/robots/well-known, forms, websockets, API docs, pat... |
| [`url-normalization`](../skills/url-normalization/SKILL.md) | Aggressive URL canonicalization and parameter-surface mapping at every recursion round: role split, socket preservation, parameter typing, path templating, injectable-parameter... |
| [`visual-tech-recon`](../skills/visual-tech-recon/SKILL.md) | Fingerprint the surface visually and by stack: httpx tech-detect + whatweb stack, gowitness/aquatone screenshots clustered into app families, favicon-hash + Shodan/Censys origin... |

## Testing (93)

Every vulnerability class hunt.

Entry point: `test-matrix`

| Skill | Purpose |
|---|---|
| [`401-403-bypass`](../skills/401-403-bypass/SKILL.md) | Use when protected HTTP routes return 401 or 403. |
| [`api-security`](../skills/api-security/SKILL.md) | Invoke this skill when the task is authorized offensive testing of a REST, GraphQL, WebSocket, or SOAP API beyond recon: authentication and authorization flaws (BOLA, IDOR, BFLA... |
| [`codeaudit`](../skills/codeaudit/SKILL.md) | Invoke this skill when the task is a white-box audit of source code the operator provided or fetched (a plugin, an application, a repository). |
| [`edr-bypass-re`](../skills/edr-bypass-re/SKILL.md) | Invoke this skill for authorized adversary-simulation work that must understand and evaluate endpoint defense telemetry: mapping what an EDR or AV actually monitors (user-mode h... |
| [`hunt-ai-surface`](../skills/hunt-ai-surface/SKILL.md) | Exploit the AI integration surface found by recon-ai-llm: provider key abuse/quota, model endpoint open access, RAG/vector tenant IDOR, tool/function-call injection, SSE stream... |
| [`hunt-api-misconfig`](../skills/hunt-api-misconfig/SKILL.md) | Hunt API security misconfiguration — mass assignment, prototype pollution, HTTP verb tampering. |
| [`hunt-aspnet`](../skills/hunt-aspnet/SKILL.md) | Hunt ASP.NET-specific surface — ViewState deserialization (signed-only vs encrypted), machineKey recovery, dual-parser MAC-bypass anti-pattern, request-validator bypass, trace.a... |
| [`hunt-ato`](../skills/hunt-ato/SKILL.md) | Hunt account takeover taxonomy — 9 distinct paths to ATO, plus chains. |
| [`hunt-auth-bypass`](../skills/hunt-auth-bypass/SKILL.md) | Hunting skill for auth bypass vulnerabilities. |
| [`hunt-binary-apps`](../skills/hunt-binary-apps/SKILL.md) | Exploit binary app surfaces recovered by recon-binary-apps: exported Android components + intent injection, iOS URL schemes/universal links, WebView bridges, deep-link auth bypa... |
| [`hunt-brute-force`](../skills/hunt-brute-force/SKILL.md) | Hunt Missing/Weak Rate Limiting — login brute force, OTP/2FA brute force (10^6 keyspace), password-reset-token brute, credential stuffing, username/email enumeration via error-s... |
| [`hunt-business-logic`](../skills/hunt-business-logic/SKILL.md) | Hunting skill for business logic vulnerabilities. |
| [`hunt-cache-deception`](../skills/hunt-cache-deception/SKILL.md) | Hunt web cache deception where a private authenticated response is cached under a static-looking path and served to an unauthenticated user. |
| [`hunt-cache-poison`](../skills/hunt-cache-poison/SKILL.md) | Hunting skill for cache poison vulnerabilities. |
| [`hunt-captcha-bypass`](../skills/hunt-captcha-bypass/SKILL.md) | Hunt CAPTCHA Bypass — 6 distinct patterns: (1) CAPTCHA field simply omitted from the request (server-side validation absent), (2) CAPTCHA token replayed from a solved challenge... |
| [`hunt-cicd`](../skills/hunt-cicd/SKILL.md) | Hunt CI/CD pipeline vulnerabilities — GitHub Actions workflow injection (pull_request_target Pwnrequest + ${{ }}-into-shell), self-hosted runner poisoning, OIDC trust-policy abu... |
| [`hunt-clickjacking`](../skills/hunt-clickjacking/SKILL.md) | Hunt Clickjacking — missing X-Frame-Options / CSP frame-ancestors lets an attacker embed the target page in an invisible iframe and trick victims into clicking buttons they cann... |
| [`hunt-client-desync`](../skills/hunt-client-desync/SKILL.md) | Hunt client-side desync (CSD) where a browser reuses a connection after a request the server parses differently. |
| [`hunt-cloud-misconfig`](../skills/hunt-cloud-misconfig/SKILL.md) | Hunt cloud / infrastructure misconfigurations. |
| [`hunt-cors`](../skills/hunt-cors/SKILL.md) | Hunt CORS Misconfiguration — origin-reflection with credentials, null-origin trust, subdomain-regex bypass (unanchored vs unescaped-dot vs prefix-only), pre-flight (OPTIONS) gat... |
| [`hunt-crlf`](../skills/hunt-crlf/SKILL.md) | Hunt CRLF injection and HTTP response splitting in redirects, headers, filenames, cookies and email fields. |
| [`hunt-csrf`](../skills/hunt-csrf/SKILL.md) | Hunting skill for csrf vulnerabilities. |
| [`hunt-css-injection`](../skills/hunt-css-injection/SKILL.md) | Hunt CSS injection where HTML is injectable but scripts are blocked. |
| [`hunt-csv-injection`](../skills/hunt-csv-injection/SKILL.md) | Hunt spreadsheet formula injection in CSV, XLSX and PDF exports. |
| [`hunt-dependency-confusion`](../skills/hunt-dependency-confusion/SKILL.md) | Hunt dependency confusion and supply-chain takeover against a target's public package namespaces: npm/PyPI/Gem/Docker namespace squatting, internal-package-name discovery, typos... |
| [`hunt-deserialization`](../skills/hunt-deserialization/SKILL.md) | Hunt Insecure Deserialization — Java gadget chains (ysoserial), PHP object injection (phpggc), Python pickle RCE, .NET BinaryFormatter, Ruby Marshal.load, JNDI/Log4Shell. |
| [`hunt-desktop-app`](../skills/hunt-desktop-app/SKILL.md) | Hunt Electron/Tauri/native desktop apps: asar unpack, preload/IPC bridge abuse, contextIsolation/nodeIntegration misconfig, custom protocol handlers, auto-updater hijack, and lo... |
| [`hunt-dom`](../skills/hunt-dom/SKILL.md) | Hunt client-side DOM vulnerabilities — DOM Clobbering (overwrite JS globals via HTML injection), PostMessage hijacking (missing origin check), Service Worker abuse (intercept re... |
| [`hunt-email-injection`](../skills/hunt-email-injection/SKILL.md) | Hunt email header injection in contact, invite, reset, support and share forms. |
| [`hunt-exceptional-conditions`](../skills/hunt-exceptional-conditions/SKILL.md) | Hunt mishandling of exceptional conditions — feed an endpoint malformed/unexpected input (wrong type, broken JSON, oversized field, null byte) and make it fail OPEN or leak inte... |
| [`hunt-file-upload`](../skills/hunt-file-upload/SKILL.md) | Hunt file upload bugs — RCE via webshell, XSS via SVG/HTML, SSRF via XXE in DOCX, path traversal via filename. |
| [`hunt-fintech-graphql`](../skills/hunt-fintech-graphql/SKILL.md) | Hunt fintech-specific GraphQL vulnerabilities: money-movement mutations (transfers, redemptions, withdrawals, card top-ups), ledger/balance/portfolio query IDOR, decimal-precisi... |
| [`hunt-firebase`](../skills/hunt-firebase/SKILL.md) | Hunt Firebase / Firestore / GCP exploitation — Firebase API key discovery in JS bundles, anonymous auth via signUp endpoint, Firestore collection enumeration with anon key, Real... |
| [`hunt-forgot-password`](../skills/hunt-forgot-password/SKILL.md) | Hunt Forgot Password / Account Recovery Authentication Flaws — 5 distinct patterns: (1) username enumeration via different responses for valid vs invalid email, (2) reset token... |
| [`hunt-graphql`](../skills/hunt-graphql/SKILL.md) | Hunting skill for graphql vulnerabilities. |
| [`hunt-grpc`](../skills/hunt-grpc/SKILL.md) | Hunt gRPC vulnerabilities — server reflection enabled (enumerate all services/methods), missing authentication / metadata-stripping on internal endpoints, plaintext gRPC over HT... |
| [`hunt-host-header`](../skills/hunt-host-header/SKILL.md) | Hunt Host Header Injection — password reset poisoning → ATO, web cache poisoning via unkeyed Host/X-Forwarded-Host, routing-based SSRF (Host picks upstream → cloud metadata/inte... |
| [`hunt-hpp`](../skills/hunt-hpp/SKILL.md) | Hunt HTTP parameter pollution across query, body, headers and path. |
| [`hunt-html-injection`](../skills/hunt-html-injection/SKILL.md) | Hunt HTML Injection — user-supplied input is rendered as raw HTML in the response without sanitisation, allowing an attacker to inject arbitrary HTML tags (but not necessarily J... |
| [`hunt-http-smuggling`](../skills/hunt-http-smuggling/SKILL.md) | Hunt HTTP request smuggling (CL.TE, TE.CL, H2.CL, H2.TE). |
| [`hunt-idor`](../skills/hunt-idor/SKILL.md) | Hunting skill for idor vulnerabilities. |
| [`hunt-jwt-crypto`](../skills/hunt-jwt-crypto/SKILL.md) | Hunt JWT cryptographic failures — alg:none signature-stripping and RS256→HS256 key-confusion that let an attacker forge a token for any identity (e.g. |
| [`hunt-k8s`](../skills/hunt-k8s/SKILL.md) | Hunt Kubernetes & Docker — API anonymous access, kubelet 10250 exec (SPDY/WebSocket, NOT plain POST) and the simpler /run primitive, etcd 2379 unauth, dashboard skip-login, RBAC... |
| [`hunt-laravel`](../skills/hunt-laravel/SKILL.md) | Hunt Laravel specific vulnerabilities — Debug mode leakage (APP_DEBUG=true exposes full stack trace + env vars), Laravel Telescope/Horizon dashboard unauthorized access, Ignitio... |
| [`hunt-ldap`](../skills/hunt-ldap/SKILL.md) | Hunt LDAP Injection and XPath Injection — authentication bypass, blind char-by-char attribute exfiltration, AD user/group enumeration, XML-store XPath bypass. |
| [`hunt-lfi`](../skills/hunt-lfi/SKILL.md) | Hunt Local File Inclusion (LFI), Remote File Inclusion (RFI), and Path Traversal — /etc/passwd read, log poisoning → RCE, PHP filter-chain RCE (no upload needed), php:// / data:... |
| [`hunt-llm-ai`](../skills/hunt-llm-ai/SKILL.md) | Hunt LLM/AI feature bugs — prompt injection, indirect injection, exfiltration via tool-use/markdown, ASCII smuggling, agentic AI security (OWASP Agentic Apps 2026, ASI01-ASI10). |
| [`hunt-mass-assignment`](../skills/hunt-mass-assignment/SKILL.md) | Hunt mass assignment via sensitive field injection and ORM framework exploitation. |
| [`hunt-mcp-security`](../skills/hunt-mcp-security/SKILL.md) | Hunt Model Context Protocol (MCP) vulnerabilities in AI-tool integration systems. |
| [`hunt-mfa-bypass`](../skills/hunt-mfa-bypass/SKILL.md) | Hunt MFA / 2FA bypass — 7 distinct patterns. |
| [`hunt-mobile-api`](../skills/hunt-mobile-api/SKILL.md) | Hunt the mobile-only API surface (iapi /api/internal, MFA families, session/transfer, device binding, step-up, app-attest) for BOLA, auth-ordering, MFA bypass and token exchange. |
| [`hunt-nestjs`](../skills/hunt-nestjs/SKILL.md) | Hunt NestJS-specific vulnerabilities: guard bypass, decorator gaps, and microservice auth drift. |
| [`hunt-nextjs`](../skills/hunt-nextjs/SKILL.md) | Hunt Next.js specific vulnerabilities — Server Actions arbitrary function execution, Middleware auth bypass via static asset paths, ISR cache poisoning, Image Optimization SSRF... |
| [`hunt-nodejs`](../skills/hunt-nodejs/SKILL.md) | Hunt Node.js specific vulnerabilities — Prototype Pollution → RCE chains (lodash/merge/assign), Express trust proxy misconfiguration, child_process/eval injection, template engi... |
| [`hunt-nosqli`](../skills/hunt-nosqli/SKILL.md) | Hunt NoSQL Injection — MongoDB operator injection ($where, $regex, $gt, $ne), CouchDB, Redis command injection, auth bypass via NoSQLi, data dump. |
| [`hunt-ntlm-info`](../skills/hunt-ntlm-info/SKILL.md) | Hunt NTLM/Negotiate information disclosure on internet-reachable IIS/SharePoint/Exchange. |
| [`hunt-oauth`](../skills/hunt-oauth/SKILL.md) | Hunting skill for oauth vulnerabilities. |
| [`hunt-oauth-dcr`](../skills/hunt-oauth-dcr/SKILL.md) | Exploit OAuth dynamic client registration and client trust: anonymous client+secret issuance, permissive redirect_uri (userinfo/wildcard/custom-scheme), over-broad default scope... |
| [`hunt-open-redirect`](../skills/hunt-open-redirect/SKILL.md) | Hunt Open Redirect — all types including low-impact, chained to OAuth token theft → ATO, phishing chains. |
| [`hunt-padding-oracle`](../skills/hunt-padding-oracle/SKILL.md) | Hunt padding-oracle and crypto-misuse bugs: CBC padding oracles that let an attacker decrypt AND forge cookies/tokens/state without the key, ECB block repetition, static IVs, we... |
| [`hunt-prototype-pollution`](../skills/hunt-prototype-pollution/SKILL.md) | Hunt client-side and server-side prototype pollution for XSS, auth bypass, and RCE. |
| [`hunt-push-notifications`](../skills/hunt-push-notifications/SKILL.md) | Exploit the push/notification surface: spoof notifications with leaked FCM/APNs keys, capture/verify push tokens, subscribe to arbitrary topics (mass push), abuse notification d... |
| [`hunt-race-condition`](../skills/hunt-race-condition/SKILL.md) | Hunting skill for race condition vulnerabilities. |
| [`hunt-rag-vector`](../skills/hunt-rag-vector/SKILL.md) | Hunt vector-store / embedding-layer weaknesses in RAG pipelines (OWASP LLM08 Vector and Embedding Weaknesses) — persistent corpus poisoning that survives across sessions and use... |
| [`hunt-rce`](../skills/hunt-rce/SKILL.md) | Hunt RCE, including the file-write-to-execution path: sweep the whole corpus (historical-sweep, recon, upload/export features and the Obsidian hub) for every file-write candidat... |
| [`hunt-saml`](../skills/hunt-saml/SKILL.md) | Hunt SAML / SSO attacks. |
| [`hunt-schema-enumeration`](../skills/hunt-schema-enumeration/SKILL.md) | Enumerate hidden tables, fields, and endpoints via API error hints. |
| [`hunt-secrets-config`](../skills/hunt-secrets-config/SKILL.md) | Exploit leaked secrets/config/data: turn a found .env/config.json/.db/service-account/JWKS/terraform-state into demonstrated access. |
| [`hunt-session`](../skills/hunt-session/SKILL.md) | Hunt Session Management vulnerabilities — session fixation (no regeneration on login), insufficient invalidation on logout / password-change / email-change, predictable or low-e... |
| [`hunt-sharepoint`](../skills/hunt-sharepoint/SKILL.md) | Hunt Microsoft SharePoint Server (2013/2016/2019/Subscription Edition) on-prem farms — anonymous endpoint enumeration, version disclosure, legacy SOAP login bypass (Authenticati... |
| [`hunt-springboot`](../skills/hunt-springboot/SKILL.md) | Hunt Spring Boot specific vulnerabilities — Actuator endpoints (heapdump, env, loggers, mappings, shutdown), Spring Expression Language (SpEL) injection → RCE, H2 console RCE, J... |
| [`hunt-sqli`](../skills/hunt-sqli/SKILL.md) | Hunting skill for sqli vulnerabilities. |
| [`hunt-ssrf`](../skills/hunt-ssrf/SKILL.md) | Hunting skill for ssrf vulnerabilities. |
| [`hunt-ssti`](../skills/hunt-ssti/SKILL.md) | Hunt server-side template injection (SSTI) across Jinja2 (Flask/Django), Twig (Symfony), Freemarker (Java), ERB (Rails), Spring, Velocity, Mako, Thymeleaf, Smarty. |
| [`hunt-subdomain`](../skills/hunt-subdomain/SKILL.md) | Hunting skill for subdomain takeover vulnerabilities. |
| [`hunt-supabase`](../skills/hunt-supabase/SKILL.md) | Hunt Supabase exploitation — Supabase anon key discovery in JS bundles, REST API table enumeration with anon key, Row Level Security (RLS) bypass via missing organization_id che... |
| [`hunt-tls-network`](../skills/hunt-tls-network/SKILL.md) | Hunt TLS/SSL and DNS misconfigurations — missing HSTS (downgrade attack), weak cipher suites, expired/invalid certificates, mTLS bypass, missing SPF/DKIM/DMARC (email spoofing),... |
| [`hunt-variant`](../skills/hunt-variant/SKILL.md) | Variant analysis: once one bug is confirmed, hunt the same shape everywhere before moving on. |
| [`hunt-webhook`](../skills/hunt-webhook/SKILL.md) | Hunt inbound and outbound webhook weaknesses: missing signature, weak or replayable signature, timestamp gaps, SSRF via callback URL, event injection, cross-tenant delivery and... |
| [`hunt-websocket`](../skills/hunt-websocket/SKILL.md) | Hunt WebSocket vulnerabilities — Cross-Site WebSocket Hijacking (CSWSH), missing/weak Origin validation on the WS handshake, no per-message authentication, message tampering, so... |
| [`hunt-wordpress`](../skills/hunt-wordpress/SKILL.md) | Use when an authorized target exposes WordPress core, plugin, theme, REST, or XML-RPC behavior. |
| [`hunt-write-gap`](../skills/hunt-write-gap/SKILL.md) | Hunt read-protected write-gaping endpoints. |
| [`hunt-xpath`](../skills/hunt-xpath/SKILL.md) | Hunt XPath injection in XML-backed search, login, SOAP and query endpoints. |
| [`hunt-xs-leak`](../skills/hunt-xs-leak/SKILL.md) | Hunt cross-site leaks (XS-Leaks) that infer another user's state without reading the response. |
| [`hunt-xss`](../skills/hunt-xss/SKILL.md) | Hunting skill for xss vulnerabilities. |
| [`hunt-xxe`](../skills/hunt-xxe/SKILL.md) | Hunting skill for xxe vulnerabilities. |
| [`llm-redteam`](../skills/llm-redteam/SKILL.md) | Pointer only. |
| [`mcp-server-audit`](../skills/mcp-server-audit/SKILL.md) | Pointer only. |
| [`patch-diff`](../skills/patch-diff/SKILL.md) | Invoke this skill when the task is recovering a vulnerability from a vendor fix: a CVE with a patch but no public PoC, Patch Tuesday triage, a distribution backport gap, or a cl... |
| [`php2shell`](../skills/php2shell/SKILL.md) | Invoke this skill when a task holds an LFI/file-inclusion finding on a PHP target (or needs to assess one) and the target may run PHP 5.4-8.5.11 with default session.upload_prog... |
| [`security-arsenal`](../skills/security-arsenal/SKILL.md) | Security payloads, bypass tables, wordlists, gf pattern names, always-rejected bug list, and conditionally-valid-with-chain table. |
| [`test-matrix`](../skills/test-matrix/SKILL.md) | Per-host, per-vulnerability-class test coverage matrix. |
| [`web2-vuln-classes`](../skills/web2-vuln-classes/SKILL.md) | Complete reference for 26 web2 bug classes with root causes, detection patterns, bypass tables, exploit techniques, and real paid examples. |

## Findings, escalation, chain, kill (13)

Turn results into proven impact and kills.

Entry point: `escalation-on-landing`

| Skill | Purpose |
|---|---|
| [`chain-hunt`](../skills/chain-hunt/SKILL.md) | Build, test and score attack chains from confirmed findings. |
| [`escalation-attempts`](../skills/escalation-attempts/SKILL.md) | Log and drive every escalation attempt for a finding so low and medium bugs are pushed toward their strongest reachable impact before the report. |
| [`escalation-ladders`](../skills/escalation-ladders/SKILL.md) | Pointer only. |
| [`escalation-on-landing`](../skills/escalation-on-landing/SKILL.md) | The single source for escalation. |
| [`escalation-thinking`](../skills/escalation-thinking/SKILL.md) | Force the engine to THINK about weak findings again and again. |
| [`expansion-loop`](../skills/expansion-loop/SKILL.md) | Aggressive campaign orchestrator that refuses surface-level testing: breadth x depth frontier state machine, 21-cell per-host matrix, mandatory vertical (anon-user-admin-tenant)... |
| [`impact-first`](../skills/impact-first/SKILL.md) | Quality over quantity doctrine for the whole engine. |
| [`kill-shot`](../skills/kill-shot/SKILL.md) | Pointer only. |
| [`total-kill`](../skills/total-kill/SKILL.md) | The kill engine. |
| [`triage-audit`](../skills/triage-audit/SKILL.md) | Final audit of the finding set before reporting: deduplicates, ranks, checks scope and policy, confirms evidence, sanity-checks severity, and decides the ready set. |
| [`triage-validation`](../skills/triage-validation/SKILL.md) | Finding validation before writing any report — 7-Question Gate (all 7 questions), 4 pre-submission gates, always-rejected list, conditionally valid with chain table, CVSS 3.1 qu... |
| [`verification-gate`](../skills/verification-gate/SKILL.md) | Formal proof gate before a finding is reported. |
| [`what-did-imiss`](../skills/what-did-imiss/SKILL.md) | Adversarial audit in three modes. |

## Reporting and hostile gate (13)

Base report, platform fields, hostile gate.

Entry point: `report-director`

| Skill | Purpose |
|---|---|
| [`bugcrowd-report`](../skills/bugcrowd-report/SKILL.md) | Write, rewrite, audit and package Bugcrowd submissions to a neutral, decision-maker grade standard. |
| [`bugcrowd_report_template`](../skills/bugcrowd_report_template/SKILL.md) | Pointer only. |
| [`evidence-hygiene`](../skills/evidence-hygiene/SKILL.md) | Evidence-capture and PoC-redaction discipline for bug-bounty submissions: cookie redaction protocol (which fields to mask, Preview annotation / Burp panel hiding / DevTools work... |
| [`evidence-pack`](../skills/evidence-pack/SKILL.md) | Capture, redact and package evidence for a finding: request and response pairs, screenshots, HAR, logs, hashes, chain of custody, and a self-contained zip that reproduces withou... |
| [`hackerone-report`](../skills/hackerone-report/SKILL.md) | Write, rewrite, audit and package HackerOne reports to a neutral, decision-maker grade standard. |
| [`hostile-gate-judge`](../skills/hostile-gate-judge/SKILL.md) | Judgment persona of the hostile gate. |
| [`hostile-gate-runner`](../skills/hostile-gate-runner/SKILL.md) | Final hostile gate before a draft is delivered, and the orchestrator of the hostile triage pair. |
| [`hostile-triager`](../skills/hostile-triager/SKILL.md) | Pointer only. |
| [`hostile-triager-mock`](../skills/hostile-triager-mock/SKILL.md) | Pointer only. |
| [`redteam-report-template`](../skills/redteam-report-template/SKILL.md) | Client-facing red-team deliverable format — codifies the Subject / Observations / Description / Impact / Recommendation / PoC structure used for external red-team engagements (n... |
| [`report-director`](../skills/report-director/SKILL.md) | Author the platform-agnostic BASE report from validated findings. |
| [`report-lifecycle`](../skills/report-lifecycle/SKILL.md) | Move a report bundle through its real lifecycle only on evidence: draft, ready_for_operator_review after every gate passes, submitted/open after the operator files it, submitted... |
| [`zendesk-report`](../skills/zendesk-report/SKILL.md) | Write a Zendesk identity-trust report in the advisory format proven on Handi Quilter, WAA and Gartenhaus. |

## Orchestration (10)

Loop, roles, dispatch, category-loop.

Entry point: `campaign-autopilot`

| Skill | Purpose |
|---|---|
| [`advisor-consult`](../skills/advisor-consult/SKILL.md) | Hire an independent advisor subagent at checkpoints to challenge the campaign: what did we miss, which findings share a root cause, which chain is forced, what is the total-kill... |
| [`agent-roles`](../skills/agent-roles/SKILL.md) | Explicit role hierarchy for the campaign so one controller does not try to be everything: a planner decomposes and prioritises, workers execute one intent each, a critic challen... |
| [`campaign-autopilot`](../skills/campaign-autopilot/SKILL.md) | End-to-end campaign controller: read the scope contract, sequence recon, rank, surface, hunt, validate, chain, audit, advisor, report and hostile gate, run a fresh audit after e... |
| [`category-loop`](../skills/category-loop/SKILL.md) | Run a whole skill category as a recursive, hub-guided loop. |
| [`lead-file`](../skills/lead-file/SKILL.md) | Durable per-finding file on disk, created the moment a hypothesis exists, so state survives compaction, restart and handoff. |
| [`lead-watchdog`](../skills/lead-watchdog/SKILL.md) | Continuous watchdog for lost leads. |
| [`route-skills`](../skills/route-skills/SKILL.md) | The dispatch map. |
| [`state-log`](../skills/state-log/SKILL.md) | Shared state contract for every skill: one row per test, one row per finding, consistent fields, identity labels and evidence paths. |
| [`steering-gate`](../skills/steering-gate/SKILL.md) | Read-only adversarial anti-quit gate. |
| [`subq-council`](../skills/subq-council/SKILL.md) | Run the SubQ council on the whole campaign: the SubQ Savant 1.4 (4M-context chat model) reads the canonical snapshot of the entire Brain/HUB/vault/graph/state and the full AIYZE... |

## Hub, memory and tooling (36)

Graph hub, notes, capture tooling.

Entry point: `obsidian-memory`

| Skill | Purpose |
|---|---|
| [`agentic-app-audit`](../skills/agentic-app-audit/SKILL.md) | Black-box security audit of a DEPLOYED AI agent (not the MCP server behind it) — tool-call hijacking, cross-session memory poisoning, confused-deputy via connected tools, agent-... |
| [`apk-redteam-pipeline`](../skills/apk-redteam-pipeline/SKILL.md) | End-to-end Android APK red-team pipeline — automated APK acquisition (Play Store + apkpure + apkmirror fallback), jadx decompilation, secret/URL/JWT/Firebase grep, pinned-cert e... |
| [`argus`](../skills/argus/SKILL.md) | Argus — the all-seeing scanner suite. |
| [`artex-campaign-workflow`](../skills/artex-campaign-workflow/SKILL.md) | Canonical end-to-end workflow for any project that combines AIYZEN/ZenGuard recon with ARTEX testing. |
| [`artex-task-builder`](../skills/artex-task-builder/SKILL.md) | Build a fully-seeded ARTEX task for any campaign or project (name, verifiable goal, strong 'Prove ...' goals, scope, assets, transferred evidence, checkpoint) through the real A... |
| [`bug-chaining`](../skills/bug-chaining/SKILL.md) | Standalone bug chaining skill — synthesized from omni-killchain, omni-references/chaining-impact, triage-validation, apex-hunter, web2-vuln-classes, bug-bounty, and bb-methodology. |
| [`cicd-security`](../skills/cicd-security/SKILL.md) | CI/CD pipeline security hunting — GitHub Actions workflow injection, secret exfiltration, self-hosted runner poisoning, dependency confusion, OIDC token theft, and supply chain... |
| [`client-reverse`](../skills/client-reverse/SKILL.md) | Client-side request-signing and anti-bot token reversal for bug bounty — when a request carries a sign/sig/hmac/token/nonce/timestamp/X-Sensor header that Burp Repeater cannot r... |
| [`cloud-iam-deep`](../skills/cloud-iam-deep/SKILL.md) | Cloud IAM red-team attack chain across AWS, Azure, GCP — focused on EXTERNAL exploitation paths and post-credential-discovery privilege analysis. |
| [`cloud-pentest`](../skills/cloud-pentest/SKILL.md) | Post-access cloud exploitation for AWS, GCP, and Azure — what to do AFTER you obtain credentials or reach a metadata endpoint. |
| [`credential-attack`](../skills/credential-attack/SKILL.md) | Password spray methodology for bug bounty — when to do it vs web-vuln hunting, the wordlist-gen + breach-check + osint-employees + spray pipeline, mode selection (http-form / oa... |
| [`cross-company-impact-matrix`](../skills/cross-company-impact-matrix/SKILL.md) | Group-level kill planning across affiliated in-scope companies. |
| [`directory-organizer`](../skills/directory-organizer/SKILL.md) | Normalize a project directory into a stable numbered layout: content in 00 to 89, archives last, root config files left in place, vaults isolated as <directory_name>_obsidian_va... |
| [`enterprise-vpn-attack`](../skills/enterprise-vpn-attack/SKILL.md) | External SSL VPN / remote-access appliance attack matrix — Cisco ASA/AnyConnect, Fortinet FortiGate/FortiOS, Citrix NetScaler/ADC, Palo Alto GlobalProtect, Pulse Secure / Ivanti... |
| [`exploit-completion`](../skills/exploit-completion/SKILL.md) | Drive a single exploit attempt all the way to proof instead of giving up one step early — for the failure where you found the bug and wrote the right payload but never confirmed... |
| [`graphql-audit`](../skills/graphql-audit/SKILL.md) | GraphQL security hunting — introspection abuse, field suggestion enumeration (clairvoyance), batching DoS, IDOR via aliasing, auth bypass, injection via arguments, subscription... |
| [`identity-impersonation`](../skills/identity-impersonation/SKILL.md) | Aggressive identity-trust abuse across helpdesk, SSO, email, invite, OAuth, session, MFA and brand surfaces: Ticket Trick, unverified signup, identity attachment, domain trust,... |
| [`ios-redteam-pipeline`](../skills/ios-redteam-pipeline/SKILL.md) | End-to-end iOS red-team pipeline — IPA acquisition (App Store extraction, TestFlight, enterprise/ad-hoc sideload), class-dump/Hopper/Ghidra static analysis, Info.plist + entitle... |
| [`johnwick`](../skills/johnwick/SKILL.md) | Use when the user says "run johnwick" / "/johnwick", hands you a bug-bounty target or scope and wants the full manual+recon+automated hunt run end-to-end, or asks to hunt a targ... |
| [`jsmax`](../skills/jsmax/SKILL.md) | Pointer only. |
| [`m365-entra-attack`](../skills/m365-entra-attack/SKILL.md) | Microsoft 365 / Entra ID red-team attack chain — current 2026 reality. |
| [`meme-coin-audit`](../skills/meme-coin-audit/SKILL.md) | Meme coin and token security audit — rug pull detection (honeypot, hidden mint, fee manipulation, LP lock bypass), Solana SPL token analysis (freeze authority, mint authority, m... |
| [`mid-engagement-ir-detection`](../skills/mid-engagement-ir-detection/SKILL.md) | Methodology for detecting client SOC patches, attacker activity, and security-state changes that occur DURING a red-team engagement — and converting those observations into deli... |
| [`mobile-pentest`](../skills/mobile-pentest/SKILL.md) | Mobile app pentest for bug bounty (Android APK + iOS IPA) — runtime-first workflow: install app, proxy through Burp/mitmproxy, drive the UI, capture packets, then test the API e... |
| [`obsidian-memory`](../skills/obsidian-memory/SKILL.md) | Turn the engagement into a finding-centric Obsidian hub where every node carries its provenance: type, engine id, source artifact, evidence path, root cause, chain and report. |
| [`okta-attack`](../skills/okta-attack/SKILL.md) | Okta-as-IdP red-team attack chain — tenant discovery, user enumeration (multiple vectors), authentication flow analysis (factors enumeration, push-notification fatigue, SMS bypa... |
| [`omni-killchain`](../skills/omni-killchain/SKILL.md) | Elite end-to-end offensive bug-bounty hunting orchestrator. |
| [`password-spray-methodology`](../skills/password-spray-methodology/SKILL.md) | End-to-end password spray playbook. |
| [`phpinfo-to-rce`](../skills/phpinfo-to-rce/SKILL.md) | Chain phpinfo to RCE via exec check when info.php exposed. |
| [`pii-hunter`](../skills/pii-hunter/SKILL.md) | Elite PII (Personally Identifiable Information) leak hunting skill for authorized bug bounty and pentests. |
| [`rea`](../skills/rea/SKILL.md) | Reverse-engineer binaries and application packages (ELF, PE, Mach-O, APK, IPA, HAP, WASM, ZIP/JAR containers, JavaScript bundles) through the rea MCP server running on the host. |
| [`sandbox-triager-mock-run`](../skills/sandbox-triager-mock-run/SKILL.md) | Execution engine of the hostile gate. |
| [`vmware-vcenter-attack`](../skills/vmware-vcenter-attack/SKILL.md) | VMware vSphere / vCenter Server external attack matrix — version fingerprinting, the high-impact CVE chain (CVE-2021-21972 vRealize unauth file upload, CVE-2021-21985 vSAN plugi... |
| [`web3-audit`](../skills/web3-audit/SKILL.md) | Smart contract security audit — 10 DeFi bug classes (accounting desync, access control, incomplete path, off-by-one, oracle, ERC4626, reentrancy, flash loan, signature replay, p... |
| [`wp-plugin-cve-hunt`](../skills/wp-plugin-cve-hunt/SKILL.md) | Systematic approach to finding and testing CVEs for identified WordPress plugins. |
| [`zendesk-hunt`](../skills/zendesk-hunt/SKILL.md) | Find identity-trust failures in Zendesk-backed support portals. |

Generated by `scripts/build_skill_categories_doc.py` from `categories.json` and the skill frontmatter. Do not hand-edit.

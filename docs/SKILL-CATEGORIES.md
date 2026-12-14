# AIYZEN skill categories and full skill list

AIYZEN ships **184 skills** in **6 categories**:

| # | Category | Skills | What it covers |
|---|---|---|---|
| 1 | **Recon and surface** (`recon`) | 28 | Map the estate before testing. |
| 2 | **Testing** (`testing`) | 96 | Every vulnerability class hunt. |
| 3 | **Findings, escalation, chain, kill** (`findings`) | 13 | Turn results into proven impact and kills. |
| 4 | **Reporting and hostile gate** (`reporting`) | 13 | Base report, platform fields, hostile gate. |
| 5 | **Orchestration** (`orchestration`) | 11 | Loop, roles, dispatch, category-loop. |
| 6 | **Hub, memory and tooling** (`hub-tooling`) | 23 | Graph hub, notes, capture tooling. |
| | **Total** | **184** | |

## Recon and surface (28)

Map the estate before testing.

Entry point: `asset-harvest`

| Skill | Purpose |
|---|---|
| [`api-spec-recon`](../skills/api-spec-recon/SKILL.md) | Discover and pull every API specification an estate exposes - OpenAPI/Swagger (live + wayback), GraphQL introspection, gRPC server reflection, AsyncAPI for w... |
| [`asset-harvest`](../skills/asset-harvest/SKILL.md) | Aggressive whole-estate asset acquisition, not the apex: CT logs, crt.sh, CertSpotter, OTX, ASN/CIDR, DNS brute, permutations, certificate SANs, PTR, vhosts,... |
| [`bb-local-toolkit`](../skills/bb-local-toolkit/SKILL.md) | Use the full bug bounty workflow when you also need the local path of a tool, wordlist, or clone (SecLists, jhaddix, ffuf, dalfox, ghauri, trufflehog). Cover... |
| [`historical-sweep`](../skills/historical-sweep/SKILL.md) | Historical and archived asset sweep across every related root, not just the main domain: aliases, parent company, subsidiaries, acquisitions and brand domain... |
| [`host-coverage`](../skills/host-coverage/SKILL.md) | Aggressive completeness audit that proves NO host was skipped: per-host CT recursion, wildcard algebra, SAN mining, PTR/vhost/port surface, origin discovery,... |
| [`hub-lead-nodes`](../skills/hub-lead-nodes/SKILL.md) | The hub/leads engine that runs every 5 test rounds and is called at every skill handoff. Aggregates every lead from every source (subagent/worker logs, recon... |
| [`hunt-metrics-exposure`](../skills/hunt-metrics-exposure/SKILL.md) | Hunt public /metrics, /health, and actuator endpoints leaking AI usage, DB pools, and operational intelligence. |
| [`hunt-shadow-api`](../skills/hunt-shadow-api/SKILL.md) | Hunt shadow / zombie / undocumented API surface (OWASP API9 Improper Inventory Management) — enumerate the full API version history (v1/v2/beta/legacy paths,... |
| [`info-disclosure`](../skills/info-disclosure/SKILL.md) | Aggressive sensitive-data exposure hunt across every host: VCS repos, sourcemaps, backups, env files, CI/IaC, debug and actuator endpoints, API docs, directo... |
| [`js-deobfuscation`](../skills/js-deobfuscation/SKILL.md) | Aggressive source recovery from every bundle: eight-rung sourcemap ladder, webpack/vite/rollup unpacking, beautify, AST rename, string-table extraction, chun... |
| [`js-endpoint-mining`](../skills/js-endpoint-mining/SKILL.md) | Aggressive recursive mining of every JS bundle on every host: endpoints, route strings, parameters, GraphQL operations, websocket and cloud URLs, source maps... |
| [`mobile-recon`](../skills/mobile-recon/SKILL.md) | Recon for mobile and desktop apps, not just the web. Acquire Android APK / iOS IPA / desktop bundle, decompile, and mine the API surface (base URLs, endpoint... |
| [`osint-footprint`](../skills/osint-footprint/SKILL.md) | Aggressive company, personnel and breach footprint: subsidiary and domain graph, email-pattern discovery, employee and username enumeration, document metadat... |
| [`recon-ai-llm`](../skills/recon-ai-llm/SKILL.md) | Map the AI/LLM integration surface: model endpoints (OpenAI/Anthropic/self-hosted), API keys in JS/APK/config, chat/completion/embedding/assistant paths, MCP... |
| [`recon-binary-apps`](../skills/recon-binary-apps/SKILL.md) | Acquire and mine EVERY binary app surface - Android APK, iOS IPA, desktop (Electron/Tauri/native). Decompile, extract base URLs, API paths, deeplinks, hardco... |
| [`recon-injection-mapping`](../skills/recon-injection-mapping/SKILL.md) | Map every injection-candidate endpoint and input BEFORE class hunts run: params, JSON body fields, headers, cookies, path segments, file/XML/template inputs,... |
| [`recon-ledger`](../skills/recon-ledger/SKILL.md) | Per-host and per-asset reconnaissance coverage ledger: sources tried, assets found, endpoints discovered, what remains untested, and the closure condition. P... |
| [`recon-oauth-dcr`](../skills/recon-oauth-dcr/SKILL.md) | Map OAuth/OIDC client-registration (DCR) and client surface: authorization-server metadata, dynamic client registration endpoint, redirect_uri validation beh... |
| [`recon-push-notifications`](../skills/recon-push-notifications/SKILL.md) | Map the push/notification surface: FCM/APNs/OneSignal/WonderPush keys and sender IDs, push token registration endpoints, topic/subscription APIs, notificatio... |
| [`recon-scope-triage`](../skills/recon-scope-triage/SKILL.md) | Triage ASM/recon output for ownership before testing — separate the target's real assets from namespace-collision noise. Automated recon keyword-matches on t... |
| [`recon-secrets-config`](../skills/recon-secrets-config/SKILL.md) | Hunt high-value secret/config/data leaks that other skills skim: .env, .config, config.json, .db/.sqlite/.sql, .git, backups, terraform state, JWKS, service-... |
| [`redteam-mindset`](../skills/redteam-mindset/SKILL.md) | Red-team operator discipline — the mindset corrections that separate offensive testing from defensive WAPT. Built from authorized red-team work where conserv... |
| [`regression-hunting`](../skills/regression-hunting/SKILL.md) | Use when re-testing a target you've hunted before, on a retainer/continuous-scope program, or any time the question is "what changed since last time?" rather... |
| [`scope-policy`](../skills/scope-policy/SKILL.md) | Ingest a scope or policy file and turn it into a deterministic engagement contract: in-scope assets, out-of-scope assets and paths, seeds, excluded bug class... |
| [`supply-chain-attack-recon`](../skills/supply-chain-attack-recon/SKILL.md) | External recon for software supply-chain attack surface — package-namespace squatting candidates, dependency-confusion vulnerabilities, GitHub Actions inject... |
| [`url-js-harvest`](../skills/url-js-harvest/SKILL.md) | Aggressive recursive URL and JavaScript discovery across EVERY host and port: archives, live crawl with JS execution, sitemap/robots/well-known, forms, webso... |
| [`url-normalization`](../skills/url-normalization/SKILL.md) | Aggressive URL canonicalization and parameter-surface mapping at every recursion round: role split, socket preservation, parameter typing, path templating, i... |
| [`visual-tech-recon`](../skills/visual-tech-recon/SKILL.md) | Fingerprint the surface visually and by stack: httpx tech-detect + whatweb stack, gowitness/aquatone screenshots clustered into app families, favicon-hash + ... |

## Testing (96)

Every vulnerability class hunt.

Entry point: `test-matrix`

| Skill | Purpose |
|---|---|
| [`401-403-bypass`](../skills/401-403-bypass/SKILL.md) | Use when protected HTTP routes return 401 or 403. |
| [`hunt-ai-surface`](../skills/hunt-ai-surface/SKILL.md) | Exploit the AI integration surface found by recon-ai-llm: provider key abuse/quota, model endpoint open access, RAG/vector tenant IDOR, tool/function-call in... |
| [`hunt-api-misconfig`](../skills/hunt-api-misconfig/SKILL.md) | Hunt API security misconfiguration — mass assignment, prototype pollution, HTTP verb tampering. Mass assignment: send {is_admin:true, role:admin, verified:tr... |
| [`hunt-aspnet`](../skills/hunt-aspnet/SKILL.md) | Hunt ASP.NET-specific surface — ViewState deserialization (signed-only vs encrypted), machineKey recovery, dual-parser MAC-bypass anti-pattern, request-valid... |
| [`hunt-ato`](../skills/hunt-ato/SKILL.md) | Hunt account takeover taxonomy — 9 distinct paths to ATO, plus chains. Paths: (1) password reset flaws (host-header injection redirects token, predictable/nu... |
| [`hunt-auth-bypass`](../skills/hunt-auth-bypass/SKILL.md) | Hunting skill for auth bypass vulnerabilities. Built from 12 public disclosures (5 cited report URLs) across SAML XSW / parser-differential (GitHub Enterpris... |
| [`hunt-binary-apps`](../skills/hunt-binary-apps/SKILL.md) | Exploit binary app surfaces recovered by recon-binary-apps: exported Android components + intent injection, iOS URL schemes/universal links, WebView bridges,... |
| [`hunt-brute-force`](../skills/hunt-brute-force/SKILL.md) | Hunt Missing/Weak Rate Limiting — login brute force, OTP/2FA brute force (10^6 keyspace), password-reset-token brute, credential stuffing, username/email enu... |
| [`hunt-business-logic`](../skills/hunt-business-logic/SKILL.md) | Hunting skill for business logic vulnerabilities. Built from 12 public bug bounty reports. Covers coupon-race-stacking (Instacart, Stripe, Reverb), negative-... |
| [`hunt-cache-deception`](../skills/hunt-cache-deception/SKILL.md) | Hunt web cache deception where a private authenticated response is cached under a static-looking path and served to an unauthenticated user. Tests path confu... |
| [`hunt-cache-poison`](../skills/hunt-cache-poison/SKILL.md) | Hunting skill for cache poison vulnerabilities. Built from 10 public bug bounty reports including X-Forwarded-Host poisoning, X-HTTP-Method-Override / GCS ca... |
| [`hunt-captcha-bypass`](../skills/hunt-captcha-bypass/SKILL.md) | Hunt CAPTCHA Bypass — 6 distinct patterns: (1) CAPTCHA field simply omitted from the request (server-side validation absent), (2) CAPTCHA token replayed from... |
| [`hunt-cicd`](../skills/hunt-cicd/SKILL.md) | Hunt CI/CD pipeline vulnerabilities — GitHub Actions workflow injection (pull_request_target Pwnrequest + ${{ }}-into-shell), self-hosted runner poisoning, O... |
| [`hunt-clickjacking`](../skills/hunt-clickjacking/SKILL.md) | Hunt Clickjacking — missing X-Frame-Options / CSP frame-ancestors lets an attacker embed the target page in an invisible iframe and trick victims into clicki... |
| [`hunt-client-desync`](../skills/hunt-client-desync/SKILL.md) | Hunt client-side desync (CSD) where a browser reuses a connection after a request the server parses differently. Covers CL.0, TE.CL, pause-based and HTTP/2 v... |
| [`hunt-cloud-misconfig`](../skills/hunt-cloud-misconfig/SKILL.md) | Hunt cloud / infrastructure misconfigurations. AWS: public S3 buckets (s3:GetObject anonymous), permissive bucket policies (PutObjectAcl public-write), expos... |
| [`hunt-cors`](../skills/hunt-cors/SKILL.md) | Hunt CORS Misconfiguration — origin-reflection with credentials, null-origin trust, subdomain-regex bypass (unanchored vs unescaped-dot vs prefix-only), pre-... |
| [`hunt-crlf`](../skills/hunt-crlf/SKILL.md) | Hunt CRLF injection and HTTP response splitting in redirects, headers, filenames, cookies and email fields. Tests raw, double-encoded and unicode newline var... |
| [`hunt-csrf`](../skills/hunt-csrf/SKILL.md) | Hunting skill for csrf vulnerabilities. Built from 15 public bug bounty reports including modern variants — SameSite=Lax sibling-subdomain bypass (Argo CD CV... |
| [`hunt-css-injection`](../skills/hunt-css-injection/SKILL.md) | Hunt CSS injection where HTML is injectable but scripts are blocked. Extracts tokens and sensitive attributes character by character with attribute selectors... |
| [`hunt-csv-injection`](../skills/hunt-csv-injection/SKILL.md) | Hunt spreadsheet formula injection in CSV, XLSX and PDF exports. Tests =, +, -, @, tab and CR prefixes, HYPERLINK and DDE payloads, then proves execution or ... |
| [`hunt-dependency-confusion`](../skills/hunt-dependency-confusion/SKILL.md) | Hunt dependency confusion and supply-chain takeover against a target's public package namespaces: npm/PyPI/Gem/Docker namespace squatting, internal-package-n... |
| [`hunt-deserialization`](../skills/hunt-deserialization/SKILL.md) | Hunt Insecure Deserialization — Java gadget chains (ysoserial), PHP object injection (phpggc), Python pickle RCE, .NET BinaryFormatter, Ruby Marshal.load, JN... |
| [`hunt-desktop-app`](../skills/hunt-desktop-app/SKILL.md) | Hunt Electron/Tauri/native desktop apps: asar unpack, preload/IPC bridge abuse, contextIsolation/nodeIntegration misconfig, custom protocol handlers, auto-up... |
| [`hunt-dom`](../skills/hunt-dom/SKILL.md) | Hunt client-side DOM vulnerabilities — DOM Clobbering (overwrite JS globals via HTML injection), PostMessage hijacking (missing origin check), Service Worker... |
| [`hunt-email-injection`](../skills/hunt-email-injection/SKILL.md) | Hunt email header injection in contact, invite, reset, support and share forms. Tests CR/LF, encoded and unicode newlines that add Bcc, Cc, Reply-To or body ... |
| [`hunt-exceptional-conditions`](../skills/hunt-exceptional-conditions/SKILL.md) | Hunt mishandling of exceptional conditions — feed an endpoint malformed/unexpected input (wrong type, broken JSON, oversized field, null byte) and make it fa... |
| [`hunt-file-upload`](../skills/hunt-file-upload/SKILL.md) | Hunt file upload bugs — RCE via webshell, XSS via SVG/HTML, SSRF via XXE in DOCX, path traversal via filename. Bypass tables (10 techniques): double extensio... |
| [`hunt-fintech-graphql`](../skills/hunt-fintech-graphql/SKILL.md) | Hunt fintech-specific GraphQL vulnerabilities: money-movement mutations (transfers, redemptions, withdrawals, card top-ups), ledger/balance/portfolio query I... |
| [`hunt-firebase`](../skills/hunt-firebase/SKILL.md) | Hunt Firebase / Firestore / GCP exploitation — Firebase API key discovery in JS bundles, anonymous auth via signUp endpoint, Firestore collection enumeration... |
| [`hunt-forgot-password`](../skills/hunt-forgot-password/SKILL.md) | Hunt Forgot Password / Account Recovery Authentication Flaws — 5 distinct patterns: (1) username enumeration via different responses for valid vs invalid ema... |
| [`hunt-graphql`](../skills/hunt-graphql/SKILL.md) | Hunting skill for graphql vulnerabilities. Built from 12 public bug bounty reports across IDOR via node() / GID, mutation IDOR including AI/LLM features, cro... |
| [`hunt-grpc`](../skills/hunt-grpc/SKILL.md) | Hunt gRPC vulnerabilities — server reflection enabled (enumerate all services/methods), missing authentication / metadata-stripping on internal endpoints, pl... |
| [`hunt-host-header`](../skills/hunt-host-header/SKILL.md) | Hunt Host Header Injection — password reset poisoning → ATO, web cache poisoning via unkeyed Host/X-Forwarded-Host, routing-based SSRF (Host picks upstream →... |
| [`hunt-hpp`](../skills/hunt-hpp/SKILL.md) | Hunt HTTP parameter pollution across query, body, headers and path. Tests duplicate keys, array syntax, bracket notation, separators and encoding to find par... |
| [`hunt-html-injection`](../skills/hunt-html-injection/SKILL.md) | Hunt HTML Injection — user-supplied input is rendered as raw HTML in the response without sanitisation, allowing an attacker to inject arbitrary HTML tags (b... |
| [`hunt-http-smuggling`](../skills/hunt-http-smuggling/SKILL.md) | Hunt HTTP request smuggling (CL.TE, TE.CL, H2.CL, H2.TE). Cause: front-end proxy and back-end server disagree on where one request ends and the next begins (... |
| [`hunt-idor`](../skills/hunt-idor/SKILL.md) | Hunting skill for idor vulnerabilities. Built from 26 public bug bounty reports. Use when hunting idor on any target. |
| [`hunt-jwt-crypto`](../skills/hunt-jwt-crypto/SKILL.md) | Hunt JWT cryptographic failures — alg:none signature-stripping and RS256→HS256 key-confusion that let an attacker forge a token for any identity (e.g. an adm... |
| [`hunt-k8s`](../skills/hunt-k8s/SKILL.md) | Hunt Kubernetes & Docker — API anonymous access, kubelet 10250 exec (SPDY/WebSocket, NOT plain POST) and the simpler /run primitive, etcd 2379 unauth, dashbo... |
| [`hunt-laravel`](../skills/hunt-laravel/SKILL.md) | Hunt Laravel specific vulnerabilities — Debug mode leakage (APP_DEBUG=true exposes full stack trace + env vars), Laravel Telescope/Horizon dashboard unauthor... |
| [`hunt-ldap`](../skills/hunt-ldap/SKILL.md) | Hunt LDAP Injection and XPath Injection — authentication bypass, blind char-by-char attribute exfiltration, AD user/group enumeration, XML-store XPath bypass... |
| [`hunt-lfi`](../skills/hunt-lfi/SKILL.md) | Hunt Local File Inclusion (LFI), Remote File Inclusion (RFI), and Path Traversal — /etc/passwd read, log poisoning → RCE, PHP filter-chain RCE (no upload nee... |
| [`hunt-llm-ai`](../skills/hunt-llm-ai/SKILL.md) | Hunt LLM/AI feature bugs — prompt injection, indirect injection, exfiltration via tool-use/markdown, ASCII smuggling, agentic AI security (OWASP Agentic Apps... |
| [`hunt-mass-assignment`](../skills/hunt-mass-assignment/SKILL.md) | Hunt mass assignment via sensitive field injection and ORM framework exploitation. |
| [`hunt-mcp-security`](../skills/hunt-mcp-security/SKILL.md) | Hunt Model Context Protocol (MCP) vulnerabilities in AI-tool integration systems. |
| [`hunt-mfa-bypass`](../skills/hunt-mfa-bypass/SKILL.md) | Hunt MFA / 2FA bypass — 7 distinct patterns. (1) MFA not enforced on sensitive endpoints (password change, email change accept without MFA challenge), (2) MF... |
| [`hunt-mobile-api`](../skills/hunt-mobile-api/SKILL.md) | Hunt the mobile-only API surface (iapi /api/internal, MFA families, session/transfer, device binding, step-up, app-attest) for BOLA, auth-ordering, MFA bypas... |
| [`hunt-nestjs`](../skills/hunt-nestjs/SKILL.md) | Hunt NestJS-specific vulnerabilities: guard bypass, decorator gaps, and microservice auth drift. |
| [`hunt-nextjs`](../skills/hunt-nextjs/SKILL.md) | Hunt Next.js specific vulnerabilities — Server Actions arbitrary function execution, Middleware auth bypass via static asset paths, ISR cache poisoning, Imag... |
| [`hunt-nodejs`](../skills/hunt-nodejs/SKILL.md) | Hunt Node.js specific vulnerabilities — Prototype Pollution → RCE chains (lodash/merge/assign), Express trust proxy misconfiguration, child_process/eval inje... |
| [`hunt-nosqli`](../skills/hunt-nosqli/SKILL.md) | Hunt NoSQL Injection — MongoDB operator injection ($where, $regex, $gt, $ne), CouchDB, Redis command injection, auth bypass via NoSQLi, data dump. Use when t... |
| [`hunt-ntlm-info`](../skills/hunt-ntlm-info/SKILL.md) | Hunt NTLM/Negotiate information disclosure on internet-reachable IIS/SharePoint/Exchange. Anonymous NTLM Type-2 challenge capture leaks NetBIOS domain, inter... |
| [`hunt-oauth`](../skills/hunt-oauth/SKILL.md) | Hunting skill for oauth vulnerabilities. Built from 19 public bug bounty reports. Use when hunting oauth on any target. |
| [`hunt-oauth-dcr`](../skills/hunt-oauth-dcr/SKILL.md) | Exploit OAuth dynamic client registration and client trust: anonymous client+secret issuance, permissive redirect_uri (userinfo/wildcard/custom-scheme), over... |
| [`hunt-open-redirect`](../skills/hunt-open-redirect/SKILL.md) | Hunt Open Redirect — all types including low-impact, chained to OAuth token theft → ATO, phishing chains. URL parameter manipulation, JavaScript redirect, me... |
| [`hunt-padding-oracle`](../skills/hunt-padding-oracle/SKILL.md) | Hunt padding-oracle and crypto-misuse bugs: CBC padding oracles that let an attacker decrypt AND forge cookies/tokens/state without the key, ECB block repeti... |
| [`hunt-prototype-pollution`](../skills/hunt-prototype-pollution/SKILL.md) | Hunt client-side and server-side prototype pollution for XSS, auth bypass, and RCE. |
| [`hunt-push-notifications`](../skills/hunt-push-notifications/SKILL.md) | Exploit the push/notification surface: spoof notifications with leaked FCM/APNs keys, capture/verify push tokens, subscribe to arbitrary topics (mass push), ... |
| [`hunt-race-condition`](../skills/hunt-race-condition/SKILL.md) | Hunting skill for race condition vulnerabilities. Built from 12 public bug bounty reports including modern HTTP/2 single-packet attack cases (James Kettle DE... |
| [`hunt-rag-vector`](../skills/hunt-rag-vector/SKILL.md) | Hunt vector-store / embedding-layer weaknesses in RAG pipelines (OWASP LLM08 Vector and Embedding Weaknesses) — persistent corpus poisoning that survives acr... |
| [`hunt-rce`](../skills/hunt-rce/SKILL.md) | Hunt RCE, including the file-write-to-execution path: sweep the whole corpus (historical-sweep, recon, upload/export features and the Obsidian hub) for every... |
| [`hunt-saml`](../skills/hunt-saml/SKILL.md) | Hunt SAML / SSO attacks. Patterns: XML Signature Wrapping (XSW) — modify Assertion while keeping Signature valid by relocating signed element, comment inject... |
| [`hunt-schema-enumeration`](../skills/hunt-schema-enumeration/SKILL.md) | Enumerate hidden tables, fields, and endpoints via API error hints. Agnostic across PostgREST, Zod, FastAPI, GraphQL, and REST. |
| [`hunt-secrets-config`](../skills/hunt-secrets-config/SKILL.md) | Exploit leaked secrets/config/data: turn a found .env/config.json/.db/service-account/JWKS/terraform-state into demonstrated access. Verify provider keys (AW... |
| [`hunt-session`](../skills/hunt-session/SKILL.md) | Hunt Session Management vulnerabilities — session fixation (no regeneration on login), insufficient invalidation on logout / password-change / email-change, ... |
| [`hunt-sharepoint`](../skills/hunt-sharepoint/SKILL.md) | Hunt Microsoft SharePoint Server (2013/2016/2019/Subscription Edition) on-prem farms — anonymous endpoint enumeration, version disclosure, legacy SOAP login ... |
| [`hunt-springboot`](../skills/hunt-springboot/SKILL.md) | Hunt Spring Boot specific vulnerabilities — Actuator endpoints (heapdump, env, loggers, mappings, shutdown), Spring Expression Language (SpEL) injection → RC... |
| [`hunt-sqli`](../skills/hunt-sqli/SKILL.md) | Hunting skill for sqli vulnerabilities. Built from 12 public bug bounty reports including modern NoSQL injection (Rocket.Chat CVE-2021-22911 MongoDB $regex, ... |
| [`hunt-ssrf`](../skills/hunt-ssrf/SKILL.md) | Hunting skill for ssrf vulnerabilities. Built from 15 public bug bounty reports including AWS metadata SSRF (HackerOne $25k Analytics PDF, Shopify Exchange $... |
| [`hunt-ssti`](../skills/hunt-ssti/SKILL.md) | Hunt server-side template injection (SSTI) across Jinja2 (Flask/Django), Twig (Symfony), Freemarker (Java), ERB (Rails), Spring, Velocity, Mako, Thymeleaf, S... |
| [`hunt-subdomain`](../skills/hunt-subdomain/SKILL.md) | Hunting skill for subdomain takeover vulnerabilities. Includes modern provider fingerprints — Microsoft Azure DevOps `cloudapp.azure.com` regional-pool re-is... |
| [`hunt-supabase`](../skills/hunt-supabase/SKILL.md) | Hunt Supabase exploitation — Supabase anon key discovery in JS bundles, REST API table enumeration with anon key, Row Level Security (RLS) bypass via missing... |
| [`hunt-tls-network`](../skills/hunt-tls-network/SKILL.md) | Hunt TLS/SSL and DNS misconfigurations — missing HSTS (downgrade attack), weak cipher suites, expired/invalid certificates, mTLS bypass, missing SPF/DKIM/DMA... |
| [`hunt-variant`](../skills/hunt-variant/SKILL.md) | Variant analysis: once one bug is confirmed, hunt the same shape everywhere before moving on. Source mode runs a source->sink scan (variant_scan.py) and the ... |
| [`hunt-webhook`](../skills/hunt-webhook/SKILL.md) | Hunt inbound and outbound webhook weaknesses: missing signature, weak or replayable signature, timestamp gaps, SSRF via callback URL, event injection, cross-... |
| [`hunt-websocket`](../skills/hunt-websocket/SKILL.md) | Hunt WebSocket vulnerabilities — Cross-Site WebSocket Hijacking (CSWSH), missing/weak Origin validation on the WS handshake, no per-message authentication, m... |
| [`hunt-wordpress`](../skills/hunt-wordpress/SKILL.md) | Use when an authorized target exposes WordPress core, plugin, theme, REST, or XML-RPC behavior. |
| [`hunt-write-gap`](../skills/hunt-write-gap/SKILL.md) | Hunt read-protected write-gaping endpoints. PATCH/POST/DELETE without authorization while GET is protected. Agnostic: Supabase, Firebase, REST, GraphQL. |
| [`hunt-xpath`](../skills/hunt-xpath/SKILL.md) | Hunt XPath injection in XML-backed search, login, SOAP and query endpoints. Covers auth bypass, boolean and substring extraction, error-based leaks and blind... |
| [`hunt-xs-leak`](../skills/hunt-xs-leak/SKILL.md) | Hunt cross-site leaks (XS-Leaks) that infer another user's state without reading the response. Covers frame counting, onload timing, cache probing, error eve... |
| [`hunt-xss`](../skills/hunt-xss/SKILL.md) | Hunting skill for xss vulnerabilities. Built from 29 cited public bug bounty reports. Use when hunting xss on any target. For markup injection that reflects ... |
| [`hunt-xxe`](../skills/hunt-xxe/SKILL.md) | Hunting skill for xxe vulnerabilities. Built from 10 public bug bounty reports including SVG-upload XXE, Office-doc (PPTX/DOCX) XXE, SOAP XXE, SAML Assertion... |
| [`llm-redteam`](../skills/llm-redteam/SKILL.md) | Pointer only. Superseded by `hunt-llm-ai`, which owns this job. Kept so old references resolve: load `hunt-llm-ai` instead. |
| [`mcp-server-audit`](../skills/mcp-server-audit/SKILL.md) | Pointer only. Superseded by `hunt-mcp-security`, which owns this job. Kept so old references resolve: load `hunt-mcp-security` instead. |
| [`security-arsenal`](../skills/security-arsenal/SKILL.md) | Security payloads, bypass tables, wordlists, gf pattern names, always-rejected bug list, and conditionally-valid-with-chain table. Use when you need specific... |
| [`web2-vuln-classes`](../skills/web2-vuln-classes/SKILL.md) | Complete reference for 26 web2 bug classes with root causes, detection patterns, bypass tables, exploit techniques, and real paid examples. Covers IDOR, auth... |
| [`agentic-app-audit`](../skills/agentic-app-audit/SKILL.md) | Black-box security audit of a DEPLOYED AI agent (not the MCP server behind it) — tool-call hijacking, cross-session memory poisoning, confused-deputy via con... |
| [`argus`](../skills/argus/SKILL.md) | Argus — the all-seeing scanner suite. Six automated scanners for high-value web + LLM bug classes — CORS misconfiguration (origin reflection / null / credent... |
| [`bug-chaining`](../skills/bug-chaining/SKILL.md) | Standalone bug chaining skill — synthesized from omni-killchain, omni-references/chaining-impact, triage-validation, apex-hunter, web2-vuln-classes, bug-boun... |
| [`cicd-security`](../skills/cicd-security/SKILL.md) | CI/CD pipeline security hunting — GitHub Actions workflow injection, secret exfiltration, self-hosted runner poisoning, dependency confusion, OIDC token thef... |
| [`credential-attack`](../skills/credential-attack/SKILL.md) | Password spray methodology for bug bounty — when to do it vs web-vuln hunting, the wordlist-gen + breach-check + osint-employees + spray pipeline, mode selec... |
| [`graphql-audit`](../skills/graphql-audit/SKILL.md) | GraphQL security hunting — introspection abuse, field suggestion enumeration (clairvoyance), batching DoS, IDOR via aliasing, auth bypass, injection via argu... |
| [`johnwick`](../skills/johnwick/SKILL.md) | Use when the user says "run johnwick" / "/johnwick", hands you a bug-bounty target or scope and wants the full manual+recon+automated hunt run end-to-end, or... |
| [`omni-killchain`](../skills/omni-killchain/SKILL.md) | Elite end-to-end offensive bug-bounty hunting orchestrator. ALWAYS activate for: full-scope recon, killchain, bug hunting strategy, target triage, attack sur... |
| [`pii-hunter`](../skills/pii-hunter/SKILL.md) | Elite PII (Personally Identifiable Information) leak hunting skill for authorized bug bounty and pentests. ALWAYS activate for: mass PII exposure, data breac... |

## Findings, escalation, chain, kill (13)

Turn results into proven impact and kills.

Entry point: `escalation-on-landing`

| Skill | Purpose |
|---|---|
| [`chain-hunt`](../skills/chain-hunt/SKILL.md) | Build, test and score attack chains from confirmed findings. A chain exists only when the output of one finding is accepted as the input of the next. Maintai... |
| [`escalation-attempts`](../skills/escalation-attempts/SKILL.md) | Log and drive every escalation attempt for a finding so low and medium bugs are pushed toward their strongest reachable impact before the report. Tracks each... |
| [`escalation-ladders`](../skills/escalation-ladders/SKILL.md) | Pointer only. Superseded by escalation-on-landing, which now owns the per-class escalation ladders, the capability lattice, the recursive loop discipline and... |
| [`escalation-on-landing`](../skills/escalation-on-landing/SKILL.md) | The single source for escalation. A finding is not a conclusion: every confirmed Medium/Low triggers an immediate recursive loop that mutates one premise per... |
| [`escalation-thinking`](../skills/escalation-thinking/SKILL.md) | Force the engine to THINK about weak findings again and again. A Medium or Low can usually be made strong by iterating variants, escalating the capability or... |
| [`expansion-loop`](../skills/expansion-loop/SKILL.md) | Aggressive campaign orchestrator that refuses surface-level testing: breadth x depth frontier state machine, 21-cell per-host matrix, mandatory vertical (ano... |
| [`impact-first`](../skills/impact-first/SKILL.md) | Quality over quantity doctrine for the whole engine. Prefer a few reproducible Critical and High findings with huge proven impact over many questionable Medi... |
| [`kill-shot`](../skills/kill-shot/SKILL.md) | Pointer only. Superseded by total-kill, which now owns the terminal-asset taxonomy, the seven kill criteria, the kill score, depth-first sequencing, the kill... |
| [`total-kill`](../skills/total-kill/SKILL.md) | The kill engine. A total kill is a demonstrated, repeatable, end-to-end path from an unprivileged start to a terminal asset with every hop evidenced and no l... |
| [`triage-audit`](../skills/triage-audit/SKILL.md) | Final audit of the finding set before reporting: deduplicates, ranks, checks scope and policy, confirms evidence, sanity-checks severity, and decides the rea... |
| [`triage-validation`](../skills/triage-validation/SKILL.md) | Finding validation before writing any report — 7-Question Gate (all 7 questions), 4 pre-submission gates, always-rejected list, conditionally valid with chai... |
| [`verification-gate`](../skills/verification-gate/SKILL.md) | Formal proof gate before a finding is reported. Checks mechanism, reachability, security property violation, impact, prerequisites, evidence, falsification, ... |
| [`what-did-imiss`](../skills/what-did-imiss/SKILL.md) | Adversarial audit in three modes. Per-round mode computes deterministic coverage and an owned worklist after every hunt round. Final mode reconstructs what w... |

## Reporting and hostile gate (13)

Base report, platform fields, hostile gate.

Entry point: `report-director`

| Skill | Purpose |
|---|---|
| [`bugcrowd-report`](../skills/bugcrowd-report/SKILL.md) | Write, rewrite, audit and package Bugcrowd submissions to a neutral, decision-maker grade standard. The description body follows the operator-authored canoni... |
| [`bugcrowd_report_template`](../skills/bugcrowd_report_template/SKILL.md) | Pointer only. Merged into `bugcrowd-report`, which now owns the Bugcrowd description template, the trimming guide and the 24,500 cap linter. Kept so old refe... |
| [`evidence-hygiene`](../skills/evidence-hygiene/SKILL.md) | Evidence-capture and PoC-redaction discipline for bug-bounty submissions: cookie redaction protocol (which fields to mask, Preview annotation / Burp panel hi... |
| [`evidence-pack`](../skills/evidence-pack/SKILL.md) | Capture, redact and package evidence for a finding: request and response pairs, screenshots, HAR, logs, hashes, chain of custody, and a self-contained zip th... |
| [`hackerone-report`](../skills/hackerone-report/SKILL.md) | Write, rewrite, audit and package HackerOne reports to a neutral, decision-maker grade standard. Strength-forward: the report argues only our strongest point... |
| [`hostile-gate-judge`](../skills/hostile-gate-judge/SKILL.md) | Judgment persona of the hostile gate. Behave as a real hostile mock triager on a separate machine with zero context: only the report and the evidence bundle ... |
| [`hostile-gate-runner`](../skills/hostile-gate-runner/SKILL.md) | Final hostile gate before a draft is delivered, and the orchestrator of the hostile triage pair. It sequences sandbox-triager-mock-run to produce an isolated... |
| [`hostile-triager`](../skills/hostile-triager/SKILL.md) | Pointer only. Renamed to `hostile-gate-runner`: the old name did not say which role it played. Load `hostile-gate-runner` instead. |
| [`hostile-triager-mock`](../skills/hostile-triager-mock/SKILL.md) | Pointer only. Renamed to `hostile-gate-judge`: the old name did not say which role it played. Load `hostile-gate-judge` instead. |
| [`redteam-report-template`](../skills/redteam-report-template/SKILL.md) | Client-facing red-team deliverable format — codifies the Subject / Observations / Description / Impact / Recommendation / PoC structure used for external red... |
| [`report-director`](../skills/report-director/SKILL.md) | Author the platform-agnostic BASE report from validated findings. The director writes one comprehensive, fully detailed base report per root cause with no le... |
| [`report-lifecycle`](../skills/report-lifecycle/SKILL.md) | Move a report bundle through its real lifecycle only on evidence: draft, ready_for_operator_review after every gate passes, submitted/open after the operator... |
| [`zendesk-report`](../skills/zendesk-report/SKILL.md) | Write a Zendesk identity-trust report in the advisory format proven on Handi Quilter, WAA and Gartenhaus. Enforces pre-existing data, the C-level to technica... |

## Orchestration (11)

Loop, roles, dispatch, category-loop.

Entry point: `campaign-autopilot`

| Skill | Purpose |
|---|---|
| [`advisor-consult`](../skills/advisor-consult/SKILL.md) | Hire an independent advisor subagent at checkpoints to challenge the campaign: what did we miss, which findings share a root cause, which chain is forced, wh... |
| [`agent-roles`](../skills/agent-roles/SKILL.md) | Explicit role hierarchy for the campaign so one controller does not try to be everything: a planner decomposes and prioritises, workers execute one intent ea... |
| [`burp-mcp`](../skills/burp-mcp/SKILL.md) | Use the Burp Suite MCP server (PortSwigger, http://127.0.0.1:9876/mcp) from inside OpenCode: capture real proxy traffic, replay and mutate in Repeater, run a... |
| [`campaign-autopilot`](../skills/campaign-autopilot/SKILL.md) | End-to-end campaign controller: read the scope contract, sequence recon, rank, surface, hunt, validate, chain, audit, advisor, report and hostile gate, run a... |
| [`category-loop`](../skills/category-loop/SKILL.md) | Run a whole skill category as a recursive, hub-guided loop. Drives skill→subagent chains on the free-first model order, auto-feeds the vault/hub on every lan... |
| [`lead-file`](../skills/lead-file/SKILL.md) | Durable per-finding file on disk, created the moment a hypothesis exists, so state survives compaction, restart and handoff. Encodes a fixed Status/Stage/Cla... |
| [`lead-watchdog`](../skills/lead-watchdog/SKILL.md) | Continuous watchdog for lost leads. Runs on a timer or at the end of every round, reads the engine's intents and facts (or the campaign state), finds leads w... |
| [`route-skills`](../skills/route-skills/SKILL.md) | The dispatch map. Read before choosing any other skill: intent to skill, so a result is escalated, chained, proved or reported instead of stopping dead. Also... |
| [`state-log`](../skills/state-log/SKILL.md) | Shared state contract for every skill: one row per test, one row per finding, consistent fields, identity labels and evidence paths. Makes coverage, audit an... |
| [`steering-gate`](../skills/steering-gate/SKILL.md) | Read-only adversarial anti-quit gate. A surface is never marked clean and a hunt is never closed on the finder's own word. For a stalled hunt or a 'clean' su... |
| [`test-matrix`](../skills/test-matrix/SKILL.md) | Per-host, per-vulnerability-class test coverage matrix. One cell per host and bug class, each with status, result, evidence and priority. Computes coverage p... |

## Hub, memory and tooling (23)

Graph hub, notes, capture tooling.

Entry point: `obsidian-memory`

| Skill | Purpose |
|---|---|
| [`apk-redteam-pipeline`](../skills/apk-redteam-pipeline/SKILL.md) | End-to-end Android APK red-team pipeline — automated APK acquisition (Play Store + apkpure + apkmirror fallback), jadx decompilation, secret/URL/JWT/Firebase... |
| [`client-reverse`](../skills/client-reverse/SKILL.md) | Client-side request-signing and anti-bot token reversal for bug bounty — when a request carries a sign/sig/hmac/token/nonce/timestamp/X-Sensor header that Bu... |
| [`cloud-iam-deep`](../skills/cloud-iam-deep/SKILL.md) | Cloud IAM red-team attack chain across AWS, Azure, GCP — focused on EXTERNAL exploitation paths and post-credential-discovery privilege analysis. Covers IAM ... |
| [`cloud-pentest`](../skills/cloud-pentest/SKILL.md) | Post-access cloud exploitation for AWS, GCP, and Azure — what to do AFTER you obtain credentials or reach a metadata endpoint. Covers IAM enumeration and pri... |
| [`directory-organizer`](../skills/directory-organizer/SKILL.md) | Normalize a project directory into a stable numbered layout: content in 00 to 89, archives last, root config files left in place, vaults isolated as <directo... |
| [`enterprise-vpn-attack`](../skills/enterprise-vpn-attack/SKILL.md) | External SSL VPN / remote-access appliance attack matrix — Cisco ASA/AnyConnect, Fortinet FortiGate/FortiOS, Citrix NetScaler/ADC, Palo Alto GlobalProtect, P... |
| [`exploit-completion`](../skills/exploit-completion/SKILL.md) | Drive a single exploit attempt all the way to proof instead of giving up one step early — for the failure where you found the bug and wrote the right payload... |
| [`identity-impersonation`](../skills/identity-impersonation/SKILL.md) | Aggressive identity-trust abuse across helpdesk, SSO, email, invite, OAuth, session, MFA and brand surfaces: Ticket Trick, unverified signup, identity attach... |
| [`ios-redteam-pipeline`](../skills/ios-redteam-pipeline/SKILL.md) | End-to-end iOS red-team pipeline — IPA acquisition (App Store extraction, TestFlight, enterprise/ad-hoc sideload), class-dump/Hopper/Ghidra static analysis, ... |
| [`jsmax`](../skills/jsmax/SKILL.md) | Pointer only. Superseded by `js-endpoint-mining`, which owns this job. Kept so old references resolve: load `js-endpoint-mining` instead. |
| [`m365-entra-attack`](../skills/m365-entra-attack/SKILL.md) | Microsoft 365 / Entra ID red-team attack chain — current 2026 reality. AADSTS code reference, user enumeration vectors (with hardening status), Smart Lockout... |
| [`meme-coin-audit`](../skills/meme-coin-audit/SKILL.md) | Meme coin and token security audit — rug pull detection (honeypot, hidden mint, fee manipulation, LP lock bypass), Solana SPL token analysis (freeze authorit... |
| [`mid-engagement-ir-detection`](../skills/mid-engagement-ir-detection/SKILL.md) | Methodology for detecting client SOC patches, attacker activity, and security-state changes that occur DURING a red-team engagement — and converting those ob... |
| [`mobile-pentest`](../skills/mobile-pentest/SKILL.md) | Mobile app pentest for bug bounty (Android APK + iOS IPA) — runtime-first workflow: install app, proxy through Burp/mitmproxy, drive the UI, capture packets,... |
| [`obsidian-memory`](../skills/obsidian-memory/SKILL.md) | Turn the engagement into a finding-centric Obsidian hub where every node carries its provenance: type, engine id, source artifact, evidence path, root cause,... |
| [`okta-attack`](../skills/okta-attack/SKILL.md) | Okta-as-IdP red-team attack chain — tenant discovery, user enumeration (multiple vectors), authentication flow analysis (factors enumeration, push-notificati... |
| [`password-spray-methodology`](../skills/password-spray-methodology/SKILL.md) | End-to-end password spray playbook. User enumeration, lockout detection, password pattern generation, spray execution across all protocols, error code differ... |
| [`phpinfo-to-rce`](../skills/phpinfo-to-rce/SKILL.md) | Chain phpinfo to RCE via exec check when info.php exposed. |
| [`sandbox-triager-mock-run`](../skills/sandbox-triager-mock-run/SKILL.md) | Execution engine of the hostile gate. Builds a clean isolated sandbox with zero author context, actually runs the report reproduction steps twice from fresh ... |
| [`vmware-vcenter-attack`](../skills/vmware-vcenter-attack/SKILL.md) | VMware vSphere / vCenter Server external attack matrix — version fingerprinting, the high-impact CVE chain (CVE-2021-21972 vRealize unauth file upload, CVE-2... |
| [`web3-audit`](../skills/web3-audit/SKILL.md) | Smart contract security audit — 10 DeFi bug classes (accounting desync, access control, incomplete path, off-by-one, oracle, ERC4626, reentrancy, flash loan,... |
| [`wp-plugin-cve-hunt`](../skills/wp-plugin-cve-hunt/SKILL.md) | Systematic approach to finding and testing CVEs for identified WordPress plugins. Covers plugin discovery, version extraction from multiple sources (readme.t... |
| [`zendesk-hunt`](../skills/zendesk-hunt/SKILL.md) | Find identity-trust failures in Zendesk-backed support portals. Classifies the support-portal redirect to find the brand federated identity, then tests unver... |


# 02 - TEST

118 skills.

| Skill | Purpose |
|---|---|
| `401-403-bypass` | Use when protected HTTP routes return 401 or 403. |
| `agentic-app-audit` | Black-box security audit of a DEPLOYED AI agent (not the MCP server behind it) — tool-call hijacking, cross-session memory poisoning, confused-depu... |
| `api-security` | Invoke this skill when the task is authorized offensive testing of a REST, GraphQL, WebSocket, or SOAP API beyond recon: authentication and authori... |
| `apk-redteam-pipeline` | End-to-end Android APK red-team pipeline — automated APK acquisition (Play Store + apkpure + apkmirror fallback), jadx decompilation, secret/URL/JW... |
| `argus` | Argus — the all-seeing scanner suite. Six automated scanners for high-value web + LLM bug classes — CORS misconfiguration (origin reflection / null... |
| `category-loop` | Run a whole skill category as a recursive, hub-guided loop. Drives skill→subagent chains on the free-first model order, auto-feeds the vault/hub on... |
| `cicd-security` | CI/CD pipeline security hunting — GitHub Actions workflow injection, secret exfiltration, self-hosted runner poisoning, dependency confusion, OIDC... |
| `client-reverse` | Client-side request-signing and anti-bot token reversal for bug bounty — when a request carries a sign/sig/hmac/token/nonce/timestamp/X-Sensor head... |
| `cloud-iam-deep` | Cloud IAM red-team attack chain across AWS, Azure, GCP — focused on EXTERNAL exploitation paths and post-credential-discovery privilege analysis. C... |
| `cloud-pentest` | Post-access cloud exploitation for AWS, GCP, and Azure — what to do AFTER you obtain credentials or reach a metadata endpoint. Covers IAM enumerati... |
| `codeaudit` | Invoke this skill when the task is a white-box audit of source code the operator provided or fetched (a plugin, an application, a repository). Atta... |
| `credential-attack` | Password spray methodology for bug bounty — when to do it vs web-vuln hunting, the wordlist-gen + breach-check + osint-employees + spray pipeline,... |
| `edr-bypass-re` | Invoke this skill for authorized adversary-simulation work that must understand and evaluate endpoint defense telemetry: mapping what an EDR or AV... |
| `enterprise-vpn-attack` | External SSL VPN / remote-access appliance attack matrix — Cisco ASA/AnyConnect, Fortinet FortiGate/FortiOS, Citrix NetScaler/ADC, Palo Alto Global... |
| `graphql-audit` | GraphQL security hunting — introspection abuse, field suggestion enumeration (clairvoyance), batching DoS, IDOR via aliasing, auth bypass, injectio... |
| `hunt-ai-surface` | Exploit the AI integration surface found by recon-ai-llm: provider key abuse/quota, model endpoint open access, RAG/vector tenant IDOR, tool/functi... |
| `hunt-api-misconfig` | Hunt API security misconfiguration — mass assignment, prototype pollution, HTTP verb tampering. Mass assignment: send {is_admin:true, role:admin, v... |
| `hunt-aspnet` | Hunt ASP.NET-specific surface — ViewState deserialization (signed-only vs encrypted), machineKey recovery, dual-parser MAC-bypass anti-pattern, req... |
| `hunt-ato` | Hunt account takeover taxonomy — 9 distinct paths to ATO, plus chains. Paths: (1) password reset flaws (host-header injection redirects token, pred... |
| `hunt-auth-bypass` | Hunting skill for auth bypass vulnerabilities. Built from 12 public disclosures (5 cited report URLs) across SAML XSW / parser-differential (GitHub... |
| `hunt-binary-apps` | Exploit binary app surfaces recovered by recon-binary-apps: exported Android components + intent injection, iOS URL schemes/universal links, WebVie... |
| `hunt-brute-force` | Hunt Missing/Weak Rate Limiting — login brute force, OTP/2FA brute force (10^6 keyspace), password-reset-token brute, credential stuffing, username... |
| `hunt-business-logic` | Hunting skill for business logic vulnerabilities. Built from 12 public bug bounty reports. Covers coupon-race-stacking (Instacart, Stripe, Reverb),... |
| `hunt-cache-deception` | Hunt web cache deception where a private authenticated response is cached under a static-looking path and served to an unauthenticated user. Tests... |
| `hunt-cache-poison` | Hunting skill for cache poison vulnerabilities. Built from 10 public bug bounty reports including X-Forwarded-Host poisoning, X-HTTP-Method-Overrid... |
| `hunt-captcha-bypass` | Hunt CAPTCHA Bypass — 6 distinct patterns: (1) CAPTCHA field simply omitted from the request (server-side validation absent), (2) CAPTCHA token rep... |
| `hunt-cicd` | Hunt CI/CD pipeline vulnerabilities — GitHub Actions workflow injection (pull_request_target Pwnrequest + ${{ }}-into-shell), self-hosted runner po... |
| `hunt-clickjacking` | Hunt Clickjacking — missing X-Frame-Options / CSP frame-ancestors lets an attacker embed the target page in an invisible iframe and trick victims i... |
| `hunt-client-desync` | Hunt client-side desync (CSD) where a browser reuses a connection after a request the server parses differently. Covers CL.0, TE.CL, pause-based an... |
| `hunt-cloud-misconfig` | Hunt cloud / infrastructure misconfigurations. AWS: public S3 buckets (s3:GetObject anonymous), permissive bucket policies (PutObjectAcl public-wri... |
| `hunt-cors` | Hunt CORS Misconfiguration — origin-reflection with credentials, null-origin trust, subdomain-regex bypass (unanchored vs unescaped-dot vs prefix-o... |
| `hunt-crlf` | Hunt CRLF injection and HTTP response splitting in redirects, headers, filenames, cookies and email fields. Tests raw, double-encoded and unicode n... |
| `hunt-csrf` | Hunting skill for csrf vulnerabilities. Built from 15 public bug bounty reports including modern variants — SameSite=Lax sibling-subdomain bypass (... |
| `hunt-css-injection` | Hunt CSS injection where HTML is injectable but scripts are blocked. Extracts tokens and sensitive attributes character by character with attribute... |
| `hunt-csv-injection` | Hunt spreadsheet formula injection in CSV, XLSX and PDF exports. Tests =, +, -, @, tab and CR prefixes, HYPERLINK and DDE payloads, then proves exe... |
| `hunt-dependency-confusion` | Hunt dependency confusion and supply-chain takeover against a target's public package namespaces: npm/PyPI/Gem/Docker namespace squatting, internal... |
| `hunt-deserialization` | Hunt Insecure Deserialization — Java gadget chains (ysoserial), PHP object injection (phpggc), Python pickle RCE, .NET BinaryFormatter, Ruby Marsha... |
| `hunt-desktop-app` | Hunt Electron/Tauri/native desktop apps: asar unpack, preload/IPC bridge abuse, contextIsolation/nodeIntegration misconfig, custom protocol handler... |
| `hunt-dom` | Hunt client-side DOM vulnerabilities — DOM Clobbering (overwrite JS globals via HTML injection), PostMessage hijacking (missing origin check), Serv... |
| `hunt-email-injection` | Hunt email header injection in contact, invite, reset, support and share forms. Tests CR/LF, encoded and unicode newlines that add Bcc, Cc, Reply-T... |
| `hunt-exceptional-conditions` | Hunt mishandling of exceptional conditions — feed an endpoint malformed/unexpected input (wrong type, broken JSON, oversized field, null byte) and... |
| `hunt-file-upload` | Hunt file upload bugs — RCE via webshell, XSS via SVG/HTML, SSRF via XXE in DOCX, path traversal via filename. Bypass tables (10 techniques): doubl... |
| `hunt-fintech-graphql` | Hunt fintech-specific GraphQL vulnerabilities: money-movement mutations (transfers, redemptions, withdrawals, card top-ups), ledger/balance/portfol... |
| `hunt-firebase` | Hunt Firebase / Firestore / GCP exploitation — Firebase API key discovery in JS bundles, anonymous auth via signUp endpoint, Firestore collection e... |
| `hunt-forgot-password` | Hunt Forgot Password / Account Recovery Authentication Flaws — 5 distinct patterns: (1) username enumeration via different responses for valid vs i... |
| `hunt-graphql` | Hunting skill for graphql vulnerabilities. Built from 12 public bug bounty reports across IDOR via node() / GID, mutation IDOR including AI/LLM fea... |
| `hunt-grpc` | Hunt gRPC vulnerabilities — server reflection enabled (enumerate all services/methods), missing authentication / metadata-stripping on internal end... |
| `hunt-host-header` | Hunt Host Header Injection — password reset poisoning → ATO, web cache poisoning via unkeyed Host/X-Forwarded-Host, routing-based SSRF (Host picks... |
| `hunt-hpp` | Hunt HTTP parameter pollution across query, body, headers and path. Tests duplicate keys, array syntax, bracket notation, separators and encoding t... |
| `hunt-html-injection` | Hunt HTML Injection — user-supplied input is rendered as raw HTML in the response without sanitisation, allowing an attacker to inject arbitrary HT... |
| `hunt-http-smuggling` | Hunt HTTP request smuggling (CL.TE, TE.CL, H2.CL, H2.TE). Cause: front-end proxy and back-end server disagree on where one request ends and the nex... |
| `hunt-idor` | Hunting skill for idor vulnerabilities. Built from 26 public bug bounty reports. Use when hunting idor on any target. |
| `hunt-jwt-crypto` | Hunt JWT cryptographic failures — alg:none signature-stripping and RS256→HS256 key-confusion that let an attacker forge a token for any identity (e... |
| `hunt-k8s` | Hunt Kubernetes & Docker — API anonymous access, kubelet 10250 exec (SPDY/WebSocket, NOT plain POST) and the simpler /run primitive, etcd 2379 unau... |
| `hunt-laravel` | Hunt Laravel specific vulnerabilities — Debug mode leakage (APP_DEBUG=true exposes full stack trace + env vars), Laravel Telescope/Horizon dashboar... |
| `hunt-ldap` | Hunt LDAP Injection and XPath Injection — authentication bypass, blind char-by-char attribute exfiltration, AD user/group enumeration, XML-store XP... |
| `hunt-lfi` | Hunt Local File Inclusion (LFI), Remote File Inclusion (RFI), and Path Traversal — /etc/passwd read, log poisoning → RCE, PHP filter-chain RCE (no... |
| `hunt-llm-ai` | Hunt LLM/AI feature bugs — prompt injection, indirect injection, exfiltration via tool-use/markdown, ASCII smuggling, agentic AI security (OWASP Ag... |
| `hunt-mass-assignment` | Hunt mass assignment via sensitive field injection and ORM framework exploitation. |
| `hunt-mcp-security` | Hunt Model Context Protocol (MCP) vulnerabilities in AI-tool integration systems. |
| `hunt-mfa-bypass` | Hunt MFA / 2FA bypass — 7 distinct patterns. (1) MFA not enforced on sensitive endpoints (password change, email change accept without MFA challeng... |
| `hunt-mobile-api` | Hunt the mobile-only API surface (iapi /api/internal, MFA families, session/transfer, device binding, step-up, app-attest) for BOLA, auth-ordering,... |
| `hunt-nestjs` | Hunt NestJS-specific vulnerabilities: guard bypass, decorator gaps, and microservice auth drift. |
| `hunt-nextjs` | Hunt Next.js specific vulnerabilities — Server Actions arbitrary function execution, Middleware auth bypass via static asset paths, ISR cache poiso... |
| `hunt-nodejs` | Hunt Node.js specific vulnerabilities — Prototype Pollution → RCE chains (lodash/merge/assign), Express trust proxy misconfiguration, child_process... |
| `hunt-nosqli` | Hunt NoSQL Injection — MongoDB operator injection ($where, $regex, $gt, $ne), CouchDB, Redis command injection, auth bypass via NoSQLi, data dump.... |
| `hunt-ntlm-info` | Hunt NTLM/Negotiate information disclosure on internet-reachable IIS/SharePoint/Exchange. Anonymous NTLM Type-2 challenge capture leaks NetBIOS dom... |
| `hunt-oauth` | Hunting skill for oauth vulnerabilities. Built from 19 public bug bounty reports. Use when hunting oauth on any target. |
| `hunt-oauth-dcr` | Exploit OAuth dynamic client registration and client trust: anonymous client+secret issuance, permissive redirect_uri (userinfo/wildcard/custom-sch... |
| `hunt-open-redirect` | Hunt Open Redirect — all types including low-impact, chained to OAuth token theft → ATO, phishing chains. URL parameter manipulation, JavaScript re... |
| `hunt-padding-oracle` | Hunt padding-oracle and crypto-misuse bugs: CBC padding oracles that let an attacker decrypt AND forge cookies/tokens/state without the key, ECB bl... |
| `hunt-prototype-pollution` | Hunt client-side and server-side prototype pollution for XSS, auth bypass, and RCE. |
| `hunt-push-notifications` | Exploit the push/notification surface: spoof notifications with leaked FCM/APNs keys, capture/verify push tokens, subscribe to arbitrary topics (ma... |
| `hunt-race-condition` | Hunting skill for race condition vulnerabilities. Built from 12 public bug bounty reports including modern HTTP/2 single-packet attack cases (James... |
| `hunt-rag-vector` | Hunt vector-store / embedding-layer weaknesses in RAG pipelines (OWASP LLM08 Vector and Embedding Weaknesses) — persistent corpus poisoning that su... |
| `hunt-rce` | Hunt RCE, including the file-write-to-execution path: sweep the whole corpus (historical-sweep, recon, upload/export features and the Obsidian hub)... |
| `hunt-saml` | Hunt SAML / SSO attacks. Patterns: XML Signature Wrapping (XSW) — modify Assertion while keeping Signature valid by relocating signed element, comm... |
| `hunt-schema-enumeration` | Enumerate hidden tables, fields, and endpoints via API error hints. Agnostic across PostgREST, Zod, FastAPI, GraphQL, and REST. |
| `hunt-secrets-config` | Exploit leaked secrets/config/data: turn a found .env/config.json/.db/service-account/JWKS/terraform-state into demonstrated access. Verify provide... |
| `hunt-session` | Hunt Session Management vulnerabilities — session fixation (no regeneration on login), insufficient invalidation on logout / password-change / emai... |
| `hunt-sharepoint` | Hunt Microsoft SharePoint Server (2013/2016/2019/Subscription Edition) on-prem farms — anonymous endpoint enumeration, version disclosure, legacy S... |
| `hunt-springboot` | Hunt Spring Boot specific vulnerabilities — Actuator endpoints (heapdump, env, loggers, mappings, shutdown), Spring Expression Language (SpEL) inje... |
| `hunt-sqli` | Hunting skill for sqli vulnerabilities. Built from 12 public bug bounty reports including modern NoSQL injection (Rocket.Chat CVE-2021-22911 MongoD... |
| `hunt-ssrf` | Hunting skill for ssrf vulnerabilities. Built from 15 public bug bounty reports including AWS metadata SSRF (HackerOne $25k Analytics PDF, Shopify... |
| `hunt-ssti` | Hunt server-side template injection (SSTI) across Jinja2 (Flask/Django), Twig (Symfony), Freemarker (Java), ERB (Rails), Spring, Velocity, Mako, Th... |
| `hunt-subdomain` | Hunting skill for subdomain takeover vulnerabilities. Includes modern provider fingerprints — Microsoft Azure DevOps `cloudapp.azure.com` regional-... |
| `hunt-supabase` | Hunt Supabase exploitation — Supabase anon key discovery in JS bundles, REST API table enumeration with anon key, Row Level Security (RLS) bypass v... |
| `hunt-tls-network` | Hunt TLS/SSL and DNS misconfigurations — missing HSTS (downgrade attack), weak cipher suites, expired/invalid certificates, mTLS bypass, missing SP... |
| `hunt-variant` | Variant analysis: once one bug is confirmed, hunt the same shape everywhere before moving on. Source mode runs a source->sink scan (variant_scan.py... |
| `hunt-webhook` | Hunt inbound and outbound webhook weaknesses: missing signature, weak or replayable signature, timestamp gaps, SSRF via callback URL, event injecti... |
| `hunt-websocket` | Hunt WebSocket vulnerabilities — Cross-Site WebSocket Hijacking (CSWSH), missing/weak Origin validation on the WS handshake, no per-message authent... |
| `hunt-wordpress` | Use when an authorized target exposes WordPress core, plugin, theme, REST, or XML-RPC behavior. |
| `hunt-write-gap` | Hunt read-protected write-gaping endpoints. PATCH/POST/DELETE without authorization while GET is protected. Agnostic: Supabase, Firebase, REST, Gra... |
| `hunt-xpath` | Hunt XPath injection in XML-backed search, login, SOAP and query endpoints. Covers auth bypass, boolean and substring extraction, error-based leaks... |
| `hunt-xs-leak` | Hunt cross-site leaks (XS-Leaks) that infer another user's state without reading the response. Covers frame counting, onload timing, cache probing,... |
| `hunt-xss` | Hunting skill for xss vulnerabilities. Built from 29 cited public bug bounty reports. Use when hunting xss on any target. For markup injection that... |
| `hunt-xxe` | Hunting skill for xxe vulnerabilities. Built from 10 public bug bounty reports including SVG-upload XXE, Office-doc (PPTX/DOCX) XXE, SOAP XXE, SAML... |
| `identity-impersonation` | Aggressive identity-trust abuse across helpdesk, SSO, email, invite, OAuth, session, MFA and brand surfaces: Ticket Trick, unverified signup, ident... |
| `ios-redteam-pipeline` | End-to-end iOS red-team pipeline — IPA acquisition (App Store extraction, TestFlight, enterprise/ad-hoc sideload), class-dump/Hopper/Ghidra static... |
| `jsmax` | Pointer only. Superseded by `js-endpoint-mining`, which owns this job. Kept so old references resolve: load `js-endpoint-mining` instead. |
| `llm-redteam` | Pointer only. Superseded by `hunt-llm-ai`, which owns this job. Kept so old references resolve: load `hunt-llm-ai` instead. |
| `m365-entra-attack` | Microsoft 365 / Entra ID red-team attack chain — current 2026 reality. AADSTS code reference, user enumeration vectors (with hardening status), Sma... |
| `mcp-server-audit` | Pointer only. Superseded by `hunt-mcp-security`, which owns this job. Kept so old references resolve: load `hunt-mcp-security` instead. |
| `meme-coin-audit` | Meme coin and token security audit — rug pull detection (honeypot, hidden mint, fee manipulation, LP lock bypass), Solana SPL token analysis (freez... |
| `mobile-pentest` | Mobile app pentest for bug bounty (Android APK + iOS IPA) — runtime-first workflow: install app, proxy through Burp/mitmproxy, drive the UI, captur... |
| `okta-attack` | Okta-as-IdP red-team attack chain — tenant discovery, user enumeration (multiple vectors), authentication flow analysis (factors enumeration, push-... |
| `password-spray-methodology` | End-to-end password spray playbook. User enumeration, lockout detection, password pattern generation, spray execution across all protocols, error c... |
| `patch-diff` | Invoke this skill when the task is recovering a vulnerability from a vendor fix: a CVE with a patch but no public PoC, Patch Tuesday triage, a dist... |
| `php2shell` | Invoke this skill when a task holds an LFI/file-inclusion finding on a PHP target (or needs to assess one) and the target may run PHP 5.4-8.5.11 wi... |
| `pii-hunter` | Elite PII (Personally Identifiable Information) leak hunting skill for authorized bug bounty and pentests. ALWAYS activate for: mass PII exposure,... |
| `rea` | Reverse-engineer binaries and application packages (ELF, PE, Mach-O, APK, IPA, HAP, WASM, ZIP/JAR containers, JavaScript bundles) through the rea M... |
| `security-arsenal` | Security payloads, bypass tables, wordlists, gf pattern names, always-rejected bug list, and conditionally-valid-with-chain table. Use when you nee... |
| `test-matrix` | Per-host, per-vulnerability-class test coverage matrix. One cell per host and bug class, each with status, result, evidence and priority. Computes... |
| `vmware-vcenter-attack` | VMware vSphere / vCenter Server external attack matrix — version fingerprinting, the high-impact CVE chain (CVE-2021-21972 vRealize unauth file upl... |
| `web2-vuln-classes` | Complete reference for 26 web2 bug classes with root causes, detection patterns, bypass tables, exploit techniques, and real paid examples. Covers... |
| `web3-audit` | Smart contract security audit — 10 DeFi bug classes (accounting desync, access control, incomplete path, off-by-one, oracle, ERC4626, reentrancy, f... |
| `wp-plugin-cve-hunt` | Systematic approach to finding and testing CVEs for identified WordPress plugins. Covers plugin discovery, version extraction from multiple sources... |
| `zendesk-hunt` | Find identity-trust failures in Zendesk-backed support portals. Classifies the support-portal redirect to find the brand federated identity, then t... |

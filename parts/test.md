# 02 - Test

90 skills.

| Skill | Purpose |
|---|---|
| `401-403-bypass` | Use when protected HTTP routes return 401 or 403. |
| `apk-redteam-pipeline` | End-to-end Android APK red-team pipeline — automated APK acquisition (Play Store + apkpure + apkmirror fallbac |
| `cloud-iam-deep` | Cloud IAM red-team attack chain across AWS, Azure, GCP — focused on EXTERNAL exploitation paths and post-crede |
| `enterprise-vpn-attack` | External SSL VPN / remote-access appliance attack matrix — Cisco ASA/AnyConnect, Fortinet FortiGate/FortiOS, C |
| `hunt-api-misconfig` | Hunt API security misconfiguration — mass assignment, prototype pollution, HTTP verb tampering. Mass assignmen |
| `hunt-aspnet` | Hunt ASP.NET-specific surface — ViewState deserialization (signed-only vs encrypted), machineKey recovery, dua |
| `hunt-ato` | Hunt account takeover taxonomy — 9 distinct paths to ATO, plus chains. Paths: (1) password reset flaws (host-h |
| `hunt-auth-bypass` | Hunting skill for auth bypass vulnerabilities. Built from 12 public disclosures (5 cited report URLs) across S |
| `hunt-brute-force` | Hunt Missing/Weak Rate Limiting — login brute force, OTP/2FA brute force (10^6 keyspace), password-reset-token |
| `hunt-business-logic` | Hunting skill for business logic vulnerabilities. Built from 12 public bug bounty reports. Covers coupon-race- |
| `hunt-cache-deception` | Hunt web cache deception where a private authenticated response is cached under a static-looking path and serv |
| `hunt-cache-poison` | Hunting skill for cache poison vulnerabilities. Built from 10 public bug bounty reports including X-Forwarded- |
| `hunt-captcha-bypass` | Hunt CAPTCHA Bypass — 6 distinct patterns: (1) CAPTCHA field simply omitted from the request (server-side vali |
| `hunt-cicd` | Hunt CI/CD pipeline vulnerabilities — GitHub Actions workflow injection (pull_request_target Pwnrequest + ${{  |
| `hunt-clickjacking` | Hunt Clickjacking — missing X-Frame-Options / CSP frame-ancestors lets an attacker embed the target page in an |
| `hunt-client-desync` | Hunt client-side desync (CSD) where a browser reuses a connection after a request the server parses differentl |
| `hunt-cloud-misconfig` | Hunt cloud / infrastructure misconfigurations. AWS: public S3 buckets (s3:GetObject anonymous), permissive buc |
| `hunt-cors` | Hunt CORS Misconfiguration — origin-reflection with credentials, null-origin trust, subdomain-regex bypass (un |
| `hunt-crlf` | Hunt CRLF injection and HTTP response splitting in redirects, headers, filenames, cookies and email fields. Te |
| `hunt-csrf` | Hunting skill for csrf vulnerabilities. Built from 15 public bug bounty reports including modern variants — Sa |
| `hunt-css-injection` | Hunt CSS injection where HTML is injectable but scripts are blocked. Extracts tokens and sensitive attributes  |
| `hunt-csv-injection` | Hunt spreadsheet formula injection in CSV, XLSX and PDF exports. Tests =, +, -, @, tab and CR prefixes, HYPERL |
| `hunt-deserialization` | Hunt Insecure Deserialization — Java gadget chains (ysoserial), PHP object injection (phpggc), Python pickle R |
| `hunt-dom` | Hunt client-side DOM vulnerabilities — DOM Clobbering (overwrite JS globals via HTML injection), PostMessage h |
| `hunt-email-injection` | Hunt email header injection in contact, invite, reset, support and share forms. Tests CR/LF, encoded and unico |
| `hunt-exceptional-conditions` | Hunt mishandling of exceptional conditions — feed an endpoint malformed/unexpected input (wrong type, broken J |
| `hunt-file-upload` | Hunt file upload bugs — RCE via webshell, XSS via SVG/HTML, SSRF via XXE in DOCX, path traversal via filename. |
| `hunt-fintech-graphql` | Hunt fintech-specific GraphQL vulnerabilities: money-movement mutations (transfers, redemptions, withdrawals,  |
| `hunt-firebase` | Hunt Firebase / Firestore / GCP exploitation — Firebase API key discovery in JS bundles, anonymous auth via si |
| `hunt-forgot-password` | Hunt Forgot Password / Account Recovery Authentication Flaws — 5 distinct patterns: (1) username enumeration v |
| `hunt-graphql` | Hunting skill for graphql vulnerabilities. Built from 12 public bug bounty reports across IDOR via node() / GI |
| `hunt-grpc` | Hunt gRPC vulnerabilities — server reflection enabled (enumerate all services/methods), missing authentication |
| `hunt-host-header` | Hunt Host Header Injection — password reset poisoning → ATO, web cache poisoning via unkeyed Host/X-Forwarded- |
| `hunt-hpp` | Hunt HTTP parameter pollution across query, body, headers and path. Tests duplicate keys, array syntax, bracke |
| `hunt-html-injection` | Hunt HTML Injection — user-supplied input is rendered as raw HTML in the response without sanitisation, allowi |
| `hunt-http-smuggling` | Hunt HTTP request smuggling (CL.TE, TE.CL, H2.CL, H2.TE). Cause: front-end proxy and back-end server disagree  |
| `hunt-idor` | Hunting skill for idor vulnerabilities. Built from 26 public bug bounty reports. Use when hunting idor on any  |
| `hunt-jwt-crypto` | Hunt JWT cryptographic failures — alg:none signature-stripping and RS256→HS256 key-confusion that let an attac |
| `hunt-k8s` | Hunt Kubernetes & Docker — API anonymous access, kubelet 10250 exec (SPDY/WebSocket, NOT plain POST) and the s |
| `hunt-laravel` | Hunt Laravel specific vulnerabilities — Debug mode leakage (APP_DEBUG=true exposes full stack trace + env vars |
| `hunt-ldap` | Hunt LDAP Injection and XPath Injection — authentication bypass, blind char-by-char attribute exfiltration, AD |
| `hunt-lfi` | Hunt Local File Inclusion (LFI), Remote File Inclusion (RFI), and Path Traversal — /etc/passwd read, log poiso |
| `hunt-llm-ai` | Hunt LLM/AI feature bugs — prompt injection, indirect injection, exfiltration via tool-use/markdown, ASCII smu |
| `hunt-mass-assignment` | Hunt mass assignment via sensitive field injection and ORM framework exploitation. |
| `hunt-mcp-security` | Hunt Model Context Protocol (MCP) vulnerabilities in AI-tool integration systems. |
| `hunt-mfa-bypass` | Hunt MFA / 2FA bypass — 7 distinct patterns. (1) MFA not enforced on sensitive endpoints (password change, ema |
| `hunt-nestjs` | Hunt NestJS-specific vulnerabilities: guard bypass, decorator gaps, and microservice auth drift. |
| `hunt-nextjs` | Hunt Next.js specific vulnerabilities — Server Actions arbitrary function execution, Middleware auth bypass vi |
| `hunt-nodejs` | Hunt Node.js specific vulnerabilities — Prototype Pollution → RCE chains (lodash/merge/assign), Express trust  |
| `hunt-nosqli` | Hunt NoSQL Injection — MongoDB operator injection ($where, $regex, $gt, $ne), CouchDB, Redis command injection |
| `hunt-ntlm-info` | Hunt NTLM/Negotiate information disclosure on internet-reachable IIS/SharePoint/Exchange. Anonymous NTLM Type- |
| `hunt-oauth` | Hunting skill for oauth vulnerabilities. Built from 19 public bug bounty reports. Use when hunting oauth on an |
| `hunt-open-redirect` | Hunt Open Redirect — all types including low-impact, chained to OAuth token theft → ATO, phishing chains. URL  |
| `hunt-prototype-pollution` | Hunt client-side and server-side prototype pollution for XSS, auth bypass, and RCE. |
| `hunt-race-condition` | Hunting skill for race condition vulnerabilities. Built from 12 public bug bounty reports including modern HTT |
| `hunt-rag-vector` | Hunt vector-store / embedding-layer weaknesses in RAG pipelines (OWASP LLM08 Vector and Embedding Weaknesses)  |
| `hunt-rce` | Hunting skill for rce vulnerabilities. Built from 67 public bug bounty reports. Use when hunting rce on any ta |
| `hunt-saml` | Hunt SAML / SSO attacks. Patterns: XML Signature Wrapping (XSW) — modify Assertion while keeping Signature val |
| `hunt-schema-enumeration` | Enumerate hidden tables, fields, and endpoints via API error hints. Agnostic across PostgREST, Zod, FastAPI, G |
| `hunt-session` | Hunt Session Management vulnerabilities — session fixation (no regeneration on login), insufficient invalidati |
| `hunt-sharepoint` | Hunt Microsoft SharePoint Server (2013/2016/2019/Subscription Edition) on-prem farms — anonymous endpoint enum |
| `hunt-springboot` | Hunt Spring Boot specific vulnerabilities — Actuator endpoints (heapdump, env, loggers, mappings, shutdown), S |
| `hunt-sqli` | Hunting skill for sqli vulnerabilities. Built from 12 public bug bounty reports including modern NoSQL injecti |
| `hunt-ssrf` | Hunting skill for ssrf vulnerabilities. Built from 15 public bug bounty reports including AWS metadata SSRF (H |
| `hunt-ssti` | Hunt server-side template injection (SSTI) across Jinja2 (Flask/Django), Twig (Symfony), Freemarker (Java), ER |
| `hunt-subdomain` | Hunting skill for subdomain takeover vulnerabilities. Includes modern provider fingerprints — Microsoft Azure  |
| `hunt-supabase` | Hunt Supabase exploitation — Supabase anon key discovery in JS bundles, REST API table enumeration with anon k |
| `hunt-tls-network` | Hunt TLS/SSL and DNS misconfigurations — missing HSTS (downgrade attack), weak cipher suites, expired/invalid  |
| `hunt-webhook` | Hunt inbound and outbound webhook weaknesses: missing signature, weak or replayable signature, timestamp gaps, |
| `hunt-websocket` | Hunt WebSocket vulnerabilities — Cross-Site WebSocket Hijacking (CSWSH), missing/weak Origin validation on the |
| `hunt-wordpress` | Use when an authorized target exposes WordPress core, plugin, theme, REST, or XML-RPC behavior. |
| `hunt-write-gap` | Hunt read-protected write-gaping endpoints. PATCH/POST/DELETE without authorization while GET is protected. Ag |
| `hunt-xpath` | Hunt XPath injection in XML-backed search, login, SOAP and query endpoints. Covers auth bypass, boolean and su |
| `hunt-xs-leak` | Hunt cross-site leaks (XS-Leaks) that infer another user's state without reading the response. Covers frame co |
| `hunt-xss` | Hunting skill for xss vulnerabilities. Built from 29 cited public bug bounty reports. Use when hunting xss on  |
| `hunt-xxe` | Hunting skill for xxe vulnerabilities. Built from 10 public bug bounty reports including SVG-upload XXE, Offic |
| `identity-impersonation` | Aggressive identity-trust abuse across helpdesk, SSO, email, invite, OAuth, session, MFA and brand surfaces: T |
| `ios-redteam-pipeline` | End-to-end iOS red-team pipeline — IPA acquisition (App Store extraction, TestFlight, enterprise/ad-hoc sidelo |
| `m365-entra-attack` | Microsoft 365 / Entra ID red-team attack chain — current 2026 reality. AADSTS code reference, user enumeration |
| `meme-coin-audit` | Meme coin and token security audit — rug pull detection (honeypot, hidden mint, fee manipulation, LP lock bypa |
| `okta-attack` | Okta-as-IdP red-team attack chain — tenant discovery, user enumeration (multiple vectors), authentication flow |
| `password-spray-methodology` | End-to-end password spray playbook. User enumeration, lockout detection, password pattern generation, spray ex |
| `security-arsenal` | Security payloads, bypass tables, wordlists, gf pattern names, always-rejected bug list, and conditionally-val |
| `test-matrix` | Per-host, per-vulnerability-class test coverage matrix. One cell per host and bug class, each with status, res |
| `vmware-vcenter-attack` | VMware vSphere / vCenter Server external attack matrix — version fingerprinting, the high-impact CVE chain (CV |
| `web3-audit` | Smart contract security audit — 10 DeFi bug classes (accounting desync, access control, incomplete path, off-b |
| `wp-plugin-cve-hunt` | Systematic approach to finding and testing CVEs for identified WordPress plugins. Covers plugin discovery, ver |
| `zendesk-hunt` | Find identity-trust failures in Zendesk-backed support portals. Classifies the support-portal redirect to find |
| `burp-mcp` | Burp Suite MCP tools: capture proxy traffic, replay/mutate in Repeater, bind evidence |
| `hunt-variant` | Variant analysis: one bug -> hunt the same source->sink / black-box shape everywhere |

## How the testing skills compose

Each testing skill carries four blocks:

- `EVIDENCE AND FALSE-POSITIVE DISCIPLINE` — request, response and control; labelled evidence; a 200 is not success; minimum proof; no impact, no finding.
- `SCOPE AND RATE` — authorized scope only, no DoS, spaced requests, owned accounts, stop on repeated 5xx.
- `ROUTING AND BOUNDARY` — what the skill owns, what it does not, and which skill to load for each kind of gap.
- `AGGRESSION HOOK` — the class-specific waypoint that must be pushed past before anything is reported.
- `Planner output` — the machine artifact (`state/tests/<skill>/results.jsonl`) with a `next_skill` field.

The handoff is always the same shape: a confirmed result leaves the testing skill and enters `escalation-on-landing`; a campaign that needs one path to an asset goes to `total-kill`; composition goes to `chain-hunt`; proof goes to `verification-gate`.

Class families and their escalation ceilings: injection (auth bypass, data, execution), access (write, cross-tenant, admin), client (session, token, privileged origin), wire (second victim, cache poison, credential capture), cloud (role, data, control), platform (demonstrated exploitability), mobile (token delivery, session swap on a non-rooted device), LLM (tool abuse, exfiltration), business (funds, entitlement).

# Skill categories

A category is a launch shortcut, not a skill. It names a set and an entry point, so
"run the hostile skills" or "testing" loads the right set instead of one guess.

| Category | Entry | Count | Triggers |
|---|---|---|---|
| `recon` | `asset-harvest` | 22 | recon, surface, discovery, assets |
| `testing` | `test-matrix` | 92 | testing, test, hunt |
| `injection` | `hunt-rce` | 16 | injection, rce, execution, sqli, ssti, xxe |
| `auth` | `hunt-auth-bypass` | 15 | auth, authz, login, session, ato, sso, jwt, mfa |
| `access` | `hunt-idor` | 4 | access, idor, authorization, bola, bfla |
| `client` | `hunt-xss` | 4 | client, xss, dom, browser |
| `infra` | `hunt-graphql` | 19 | infra, protocol, cache, smuggling, graphql |
| `cloud` | `hunt-cloud-misconfig` | 13 | cloud, iam, kubernetes, entra, okta, vpn |
| `platform` | `hunt-wordpress` | 8 | platform, framework, wordpress, laravel, nextjs |
| `mobile` | `apk-redteam-pipeline` | 3 | mobile, android, ios, apk, ipa |
| `ai` | `hunt-llm-ai` | 5 | ai, llm, mcp, agent, rag, prompt |
| `web3` | `web3-audit` | 2 | web3, contract, chain |
| `business` | `hunt-business-logic` | 1 | business, logic, money, price, billing |
| `escalation` | `escalation-on-landing` | 4 | escalation, escalate |
| `kill` | `total-kill` | 2 | kill, total, kill, asset |
| `chaining` | `chain-hunt` | 3 | chain, chaining, compose, combine |
| `verification` | `verification-gate` | 2 | verification, proof, prove |
| `reporting` | `report-director` | 9 | report, reporting, write, submission |
| `hostile` | `hostile-gate-runner` | 5 | hostile, gate, triager, judge |
| `audit` | `what-did-imiss` | 9 | audit, fact, auditor, miss, coverage |
| `memory` | `obsidian-memory` | 2 | memory, obsidian, vault, hub, notes |
| `orchestration` | `campaign-autopilot` | 5 | orchestration, campaign, loop, roles |
| `tooling` | `security-arsenal` | 5 | tooling, arsenal, matrix, burp |

## Skill membership

### Recon and surface (`recon`)

`api-spec-recon`, `asset-harvest`, `bb-local-toolkit`, `historical-sweep`, `host-coverage`, `hub-lead-nodes`, `hunt-metrics-exposure`, `hunt-shadow-api`, `info-disclosure`, `js-deobfuscation`, `js-endpoint-mining`, `mobile-recon`, `osint-footprint`, `recon-ledger`, `recon-scope-triage`, `redteam-mindset`, `regression-hunting`, `scope-policy`, `supply-chain-attack-recon`, `url-js-harvest`, `url-normalization`, `visual-tech-recon`

### All testing (`testing`)

`401-403-bypass`, `apk-redteam-pipeline`, `burp-mcp`, `cloud-iam-deep`, `enterprise-vpn-attack`, `hunt-api-misconfig`, `hunt-aspnet`, `hunt-ato`, `hunt-auth-bypass`, `hunt-brute-force`, `hunt-business-logic`, `hunt-cache-deception`, `hunt-cache-poison`, `hunt-captcha-bypass`, `hunt-cicd`, `hunt-clickjacking`, `hunt-client-desync`, `hunt-cloud-misconfig`, `hunt-cors`, `hunt-crlf`, `hunt-csrf`, `hunt-css-injection`, `hunt-csv-injection`, `hunt-dependency-confusion`, `hunt-deserialization`, `hunt-dom`, `hunt-email-injection`, `hunt-exceptional-conditions`, `hunt-file-upload`, `hunt-fintech-graphql`, `hunt-firebase`, `hunt-forgot-password`, `hunt-graphql`, `hunt-grpc`, `hunt-host-header`, `hunt-hpp`, `hunt-html-injection`, `hunt-http-smuggling`, `hunt-idor`, `hunt-jwt-crypto`, `hunt-k8s`, `hunt-laravel`, `hunt-ldap`, `hunt-lfi`, `hunt-llm-ai`, `hunt-mass-assignment`, `hunt-mcp-security`, `hunt-mfa-bypass`, `hunt-nestjs`, `hunt-nextjs`, `hunt-nodejs`, `hunt-nosqli`, `hunt-ntlm-info`, `hunt-oauth`, `hunt-open-redirect`, `hunt-padding-oracle`, `hunt-prototype-pollution`, `hunt-race-condition`, `hunt-rag-vector`, `hunt-rce`, `hunt-saml`, `hunt-schema-enumeration`, `hunt-session`, `hunt-sharepoint`, `hunt-springboot`, `hunt-sqli`, `hunt-ssrf`, `hunt-ssti`, `hunt-subdomain`, `hunt-supabase`, `hunt-tls-network`, `hunt-variant`, `hunt-webhook`, `hunt-websocket`, `hunt-wordpress`, `hunt-write-gap`, `hunt-xpath`, `hunt-xs-leak`, `hunt-xss`, `hunt-xxe`, `identity-impersonation`, `ios-redteam-pipeline`, `m365-entra-attack`, `meme-coin-audit`, `okta-attack`, `password-spray-methodology`, `security-arsenal`, `test-matrix`, `vmware-vcenter-attack`, `web3-audit`, `wp-plugin-cve-hunt`, `zendesk-hunt`

### Injection and execution (`injection`)

`hunt-crlf`, `hunt-css-injection`, `hunt-csv-injection`, `hunt-deserialization`, `hunt-email-injection`, `hunt-file-upload`, `hunt-html-injection`, `hunt-ldap`, `hunt-lfi`, `hunt-nosqli`, `hunt-rce`, `hunt-sqli`, `hunt-ssti`, `hunt-xpath`, `hunt-xxe`, `phpinfo-to-rce`

### Authentication and identity (`auth`)

`401-403-bypass`, `hunt-ato`, `hunt-auth-bypass`, `hunt-brute-force`, `hunt-captcha-bypass`, `hunt-cors`, `hunt-csrf`, `hunt-forgot-password`, `hunt-jwt-crypto`, `hunt-mfa-bypass`, `hunt-oauth`, `hunt-saml`, `hunt-session`, `identity-impersonation`, `password-spray-methodology`

### Access control (`access`)

`hunt-api-misconfig`, `hunt-idor`, `hunt-mass-assignment`, `hunt-write-gap`

### Client-side (`client`)

`hunt-clickjacking`, `hunt-dom`, `hunt-xs-leak`, `hunt-xss`

### Web infrastructure and protocols (`infra`)

`client-reverse`, `hunt-cache-deception`, `hunt-cache-poison`, `hunt-client-desync`, `hunt-exceptional-conditions`, `hunt-fintech-graphql`, `hunt-graphql`, `hunt-grpc`, `hunt-host-header`, `hunt-hpp`, `hunt-http-smuggling`, `hunt-metrics-exposure`, `hunt-ntlm-info`, `hunt-schema-enumeration`, `hunt-shadow-api`, `hunt-subdomain`, `hunt-tls-network`, `hunt-webhook`, `hunt-websocket`

### Cloud and enterprise (`cloud`)

`cloud-iam-deep`, `cloud-pentest`, `enterprise-vpn-attack`, `hunt-cicd`, `hunt-cloud-misconfig`, `hunt-firebase`, `hunt-k8s`, `hunt-sharepoint`, `hunt-supabase`, `m365-entra-attack`, `okta-attack`, `supply-chain-attack-recon`, `vmware-vcenter-attack`

### Frameworks and CMS (`platform`)

`hunt-aspnet`, `hunt-laravel`, `hunt-nestjs`, `hunt-nextjs`, `hunt-nodejs`, `hunt-springboot`, `hunt-wordpress`, `wp-plugin-cve-hunt`

### Mobile (`mobile`)

`apk-redteam-pipeline`, `ios-redteam-pipeline`, `mobile-pentest`

### AI and MCP (`ai`)

`hunt-llm-ai`, `hunt-mcp-security`, `hunt-rag-vector`, `llm-redteam`, `mcp-server-audit`

### Web3 (`web3`)

`meme-coin-audit`, `web3-audit`

### Business logic and money (`business`)

`hunt-business-logic`

### Escalation (`escalation`)

`escalation-attempts`, `escalation-ladders`, `escalation-on-landing`, `escalation-thinking`

### Kill sequencing (`kill`)

`kill-shot`, `total-kill`

### Chaining (`chaining`)

`chain-hunt`, `exploit-completion`, `hunt-variant`

### Verification (`verification`)

`impact-first`, `verification-gate`

### Reporting (`reporting`)

`bugcrowd-report`, `bugcrowd_report_template`, `evidence-hygiene`, `evidence-pack`, `hackerone-report`, `redteam-report-template`, `report-director`, `report-lifecycle`, `zendesk-report`

### Hostile gate (`hostile`)

`hostile-gate-judge`, `hostile-gate-runner`, `hostile-triager`, `hostile-triager-mock`, `sandbox-triager-mock-run`

### Audit (`audit`)

`advisor-consult`, `expansion-loop`, `lead-watchdog`, `mid-engagement-ir-detection`, `state-log`, `steering-gate`, `triage-audit`, `triage-validation`, `what-did-imiss`

### Memory and hub (`memory`)

`lead-file`, `obsidian-memory`

### Orchestration (`orchestration`)

`agent-roles`, `campaign-autopilot`, `category-loop`, `directory-organizer`, `route-skills`

### Tooling and reference (`tooling`)

`burp-mcp`, `jsmax`, `security-arsenal`, `test-matrix`, `web2-vuln-classes`

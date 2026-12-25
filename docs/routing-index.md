# Routing index

Generated from every skill's `ROUTING AND BOUNDARY` table. Read this once instead of loading skills to find the right one.

## Parts

- **01 - RECON** — `api-recon`, `api-spec-recon`, `asset-harvest`, `bb-local-toolkit`, `bbot-recon`, `browse-browser`, `caido-traffic`, `cloud-recon`, `code-leak-recon`, `content-discovery`, `estate-discovery`, `graphql-ws-grpc-recon`, `historical-sweep`, `host-coverage`, `hub-lead-nodes`, `hunt-metrics-exposure`, `hunt-shadow-api`, `info-disclosure`, `js-bundle-diffing`, `js-deobfuscation`, `js-endpoint-mining`, `mobile-recon`, `osint-footprint`, `playwright-cli`, `recon-ai-llm`, `recon-binary-apps`, `recon-injection-mapping`, `recon-ledger`, `recon-oauth-dcr`, `recon-push-notifications`, `recon-scope-triage`, `recon-secrets-config`, `redteam-mindset`, `regression-hunting`, `scope-policy`, `scopesentry`, `supply-chain-attack-recon`, `takeover-recon`, `tech-cve-triage`, `url-js-harvest`, `url-normalization`, `visual-tech-recon`
- **02 - TEST** — `401-403-bypass`, `agentic-app-audit`, `api-security`, `apk-redteam-pipeline`, `argus`, `category-loop`, `cicd-security`, `client-reverse`, `cloud-iam-deep`, `cloud-pentest`, `codeaudit`, `credential-attack`, `edr-bypass-re`, `enterprise-vpn-attack`, `graphql-audit`, `hunt-ai-surface`, `hunt-api-misconfig`, `hunt-aspnet`, `hunt-ato`, `hunt-auth-bypass`, `hunt-binary-apps`, `hunt-brute-force`, `hunt-business-logic`, `hunt-cache-deception`, `hunt-cache-poison`, `hunt-captcha-bypass`, `hunt-cicd`, `hunt-clickjacking`, `hunt-client-desync`, `hunt-cloud-misconfig`, `hunt-cors`, `hunt-crlf`, `hunt-csrf`, `hunt-css-injection`, `hunt-csv-injection`, `hunt-dependency-confusion`, `hunt-deserialization`, `hunt-desktop-app`, `hunt-dom`, `hunt-email-injection`, `hunt-exceptional-conditions`, `hunt-file-upload`, `hunt-fintech-graphql`, `hunt-firebase`, `hunt-forgot-password`, `hunt-graphql`, `hunt-grpc`, `hunt-host-header`, `hunt-hpp`, `hunt-html-injection`, `hunt-http-smuggling`, `hunt-idor`, `hunt-jwt-crypto`, `hunt-k8s`, `hunt-laravel`, `hunt-ldap`, `hunt-lfi`, `hunt-llm-ai`, `hunt-mass-assignment`, `hunt-mcp-security`, `hunt-mfa-bypass`, `hunt-mobile-api`, `hunt-nestjs`, `hunt-nextjs`, `hunt-nodejs`, `hunt-nosqli`, `hunt-ntlm-info`, `hunt-oauth`, `hunt-oauth-dcr`, `hunt-open-redirect`, `hunt-padding-oracle`, `hunt-prototype-pollution`, `hunt-push-notifications`, `hunt-race-condition`, `hunt-rag-vector`, `hunt-rce`, `hunt-saml`, `hunt-schema-enumeration`, `hunt-secrets-config`, `hunt-session`, `hunt-sharepoint`, `hunt-springboot`, `hunt-sqli`, `hunt-ssrf`, `hunt-ssti`, `hunt-subdomain`, `hunt-supabase`, `hunt-tls-network`, `hunt-variant`, `hunt-webhook`, `hunt-websocket`, `hunt-wordpress`, `hunt-write-gap`, `hunt-xpath`, `hunt-xs-leak`, `hunt-xss`, `hunt-xxe`, `identity-impersonation`, `ios-redteam-pipeline`, `jsmax`, `llm-redteam`, `m365-entra-attack`, `mcp-server-audit`, `meme-coin-audit`, `mobile-pentest`, `okta-attack`, `password-spray-methodology`, `patch-diff`, `php2shell`, `pii-hunter`, `rea`, `security-arsenal`, `test-matrix`, `vmware-vcenter-attack`, `web2-vuln-classes`, `web3-audit`, `wp-plugin-cve-hunt`, `zendesk-hunt`
- **03 - ESCALATION** — `bug-chaining`, `chain-hunt`, `cross-company-impact-matrix`, `escalation-attempts`, `escalation-ladders`, `escalation-on-landing`, `escalation-thinking`, `phpinfo-to-rce`, `route-skills`, `total-kill`
- **04 - VERIFICATION** — `evidence-hygiene`, `evidence-pack`, `exploit-completion`, `steering-gate`, `triage-validation`, `verification-gate`
- **05 - REPORT** — `bugcrowd-report`, `hackerone-report`, `redteam-report-template`, `report-director`, `report-lifecycle`, `zendesk-report`
- **06 - TRIAGER-AUDIT** — `advisor-consult`, `agent-roles`, `artex-campaign-workflow`, `artex-task-builder`, `campaign-autopilot`, `expansion-loop`, `hostile-gate-judge`, `hostile-gate-runner`, `hostile-triager`, `hostile-triager-mock`, `impact-first`, `johnwick`, `lead-file`, `lead-watchdog`, `mid-engagement-ir-detection`, `omni-killchain`, `sandbox-triager-mock-run`, `state-log`, `subq-council`, `triage-audit`, `what-did-imiss`
- **07 - NOTES** — `directory-organizer`, `kill-shot`, `obsidian-memory`

## Intent to skill

| If you need | Load |
|---|---|
| 401/403 on the hop | `401-403-bypass`, `hunt-auth-bypass`, `hunt-write-gap` |
| API roots found | `api-recon`, `api-spec-recon` |
| API shape, batching, schema | `hunt-graphql`, `hunt-grpc`, `hunt-websocket` |
| API surface | `api-recon`, `api-spec-recon` |
| API surface on storage | `api-recon` |
| ARTEX finding needs escalation / reward-anchor pivot | `bug-chaining`, `chain-hunt`, `cross-company-impact-matrix`, `escalation-on-landing`, `escalation-thinking`, `expansion-loop`, `total-kill`, `what-did-imiss` |
| CI/CD or build supply chain | `hunt-cicd`, `supply-chain-attack-recon` |
| CI/config exposure | `hunt-cicd`, `supply-chain-attack-recon` |
| DNS detail | `host-coverage` |
| GET is protected but PATCH/POST/DELETE are not | `hunt-write-gap` |
| GraphQL testing | `hunt-fintech-graphql`, `hunt-graphql` |
| GraphQL-specific hunting | `hunt-graphql` |
| JS operations | `js-endpoint-mining` |
| JS-derived endpoints | `js-endpoint-mining`, `url-js-harvest` |
| JS-driven paths | `js-endpoint-mining`, `url-js-harvest` |
| JWT cryptographic forgery is the angle | `hunt-jwt-crypto` |
| LLM, agent or MCP | `hunt-llm-ai`, `hunt-mcp-security`, `hunt-rag-vector` |
| MCP authz/tools | `hunt-mcp-security` |
| MCP token | `hunt-mcp-security` |
| MCP tools | `hunt-mcp-security` |
| OAuth flow abuse is the angle | `hunt-oauth` |
| PII data proof | `hunt-idor`, `info-disclosure` |
| RAG poisoning/tenant | `hunt-rag-vector` |
| REST misconfig | `hunt-api-misconfig` |
| REST surface | `api-recon`, `api-spec-recon` |
| SSRF into metadata | `hunt-ssrf` |
| URL harvest beyond API paths | `url-js-harvest` |
| a C1 path from a surface | `total-kill` |
| a C1 path from these assets | `total-kill` |
| a C1 path from these specs | `total-kill` |
| a candidate needs formal proof | `verification-gate` |
| a chain link exists but the transition will not fire | `exploit-completion` |
| a claim needs a reality check from the log | `state-log` |
| a class hunt on an API endpoint | `hunt-api-misconfig` |
| a company profile is missing or thin | `asset-harvest`, `host-coverage`, `osint-footprint` |
| a detection gap needs a hunt test | `hunt-variant` |
| a discovered asset must enter the campaign asset ledger | `asset-harvest` |
| a discovered endpoint could complete a chain | `chain-hunt` |
| a failed verdict goes back to the author | `report-director` |
| a finding exists, needs strength | `escalation-on-landing` |
| a finding is undervalued | `escalation-on-landing`, `escalation-thinking` |
| a finding landed | `escalation-on-landing` |
| a headless copy is also blocked | `exploit-completion`, `hunt-llm-ai` |
| a hole in the chain nobody has tested | `hunt-variant`, `what-did-imiss` |
| a host has no disposition | `host-coverage` |
| a lead joins another finding | `chain-hunt` |
| a lead must be classified | `triage-validation` |
| a lead should become one path to an asset | `total-kill` |
| a log or session file must be included | `hunt-lfi` |
| a moved artifact must be proven before handoff | `verification-gate` |
| a price quirk needs a sibling endpoint | `hunt-variant` |
| a primitive appeared while mapping | `escalation-on-landing` |
| a primitive surfaced while mapping | `escalation-on-landing` |
| a proven claim needs its evidence node | `verification-gate` |
| a queue or session payload must deserialize | `hunt-deserialization` |
| a real exposure | `info-disclosure`, `recon-secrets-config` |
| a report is filed or decided | `report-lifecycle` |
| a scan result should drive the next kill path | `total-kill` |
| a second instance of the same chain shape | `hunt-variant` |
| a secret or credential surfaced | `escalation-on-landing`, `info-disclosure` |
| a secret surfaced | `escalation-on-landing`, `info-disclosure` |
| a spec for an API found here | `api-recon`, `api-spec-recon` |
| a stalled hunt needs new angles | `lead-watchdog` |
| a template or cache write must compile | `hunt-ssti` |
| a write became a finding | `escalation-on-landing` |
| a write lands in a served origin | `chain-hunt`, `hunt-xss` |
| after a confirmed forge | `escalation-on-landing` |
| after landing | `route-skills` |
| after seeding, start testing | `report-lifecycle` |
| aggregate + feed hub | `hub-lead-nodes` |
| an angle needs depth, not breadth | `escalation-on-landing` |
| an archived route needs an auth test | `hunt-auth-bypass` |
| an edge is proven and needs a chain | `chain-hunt` |
| an edge is the strongest way to Critical | `escalation-on-landing`, `total-kill` |
| an edge needs a test task | `artex-task-builder` |
| an endpoint needs an object test | `hunt-idor` |
| answer the hard questions | `hostile-gate-judge` |
| app config | `mobile-recon`, `recon-binary-apps` |
| app entry | `hunt-binary-apps` |
| app hosts mapped like web | `asset-harvest` |
| archived and legacy assets | `historical-sweep` |
| archived or historical write candidates | `historical-sweep` |
| attempt succeeded, needs formal proof | `verification-gate` |
| before delivery | `hostile-gate-judge`, `hostile-gate-runner` |
| before delivery, run the gate | `hostile-gate-runner` |
| browser-driven runtime exploration | `browse-browser` |
| browser-side execution | `hunt-cors`, `hunt-csrf`, `hunt-dom`, `hunt-xss` |
| bucket access | `hunt-cloud-misconfig` |
| bucket/origin | `hunt-cloud-misconfig` |
| cached or shared response | `hunt-cache-deception`, `hunt-cache-poison` |
| campaign is drifting or needs role clarity | `advisor-consult`, `agent-roles`, `campaign-autopilot` |
| campaign stalled or drifting | `advisor-consult`, `campaign-autopilot`, `steering-gate` |
| cannot prove it cleanly | `evidence-hygiene`, `evidence-pack`, `verification-gate` |
| captured traffic to replay | `caido-traffic` |
| captured traffic via the proxy | `caido-traffic` |
| chain has a hole | `hunt-variant`, `what-did-imiss` |
| chain the forged state to an asset | `chain-hunt`, `total-kill` |
| chain to asset | `chain-hunt`, `total-kill` |
| chain two leads | `chain-hunt` |
| cloud identity or storage | `cloud-iam-deep`, `hunt-cloud-misconfig` |
| cloud key escalation | `cloud-iam-deep` |
| combine this finding with another | `chain-hunt` |
| combine with another finding | `chain-hunt` |
| company identity | `osint-footprint` |
| confirm | `chain-hunt`, `escalation-on-landing` |
| confirmed RCE/impact | `chain-hunt`, `escalation-on-landing` |
| confirmed access | `escalation-on-landing` |
| consent identity | `hunt-ato`, `identity-impersonation` |
| container or cluster | `enterprise-vpn-attack`, `hunt-k8s` |
| cookies/email impact | `identity-impersonation` |
| corpus too thin or roots missing | `asset-harvest`, `host-coverage` |
| coverage doubt | `what-did-imiss` |
| coverage doubt or a suspected skip | `recon-ledger`, `what-did-imiss` |
| coverage doubt surfaced by the survey | `what-did-imiss` |
| coverage gap suspected | `expansion-loop`, `what-did-imiss` |
| coverage gaps, not just disposition | `what-did-imiss` |
| coverage is thin | `expansion-loop`, `host-coverage`, `recon-ledger`, `test-matrix` |
| dangling DNS or takeover | `hunt-subdomain` |
| decide the next big move | `total-kill` |
| decide whether this deserves more loops | `impact-first`, `total-kill` |
| decide whether variants reach an asset | `total-kill` |
| deeper name discovery | `asset-harvest` |
| deeplink / redirect to test | `hunt-oauth`, `identity-impersonation` |
| deeplink auth | `hunt-binary-apps`, `hunt-oauth` |
| deeplink/OAuth | `hunt-oauth`, `identity-impersonation` |
| deeplink/OAuth test | `hunt-oauth`, `identity-impersonation` |
| deeplink/protocol | `hunt-oauth`, `hunt-open-redirect` |
| derive platform submission | `bugcrowd-report`, `hackerone-report`, `redteam-report-template`, `zendesk-report` |
| duplicate or scope doubt | `triage-audit`, `triage-validation` |
| endpoint mining from a JS bundle | `js-endpoint-mining` |
| endpoints crawled deeper | `url-js-harvest`, `url-normalization` |
| endpoints crawled/mined deeper | `js-endpoint-mining`, `url-js-harvest` |
| endpoints from JS bundles | `js-endpoint-mining` |
| endpoints on the stack host | `js-endpoint-mining`, `url-js-harvest` |
| endpoints/params deeper | `js-endpoint-mining`, `url-js-harvest` |
| engine defect while building | `state-log` |
| escalate | `escalation-on-landing` |
| evidence packaging | `evidence-pack` |
| execute the reproduction in isolation | `sandbox-triager-mock-run` |
| exploit .env/db | `hunt-secrets-config` |
| exploit the chain | `hunt-oauth-dcr` |
| final hostile gate | `hostile-gate-judge`, `hostile-gate-runner`, `sandbox-triager-mock-run` |
| finding proof is incomplete / re-verification | `evidence-hygiene`, `evidence-pack`, `triage-validation`, `verification-gate` |
| findings proof | `chain-hunt`, `escalation-on-landing`, `verification-gate` |
| forge admin then hit admin-only | `hunt-ato`, `hunt-auth-bypass` |
| formal proof before report | `verification-gate` |
| found a variant, escalate it | `escalation-on-landing` |
| front-end and back-end disagree | `hunt-client-desync`, `hunt-http-smuggling` |
| gRPC testing | `hunt-grpc` |
| gate passed, write the report | `report-director` |
| generic flows | `hunt-oauth` |
| generic oauth | `hunt-ato`, `hunt-oauth` |
| goals must follow a group-level priority | `cross-company-impact-matrix` |
| graph gaps / what was missed | `what-did-imiss` |
| hidden or undocumented endpoints | `hunt-schema-enumeration`, `hunt-shadow-api`, `js-endpoint-mining` |
| historical/archived roots | `historical-sweep` |
| host coverage must be proven complete | `host-coverage` |
| host-level asset inventory | `asset-harvest` |
| hosts discovered from pivot | `asset-harvest` |
| identity | `osint-footprint` |
| identity provider | `m365-entra-attack`, `okta-attack`, `zendesk-hunt` |
| inbox authz | `hunt-idor` |
| inbox object authz | `hunt-idor` |
| input rejected by a filter | `escalation-on-landing` |
| input validation on a REST endpoint | `hunt-api-misconfig` |
| is this worth the spend | `impact-first` |
| it needs formal proof | `verification-gate` |
| judge the bundle | `hostile-gate-judge` |
| key blast radius | `hunt-secrets-config`, `recon-secrets-config` |
| key escalate | `cloud-iam-deep`, `hunt-secrets-config` |
| key exploitation | `hunt-secrets-config` |
| key opens cloud | `cloud-iam-deep` |
| key works | `escalation-on-landing` |
| key/config | `hunt-secrets-config` |
| leaked keys | `hunt-secrets-config`, `recon-secrets-config` |
| leaked provider key | `cloud-iam-deep`, `hunt-secrets-config` |
| likely duplicate of a filed item | `triage-audit`, `triage-validation` |
| make a weak lead strong | `escalation-on-landing` |
| mapping is done and the class needs testing | `total-kill` |
| missed surface | `what-did-imiss` |
| mobile API authz | `hunt-mobile-api` |
| mobile app or deep link | `apk-redteam-pipeline`, `hunt-subdomain`, `ios-redteam-pipeline` |
| mobile versions | `mobile-recon` |
| mobile/desktop apps | `mobile-recon`, `recon-binary-apps` |
| money, price, seats, credits | `hunt-business-logic`, `hunt-fintech-graphql` |
| more hosts | `asset-harvest`, `host-coverage` |
| more live JS | `js-endpoint-mining`, `url-js-harvest` |
| more names | `asset-harvest`, `historical-sweep` |
| more versions | `info-disclosure`, `visual-tech-recon` |
| need a session or identity | `hunt-ato`, `hunt-session`, `identity-impersonation` |
| need one path from surface to an asset | `total-kill` |
| need the attempt executed and recorded | `escalation-attempts` |
| need the concrete moves for this class | `escalation-on-landing` |
| need the escalation rules around this playbook | `escalation-on-landing` |
| need to build/repair/seed the ARTEX task, policy upload, `[URGENT]` goals | `artex-task-builder` |
| no ladder for this class | `escalation-on-landing` |
| no primitive at all | `asset-harvest`, `host-coverage`, `js-endpoint-mining`, `url-js-harvest` |
| not sure what was missed | `what-did-imiss` |
| object authz | `hunt-idor` |
| object or tenant boundary | `hunt-api-misconfig`, `hunt-idor`, `hunt-mass-assignment` |
| one finding, no composition yet | `escalation-on-landing` |
| one path to an asset should be a node | `total-kill` |
| origin IP exploitation | `cloud-pentest`, `hunt-cloud-misconfig` |
| os/cmd | `hunt-rce` |
| ownership | `recon-scope-triage` |
| ownership of an asset must be decided | `recon-scope-triage` |
| ownership or scope question | `recon-scope-triage`, `scope-policy` |
| ownership questions | `recon-scope-triage`, `scope-policy` |
| param injection mapping | `recon-injection-mapping` |
| pinning / runtime | `mobile-pentest` |
| platform field trimming | `bugcrowd-report`, `hackerone-report` |
| platform fields and caps | `bugcrowd-report`, `hackerone-report` |
| policy class unclear | `scope-policy` |
| promote to operator review / record filing or verdict | `report-lifecycle` |
| prompt injection | `hunt-llm-ai` |
| prompt injection/tool abuse | `hunt-llm-ai` |
| proof complete, needs a report | `report-director` |
| proof exists but the evidence package is thin | `evidence-hygiene`, `evidence-pack` |
| proof gate | `verification-gate` |
| proof only works in a lab | `exploit-completion` |
| prove a variant | `verification-gate` |
| prove the result | `verification-gate` |
| provenance node for a lead | `obsidian-memory` |
| re-run the evidence in isolation | `sandbox-triager-mock-run` |
| ready to prove it | `verification-gate` |
| ready to write | `report-director` |
| real traffic | `browse-browser`, `caido-traffic` |
| recon corpus thin / missing hosts, JS, APIs | `api-recon`, `asset-harvest`, `host-coverage`, `recon-ledger`, `url-js-harvest` |
| record this attempt | `escalation-attempts` |
| recovered hosts mapped like the web | `asset-harvest` |
| resolve/vhost/wildcard detail | `host-coverage` |
| results ready to file | `report-director`, `report-lifecycle` |
| role or orchestration question | `agent-roles` |
| run and record one attempt in isolation | `escalation-attempts` |
| runtime pinning | `apk-redteam-pipeline`, `mobile-pentest` |
| runtime workflow | `apk-redteam-pipeline`, `ios-redteam-pipeline`, `mobile-pentest` |
| same shape elsewhere | `hunt-variant` |
| scope conflict | `scope-policy` |
| scope conflict or policy ambiguity | `scope-policy` |
| second factor in the way | `hunt-mfa-bypass` |
| secrets exploitation | `hunt-secrets-config` |
| secrets in artifacts | `info-disclosure`, `js-endpoint-mining` |
| secrets in packages | `info-disclosure` |
| sequence attempts into one path to a terminal asset | `total-kill` |
| server-side fetch | `hunt-ssrf` |
| shared asset unseen in the graph | `hub-lead-nodes`, `obsidian-memory` |
| signed or obfuscated client traffic | `hunt-api-misconfig`, `js-deobfuscation` |
| something untested is suspected | `what-did-imiss` |
| something untested is undermining the proof | `what-did-imiss` |
| source parity is unclear | `recon-ledger` |
| source recovery | `js-deobfuscation` |
| spec versions | `api-spec-recon` |
| ssrf/redirect | `hunt-open-redirect`, `hunt-ssrf` |
| supply chain | `supply-chain-attack-recon` |
| surface mapped, no class identified | `security-arsenal`, `test-matrix` |
| suspect an untested surface is hiding the answer | `what-did-imiss` |
| task needs strong goals | `escalation-on-landing`, `total-kill` |
| template | `hunt-ssti` |
| template, query, command, path | `hunt-crlf`, `hunt-lfi`, `hunt-nosqli`, `hunt-rce`, `hunt-sqli`, `hunt-ssti`, `hunt-xxe` |
| testing | `graphql-audit`, `hunt-graphql`, `hunt-websocket` |
| the API surface is not mapped yet | `api-recon` |
| the CAPTCHA is the only gate | `hunt-captcha-bypass` |
| the GraphQL layer sits in front of a ledger, wallet or payment backend | `hunt-fintech-graphql` |
| the IdP-initiated flow is CSRF-shaped | `hunt-csrf` |
| the LFI is turnable into RCE by another chain | `hunt-rce` |
| the OTP has no rate limit | `hunt-brute-force` |
| the `kid` or `jku` sink reaches a query | `hunt-sqli` |
| the `state` parameter is missing or reusable | `hunt-csrf` |
| the advisory must survive the hostile gate | `hostile-gate-runner` |
| the app's web/API surface | `api-recon`, `js-endpoint-mining` |
| the assertion grants a session and can be replayed | `hunt-session` |
| the asset must be a node in the vault | `obsidian-memory` |
| the asset must be checked in the ownership question | `recon-scope-triage` |
| the attempt will not fire | `exploit-completion` |
| the auth bypass is the entry to a full account takeover | `hunt-auth-bypass` |
| the backend is Supabase/PostgREST | `hunt-supabase` |
| the base report | `report-director` |
| the base report and the package | `report-director` |
| the base report before derivation | `report-director` |
| the binary finding is confirmed and needs to get stronger | `escalation-on-landing` |
| the body is merged into an object prototype | `hunt-prototype-pollution` |
| the browser must drive a logged-in flow first | `browse-browser` |
| the browser proves an auth or IDOR story | `hunt-ato`, `hunt-idor` |
| the browser step confirmed a vulnerability | `triage-validation` |
| the campaign is stalled or drifting | `campaign-autopilot`, `total-kill` |
| the campaign needs a next path | `total-kill` |
| the campaign needs one path to an asset | `total-kill` |
| the campaign should relaunch the angles | `campaign-autopilot` |
| the campaign should run without prompts | `campaign-autopilot` |
| the candidate needs live proof | `verification-gate` |
| the capture needs a package | `evidence-pack` |
| the chain is built and needs proof | `verification-gate` |
| the chain should be readable in the vault | `obsidian-memory` |
| the chain should be visible in the graph | `chain-hunt` |
| the claim needs proof before filing | `verification-gate` |
| the claim needs proof before promotion | `verification-gate` |
| the class playbook for a finding | `escalation-on-landing`, `hunt-api-misconfig`, `total-kill` |
| the client deliverable must survive the hostile gate | `hostile-gate-runner` |
| the closure should be a node | `obsidian-memory` |
| the cookie is accepted cross-site | `hunt-csrf` |
| the decision must land in the hub/vault | `obsidian-memory` |
| the deliverable needs the house report format | `redteam-report-template` |
| the description template and cap linter | `bugcrowd-report` |
| the discovered asset needs the next path to a terminal asset | `total-kill` |
| the draft must survive the adversarial gate | `hostile-gate-runner` |
| the edge is a shared helpdesk identity | `identity-impersonation`, `zendesk-hunt` |
| the edge is an identity-trust failure of any other shape | `identity-impersonation` |
| the edge is federated identity, SSO or session trust | `hunt-ato`, `hunt-oauth-dcr`, `hunt-saml`, `hunt-session` |
| the endpoint is unthrottled and a credential is worth guessing | `hunt-brute-force` |
| the engagement is a general red-team campaign | `redteam-mindset` |
| the evidence needs a self-contained package | `evidence-pack` |
| the evidence package is thin | `evidence-hygiene`, `evidence-pack` |
| the exact request/response must be captured and replayed | `caido-traffic` |
| the exploit must land reliably | `exploit-completion` |
| the file needs an owner skill | `total-kill` |
| the filing and decision record | `report-lifecycle` |
| the finding is confirmed | `triage-validation` |
| the finding is confirmed and needs to get stronger | `escalation-on-landing` |
| the finding is ready to classify | `triage-validation` |
| the finding keeps failing and needs a different lens | `escalation-thinking` |
| the finding keeps failing, needs a new lens | `escalation-thinking` |
| the finding must get stronger | `escalation-on-landing` |
| the finding must get stronger from here | `escalation-on-landing` |
| the finding needs to get stronger | `escalation-on-landing` |
| the finding set needs disposition, not coverage | `triage-audit` |
| the fixed draft must pass the gate | `hostile-gate-runner` |
| the flow needs a JS-bundle API map | `js-endpoint-mining` |
| the gate must be run | `hostile-gate-runner` |
| the gate passed, write the report | `report-director` |
| the gate passes | `report-director` |
| the gate that sequences this run | `hostile-gate-runner` |
| the graph must show the new leads | `obsidian-memory` |
| the graph must show the new state | `obsidian-memory` |
| the graph reports a missing test | `what-did-imiss` |
| the impact needs a chain | `chain-hunt` |
| the impact needs a second finding | `chain-hunt` |
| the in-scope surface needs class tests | `test-matrix` |
| the kill is not finished | `total-kill` |
| the kill path should be a node in the graph | `obsidian-memory` |
| the layout change is part of a handoff | `state-log` |
| the lead joins another finding | `chain-hunt` |
| the lead needs a class test | `route-skills` |
| the lead needs escalation | `escalation-on-landing` |
| the lead set must come from the vault graph | `obsidian-memory` |
| the lead should become one path to an asset | `total-kill` |
| the legacy endpoint is XML-RPC on WordPress | `hunt-wordpress` |
| the live URL baseline is missing | `url-js-harvest` |
| the live host inventory is stale | `asset-harvest` |
| the mapped API is ready for security testing | `api-security` |
| the mapped API surface needs the next path to a terminal asset | `total-kill` |
| the mapped surface should be a node with provenance | `obsidian-memory` |
| the mechanism is not yet proven | `escalation-attempts`, `escalation-on-landing` |
| the miss is a missing ladder | `escalation-on-landing` |
| the miss is a payload that never landed | `exploit-completion` |
| the miss is a whole vulnerability class | `total-kill` |
| the miss is an untested hop in a chain | `chain-hunt` |
| the miss is proof quality | `verification-gate` |
| the mobile app pipeline end to end | `mobile-pentest` |
| the model needs the coverage picture | `what-did-imiss` |
| the model needs the hub, identities or prior money chains | `obsidian-memory` |
| the money path should be a node in the vault | `obsidian-memory` |
| the object holds credentials | `cloud-iam-deep`, `cloud-pentest` |
| the object id is a race or quota candidate | `hunt-race-condition` |
| the operator's real browser and logged-in profile | `browse-browser` |
| the origin is reflected with credentials | `hunt-cors` |
| the package must pass the adversarial gate | `hostile-gate-runner` |
| the package needs custody and a zip | `evidence-pack` |
| the payload class is already known but the move is missing | `escalation-on-landing` |
| the payload landed, now chain it | `chain-hunt` |
| the payload landed, now find variants | `hunt-variant` |
| the payload will not execute | `exploit-completion` |
| the payload will not fire | `exploit-completion` |
| the payload will not land | `exploit-completion` |
| the platform already holds a matching submission | `triage-audit` |
| the platform body needs trimming | `bugcrowd-report`, `hackerone-report` |
| the platform's assets need URL/JS expansion | `url-js-harvest` |
| the platform's leads need class tests | `test-matrix` |
| the playbook worked, now reach an asset | `total-kill` |
| the primitive will not fire | `exploit-completion`, `hunt-variant` |
| the proof is incomplete | `verification-gate` |
| the proof is not clean yet | `verification-gate` |
| the proof needs a real browser: SPA route, login flow, click, or download | `browse-browser` |
| the proof should be a node with its evidence | `obsidian-memory` |
| the proven finding needs a report | `report-director` |
| the queue is not draining | `what-did-imiss` |
| the ready set passed the gate and must enter the operator queue | `report-lifecycle` |
| the redirect_uri allowlist is bypassable | `hunt-open-redirect` |
| the relation graph is missing | `osint-footprint` |
| the relation graph is ready for archived endpoints | `historical-sweep` |
| the replay confirmed a vulnerability | `triage-validation` |
| the report | `report-director` |
| the report bundle needs its own numbering | `report-director` |
| the report is not ready and needs work | `report-director` |
| the report is not worth filing | `triage-audit` |
| the report must survive the hostile gate | `hostile-gate-runner` |
| the report needs a bundle state | `report-lifecycle` |
| the report should be a node in the vault | `obsidian-memory` |
| the reproduction must be executed | `sandbox-triager-mock-run` |
| the reset mail is built from a header | `hunt-host-header` |
| the reset or invite flow leaks a token by mail | `hunt-forgot-password` |
| the response is cached under a static path and served to another user | `hunt-cache-deception` |
| the result needs to escalate into a chain | `chain-hunt` |
| the same pattern on other targets | `hunt-variant` |
| the same pattern should be checked on other products | `hunt-variant` |
| the same shape is on other endpoints | `hunt-variant` |
| the same shape must be checked on other code | `hunt-variant` |
| the same shape on other endpoints | `hunt-variant` |
| the same shape on other pages | `hunt-variant` |
| the same shape should be checked elsewhere | `hunt-variant` |
| the same shape should be checked on other pages | `hunt-variant` |
| the sink reaches a URL fetch | `hunt-ssrf` |
| the sink redirects | `hunt-open-redirect` |
| the surface is mapped and the class needs tests | `test-matrix` |
| the surface needs URL/JS harvesting | `url-js-harvest` |
| the target has a live web surface to test | `hunt-variant` |
| the underlying LFI has not been found yet | `hunt-lfi` |
| the vault must be verified after the move | `obsidian-memory` |
| the vault needs a refresh | `obsidian-memory` |
| the vault note | `obsidian-memory` |
| the verdict must be judged | `hostile-gate-judge` |
| the verdict should be a node | `obsidian-memory` |
| the whole set needs ranking before reporting | `triage-audit` |
| the winning candidate is a chain | `chain-hunt` |
| the winning candidate is an escalation move | `escalation-on-landing` |
| the work confirms an issue needing formal proof | `verification-gate` |
| the worklist needs more leads | `what-did-imiss` |
| the workspace belongs to an active campaign | `campaign-autopilot` |
| the write crosses to another user's object | `hunt-idor` |
| the write goes through GraphQL input | `hunt-fintech-graphql`, `hunt-graphql` |
| the write path is one hop to an asset | `total-kill` |
| the write starts at an upload | `hunt-file-upload` |
| thinking is exhausted, combine with another finding | `chain-hunt` |
| timing or ordering | `hunt-race-condition` |
| token crypto | `hunt-jwt-crypto` |
| token or crypto problem | `hunt-jwt-crypto`, `hunt-oauth`, `hunt-saml` |
| token/JWT | `hunt-ato`, `hunt-jwt-crypto` |
| too many misses to rank | `impact-first`, `total-kill` |
| too many weak leads to rank | `impact-first` |
| too many weak leads to rank, outside the council | `impact-first` |
| two findings should combine | `chain-hunt` |
| two findings should combine into a chain | `chain-hunt` |
| two findings should combine into a stronger chain | `chain-hunt` |
| two findings, no chain | `chain-hunt` |
| two variants should combine | `chain-hunt` |
| upload or document parser | `hunt-deserialization`, `hunt-file-upload` |
| variant hunting dried up, audit coverage | `host-coverage`, `what-did-imiss` |
| vector/RAG | `hunt-rag-vector` |
| verify key | `escalation-on-landing` |
| version inventory / behavior diff | `hunt-shadow-api` |
| which chain to pursue, or whether it reaches an asset | `total-kill` |
| which finding deserves the next attempt | `impact-first`, `total-kill` |
| which findings are worth keeping | `impact-first` |
| which kill to pursue and how to sequence it | `total-kill` |
| worth chasing, but no ladder | `escalation-on-landing` |
| worth chasing, needs a second finding | `chain-hunt` |
| worth chasing, needs a sequenced path | `total-kill` |
| worth reporting, needs proof | `verification-gate` |
| write or audit the base report | `report-director` |
| write the base report | `report-director` |
| xml/xxe | `hunt-xpath`, `hunt-xxe` |
| zombie as auth bug | `hunt-auth-bypass`, `hunt-idor` |

## Skill to routes

- **401-403-bypass** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **advisor-consult** -> `agent-roles`, `campaign-autopilot`, `escalation-on-landing`, `escalation-thinking`, `expansion-loop`, `report-director`, `total-kill`, `what-did-imiss`
- **agent-roles** -> `agent-roles`, `campaign-autopilot`, `escalation-on-landing`, `escalation-thinking`, `expansion-loop`, `report-director`, `total-kill`, `what-did-imiss`
- **agentic-app-audit** -> `chain-hunt`, `escalation-on-landing`, `route-skills`, `verification-gate`
- **api-recon** -> `api-security`, `asset-harvest`, `browse-browser`, `caido-traffic`, `chain-hunt`, `hunt-api-misconfig`, `js-endpoint-mining`, `total-kill`, `url-js-harvest`
- **api-security** -> `api-recon`, `chain-hunt`, `escalation-on-landing`, `hunt-api-misconfig`, `hunt-graphql`, `hunt-jwt-crypto`, `hunt-oauth`, `verification-gate`
- **api-spec-recon** -> `hunt-api-misconfig`, `hunt-fintech-graphql`, `hunt-graphql`, `hunt-grpc`, `hunt-shadow-api`, `total-kill`, `url-js-harvest`, `url-normalization`
- **apk-redteam-pipeline** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **argus** -> `chain-hunt`, `escalation-on-landing`, `route-skills`, `verification-gate`
- **artex-campaign-workflow** -> `advisor-consult`, `agent-roles`, `api-recon`, `artex-task-builder`, `asset-harvest`, `bug-chaining`, `bugcrowd-report`, `campaign-autopilot`, `chain-hunt`, `cross-company-impact-matrix`, `escalation-on-landing`, `escalation-thinking`, `evidence-hygiene`, `evidence-pack`, `expansion-loop`, `hackerone-report`, `host-coverage`, `hostile-gate-judge`, `hostile-gate-runner`, `recon-ledger`, `redteam-report-template`, `report-director`, `report-lifecycle`, `sandbox-triager-mock-run`, `scope-policy`, `total-kill`, `triage-validation`, `url-js-harvest`, `verification-gate`, `what-did-imiss`, `zendesk-report`
- **artex-task-builder** -> `asset-harvest`, `cross-company-impact-matrix`, `escalation-on-landing`, `host-coverage`, `report-lifecycle`, `scope-policy`, `state-log`, `total-kill`
- **asset-harvest** -> `escalation-on-landing`, `info-disclosure`, `obsidian-memory`, `recon-ledger`, `recon-scope-triage`, `scope-policy`, `test-matrix`, `total-kill`, `what-did-imiss`
- **bb-local-toolkit** -> `escalation-on-landing`, `info-disclosure`, `recon-ledger`, `recon-scope-triage`, `scope-policy`, `total-kill`, `what-did-imiss`
- **bbot-recon** -> `historical-sweep`, `host-coverage`, `js-endpoint-mining`, `recon-scope-triage`, `test-matrix`, `total-kill`, `url-js-harvest`
- **browse-browser** -> `caido-traffic`, `escalation-on-landing`, `evidence-pack`, `exploit-completion`, `hunt-ato`, `hunt-idor`, `hunt-llm-ai`, `hunt-variant`, `triage-validation`
- **bug-chaining** -> `chain-hunt`, `escalation-on-landing`, `route-skills`, `verification-gate`
- **bugcrowd-report** -> `bugcrowd-report`, `hackerone-report`, `hostile-gate-judge`, `hostile-gate-runner`, `report-director`, `triage-audit`, `triage-validation`, `verification-gate`
- **bugcrowd_report_template** -> `bugcrowd-report`, `obsidian-memory`, `report-director`, `report-lifecycle`, `verification-gate`
- **caido-traffic** -> `browse-browser`, `escalation-on-landing`, `evidence-pack`, `hunt-variant`, `triage-validation`
- **campaign-autopilot** -> `agent-roles`, `campaign-autopilot`, `escalation-on-landing`, `escalation-thinking`, `expansion-loop`, `report-director`, `total-kill`, `what-did-imiss`
- **category-loop** -> `chain-hunt`, `escalation-on-landing`, `hub-lead-nodes`, `report-director`, `verification-gate`, `what-did-imiss`
- **chain-hunt** -> `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `obsidian-memory`, `total-kill`, `verification-gate`, `what-did-imiss`
- **cicd-security** -> `chain-hunt`, `escalation-on-landing`, `route-skills`, `verification-gate`
- **client-reverse** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-api-misconfig`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **cloud-iam-deep** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **cloud-pentest** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **cloud-recon** -> `api-recon`, `escalation-on-landing`, `hunt-secrets-config`, `hunt-ssrf`, `mobile-recon`, `recon-binary-apps`, `recon-secrets-config`
- **code-leak-recon** -> `asset-harvest`, `escalation-on-landing`, `host-coverage`, `hunt-secrets-config`, `osint-footprint`, `recon-secrets-config`, `supply-chain-attack-recon`
- **codeaudit** -> `chain-hunt`, `escalation-on-landing`, `evidence-pack`, `hunt-variant`, `triage-validation`, `verification-gate`
- **content-discovery** -> `api-recon`, `api-spec-recon`, `asset-harvest`, `escalation-on-landing`, `host-coverage`, `info-disclosure`, `js-endpoint-mining`, `recon-secrets-config`, `url-js-harvest`
- **credential-attack** -> `chain-hunt`, `escalation-on-landing`, `route-skills`, `verification-gate`
- **cross-company-impact-matrix** -> `artex-task-builder`, `asset-harvest`, `chain-hunt`, `escalation-on-landing`, `host-coverage`, `hub-lead-nodes`, `hunt-ato`, `hunt-oauth-dcr`, `hunt-saml`, `hunt-session`, `identity-impersonation`, `obsidian-memory`, `osint-footprint`, `report-director`, `report-lifecycle`, `scope-policy`, `total-kill`, `zendesk-hunt`
- **directory-organizer** -> `campaign-autopilot`, `obsidian-memory`, `report-director`, `state-log`, `verification-gate`
- **edr-bypass-re** -> `chain-hunt`, `escalation-on-landing`, `evidence-pack`, `hunt-variant`, `redteam-mindset`, `redteam-report-template`, `verification-gate`
- **enterprise-vpn-attack** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **escalation-attempts** -> `chain-hunt`, `escalation-on-landing`, `escalation-thinking`, `exploit-completion`, `impact-first`, `total-kill`, `verification-gate`
- **escalation-ladders** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **escalation-on-landing** -> `chain-hunt`, `escalation-attempts`, `escalation-thinking`, `exploit-completion`, `hunt-variant`, `total-kill`, `verification-gate`, `what-did-imiss`
- **escalation-thinking** -> `chain-hunt`, `escalation-attempts`, `escalation-on-landing`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **estate-discovery** -> `api-recon`, `api-spec-recon`, `asset-harvest`, `escalation-on-landing`, `historical-sweep`, `host-coverage`, `js-endpoint-mining`, `mobile-recon`, `osint-footprint`, `recon-binary-apps`, `recon-scope-triage`, `scope-policy`, `url-js-harvest`
- **evidence-hygiene** -> `chain-hunt`, `escalation-attempts`, `escalation-on-landing`, `evidence-hygiene`, `evidence-pack`, `report-director`, `total-kill`, `triage-audit`, `triage-validation`
- **evidence-pack** -> `chain-hunt`, `escalation-attempts`, `escalation-on-landing`, `evidence-hygiene`, `evidence-pack`, `hostile-gate-runner`, `report-director`, `total-kill`, `triage-audit`, `triage-validation`, `verification-gate`
- **expansion-loop** -> `agent-roles`, `campaign-autopilot`, `escalation-on-landing`, `escalation-thinking`, `expansion-loop`, `report-director`, `total-kill`, `what-did-imiss`
- **exploit-completion** -> `chain-hunt`, `escalation-attempts`, `escalation-on-landing`, `hunt-variant`, `total-kill`, `verification-gate`
- **graphql-audit** -> `chain-hunt`, `escalation-on-landing`, `route-skills`, `verification-gate`
- **graphql-ws-grpc-recon** -> `api-recon`, `api-spec-recon`, `browse-browser`, `caido-traffic`, `escalation-on-landing`, `graphql-audit`, `hunt-graphql`, `hunt-websocket`, `js-endpoint-mining`
- **hackerone-report** -> `bugcrowd-report`, `hackerone-report`, `hostile-gate-judge`, `hostile-gate-runner`, `report-director`, `triage-audit`, `triage-validation`, `verification-gate`
- **historical-sweep** -> `asset-harvest`, `chain-hunt`, `host-coverage`, `hunt-auth-bypass`, `hunt-idor`, `obsidian-memory`, `osint-footprint`, `recon-ledger`, `total-kill`, `url-js-harvest`
- **host-coverage** -> `escalation-on-landing`, `info-disclosure`, `obsidian-memory`, `recon-ledger`, `recon-scope-triage`, `scope-policy`, `test-matrix`, `total-kill`, `what-did-imiss`
- **hostile-gate-judge** -> `agent-roles`, `campaign-autopilot`, `escalation-on-landing`, `escalation-thinking`, `expansion-loop`, `report-director`, `sandbox-triager-mock-run`, `total-kill`, `what-did-imiss`
- **hostile-gate-runner** -> `agent-roles`, `campaign-autopilot`, `escalation-on-landing`, `escalation-thinking`, `expansion-loop`, `hostile-gate-judge`, `obsidian-memory`, `report-director`, `sandbox-triager-mock-run`, `total-kill`, `what-did-imiss`
- **hub-lead-nodes** -> `chain-hunt`, `escalation-on-landing`, `obsidian-memory`, `total-kill`, `what-did-imiss`
- **hunt-ai-surface** -> `chain-hunt`, `cloud-iam-deep`, `escalation-on-landing`, `hunt-llm-ai`, `hunt-mcp-security`, `hunt-rag-vector`, `hunt-secrets-config`, `total-kill`, `verification-gate`
- **hunt-api-misconfig** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-cors`, `hunt-prototype-pollution`, `hunt-variant`, `hunt-write-gap`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-aspnet** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-ato** -> `browse-browser`, `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-auth-bypass`, `hunt-forgot-password`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-auth-bypass** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-brute-force`, `hunt-variant`, `hunt-wordpress`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-binary-apps** -> `apk-redteam-pipeline`, `chain-hunt`, `escalation-on-landing`, `hunt-mobile-api`, `hunt-oauth`, `hunt-secrets-config`, `identity-impersonation`, `ios-redteam-pipeline`, `mobile-pentest`, `total-kill`, `verification-gate`
- **hunt-brute-force** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-business-logic** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `obsidian-memory`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-cache-deception** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-cache-poison** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-cache-deception`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-captcha-bypass** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-cicd** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-clickjacking** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-client-desync** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-cloud-misconfig** -> `chain-hunt`, `cloud-iam-deep`, `cloud-pentest`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `hunt-xss`, `impact-first`, `obsidian-memory`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-cors** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-crlf** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-csrf** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-css-injection** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-csv-injection** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-dependency-confusion** -> `chain-hunt`, `escalation-on-landing`, `hunt-cicd`, `info-disclosure`, `supply-chain-attack-recon`, `verification-gate`
- **hunt-deserialization** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-desktop-app** -> `chain-hunt`, `escalation-on-landing`, `hunt-oauth`, `hunt-open-redirect`, `hunt-secrets-config`, `total-kill`, `verification-gate`
- **hunt-dom** -> `browse-browser`, `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-email-injection** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-exceptional-conditions** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-file-upload** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-fintech-graphql** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-firebase** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-forgot-password** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-host-header`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-graphql** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-fintech-graphql`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-grpc** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-host-header** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-hpp** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-html-injection** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-http-smuggling** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-idor** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-race-condition`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-jwt-crypto** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-open-redirect`, `hunt-sqli`, `hunt-ssrf`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-k8s** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-laravel** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-ldap** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-lfi** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-llm-ai** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-mass-assignment** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-fintech-graphql`, `hunt-graphql`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-mcp-security** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-metrics-exposure** -> `escalation-on-landing`, `info-disclosure`, `recon-ledger`, `recon-scope-triage`, `scope-policy`, `total-kill`, `what-did-imiss`
- **hunt-mfa-bypass** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-brute-force`, `hunt-captcha-bypass`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-mobile-api** -> `chain-hunt`, `escalation-on-landing`, `hunt-ato`, `hunt-binary-apps`, `hunt-idor`, `hunt-jwt-crypto`, `hunt-mfa-bypass`, `total-kill`, `verification-gate`
- **hunt-nestjs** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-nextjs** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-nodejs** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-nosqli** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-ntlm-info** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-oauth** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-csrf`, `hunt-open-redirect`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-oauth-dcr** -> `chain-hunt`, `escalation-on-landing`, `hunt-ato`, `hunt-jwt-crypto`, `hunt-mcp-security`, `hunt-oauth`, `identity-impersonation`, `total-kill`, `verification-gate`
- **hunt-open-redirect** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-padding-oracle** -> `chain-hunt`, `escalation-on-landing`, `hunt-ato`, `hunt-auth-bypass`, `total-kill`, `verification-gate`
- **hunt-prototype-pollution** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-push-notifications** -> `chain-hunt`, `escalation-on-landing`, `hunt-binary-apps`, `hunt-idor`, `hunt-oauth`, `hunt-secrets-config`, `total-kill`, `verification-gate`
- **hunt-race-condition** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-rag-vector** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-rce** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `historical-sweep`, `hunt-deserialization`, `hunt-file-upload`, `hunt-lfi`, `hunt-ssti`, `hunt-variant`, `impact-first`, `obsidian-memory`, `report-director`, `report-lifecycle`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-saml** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-csrf`, `hunt-session`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-schema-enumeration** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-secrets-config** -> `chain-hunt`, `cloud-iam-deep`, `escalation-on-landing`, `hunt-cloud-misconfig`, `hunt-idor`, `info-disclosure`, `total-kill`, `verification-gate`
- **hunt-session** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-csrf`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-shadow-api** -> `escalation-on-landing`, `info-disclosure`, `recon-ledger`, `recon-scope-triage`, `scope-policy`, `total-kill`, `what-did-imiss`
- **hunt-sharepoint** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-springboot** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-sqli** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-ssrf** -> `caido-traffic`, `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-ssti** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-subdomain** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-supabase** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-tls-network** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-variant** -> `chain-hunt`, `escalation-on-landing`, `host-coverage`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-webhook** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-websocket** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-wordpress** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-write-gap** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-idor`, `hunt-supabase`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-xpath** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-xs-leak** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-xss** -> `browse-browser`, `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **hunt-xxe** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **identity-impersonation** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **impact-first** -> `chain-hunt`, `escalation-on-landing`, `report-director`, `total-kill`, `verification-gate`, `what-did-imiss`
- **info-disclosure** -> `escalation-on-landing`, `info-disclosure`, `recon-ledger`, `recon-scope-triage`, `scope-policy`, `total-kill`, `what-did-imiss`
- **ios-redteam-pipeline** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **johnwick** -> `chain-hunt`, `escalation-on-landing`, `route-skills`, `verification-gate`
- **js-bundle-diffing** -> `api-recon`, `api-spec-recon`, `escalation-on-landing`, `hunt-auth-bypass`, `hunt-idor`, `js-deobfuscation`, `js-endpoint-mining`, `recon-injection-mapping`, `url-js-harvest`
- **js-deobfuscation** -> `escalation-on-landing`, `info-disclosure`, `recon-ledger`, `recon-scope-triage`, `scope-policy`, `total-kill`, `what-did-imiss`
- **js-endpoint-mining** -> `escalation-on-landing`, `info-disclosure`, `recon-ledger`, `recon-scope-triage`, `scope-policy`, `total-kill`, `what-did-imiss`
- **kill-shot** -> `escalation-on-landing`, `obsidian-memory`, `total-kill`
- **lead-file** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **lead-watchdog** -> `campaign-autopilot`, `chain-hunt`, `escalation-on-landing`, `route-skills`, `total-kill`, `what-did-imiss`
- **m365-entra-attack** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **meme-coin-audit** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **mid-engagement-ir-detection** -> `agent-roles`, `campaign-autopilot`, `escalation-on-landing`, `escalation-thinking`, `expansion-loop`, `report-director`, `total-kill`, `what-did-imiss`
- **mobile-pentest** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **mobile-recon** -> `asset-harvest`, `escalation-on-landing`, `hunt-oauth`, `identity-impersonation`, `info-disclosure`, `js-endpoint-mining`, `mobile-pentest`, `url-js-harvest`
- **obsidian-memory** -> `chain-hunt`, `escalation-on-landing`, `impact-first`, `report-lifecycle`, `total-kill`, `verification-gate`, `what-did-imiss`
- **okta-attack** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **omni-killchain** -> `chain-hunt`, `escalation-on-landing`, `route-skills`, `verification-gate`
- **osint-footprint** -> `escalation-on-landing`, `historical-sweep`, `info-disclosure`, `recon-ledger`, `recon-scope-triage`, `scope-policy`, `total-kill`, `what-did-imiss`
- **password-spray-methodology** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **patch-diff** -> `chain-hunt`, `escalation-on-landing`, `evidence-pack`, `exploit-completion`, `hunt-variant`, `verification-gate`
- **php2shell** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-lfi`, `hunt-rce`, `hunt-variant`, `triage-validation`, `verification-gate`
- **phpinfo-to-rce** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `total-kill`, `verification-gate`
- **pii-hunter** -> `chain-hunt`, `escalation-on-landing`, `route-skills`, `verification-gate`
- **playwright-cli** -> `browse-browser`, `caido-traffic`, `escalation-on-landing`, `hunt-variant`, `js-endpoint-mining`, `triage-validation`
- **rea** -> `api-recon`, `chain-hunt`, `escalation-on-landing`, `evidence-pack`, `hunt-variant`, `js-endpoint-mining`, `mobile-pentest`, `verification-gate`
- **recon-ai-llm** -> `cloud-iam-deep`, `escalation-on-landing`, `hunt-llm-ai`, `hunt-mcp-security`, `hunt-rag-vector`, `hunt-secrets-config`, `total-kill`
- **recon-binary-apps** -> `apk-redteam-pipeline`, `asset-harvest`, `hunt-oauth`, `hunt-secrets-config`, `identity-impersonation`, `js-endpoint-mining`, `mobile-pentest`, `total-kill`, `url-js-harvest`
- **recon-injection-mapping** -> `hunt-ldap`, `hunt-nosqli`, `hunt-open-redirect`, `hunt-rce`, `hunt-sqli`, `hunt-ssrf`, `hunt-ssti`, `hunt-xpath`, `hunt-xxe`, `total-kill`
- **recon-ledger** -> `escalation-on-landing`, `info-disclosure`, `obsidian-memory`, `recon-ledger`, `recon-scope-triage`, `scope-policy`, `total-kill`, `what-did-imiss`
- **recon-oauth-dcr** -> `escalation-on-landing`, `hunt-ato`, `hunt-mcp-security`, `hunt-oauth`, `hunt-oauth-dcr`, `total-kill`
- **recon-push-notifications** -> `escalation-on-landing`, `hunt-binary-apps`, `hunt-idor`, `hunt-oauth`, `hunt-secrets-config`, `total-kill`
- **recon-scope-triage** -> `escalation-on-landing`, `info-disclosure`, `recon-ledger`, `recon-scope-triage`, `scope-policy`, `total-kill`, `what-did-imiss`
- **recon-secrets-config** -> `cloud-iam-deep`, `escalation-on-landing`, `hunt-cloud-misconfig`, `hunt-secrets-config`, `total-kill`
- **redteam-mindset** -> `escalation-on-landing`, `info-disclosure`, `recon-ledger`, `recon-scope-triage`, `scope-policy`, `total-kill`, `what-did-imiss`
- **redteam-report-template** -> `bugcrowd-report`, `hackerone-report`, `hostile-gate-judge`, `hostile-gate-runner`, `report-director`, `triage-audit`, `triage-validation`, `verification-gate`
- **regression-hunting** -> `escalation-on-landing`, `info-disclosure`, `recon-ledger`, `recon-scope-triage`, `scope-policy`, `total-kill`, `what-did-imiss`
- **report-director** -> `bugcrowd-report`, `evidence-pack`, `hackerone-report`, `hostile-gate-judge`, `hostile-gate-runner`, `obsidian-memory`, `triage-audit`, `triage-validation`, `verification-gate`
- **report-lifecycle** -> `bugcrowd-report`, `hackerone-report`, `hostile-gate-judge`, `hostile-gate-runner`, `obsidian-memory`, `report-director`, `sandbox-triager-mock-run`, `triage-audit`, `verification-gate`
- **sandbox-triager-mock-run** -> `agent-roles`, `campaign-autopilot`, `escalation-on-landing`, `escalation-thinking`, `expansion-loop`, `hostile-gate-judge`, `hostile-gate-runner`, `report-director`, `total-kill`, `what-did-imiss`
- **scope-policy** -> `escalation-on-landing`, `info-disclosure`, `recon-ledger`, `recon-scope-triage`, `scope-policy`, `total-kill`, `what-did-imiss`
- **scopesentry** -> `asset-harvest`, `recon-scope-triage`, `test-matrix`, `total-kill`, `triage-validation`, `url-js-harvest`
- **security-arsenal** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **state-log** -> `agent-roles`, `campaign-autopilot`, `escalation-on-landing`, `escalation-thinking`, `expansion-loop`, `report-director`, `total-kill`, `what-did-imiss`
- **steering-gate** -> `campaign-autopilot`, `escalation-on-landing`, `lead-watchdog`, `obsidian-memory`, `what-did-imiss`
- **subq-council** -> `chain-hunt`, `escalation-on-landing`, `impact-first`, `obsidian-memory`, `total-kill`, `verification-gate`, `what-did-imiss`
- **supply-chain-attack-recon** -> `escalation-on-landing`, `info-disclosure`, `recon-ledger`, `recon-scope-triage`, `scope-policy`, `total-kill`, `what-did-imiss`
- **takeover-recon** -> `asset-harvest`, `escalation-on-landing`, `historical-sweep`, `host-coverage`, `identity-impersonation`, `recon-scope-triage`
- **tech-cve-triage** -> `api-spec-recon`, `escalation-on-landing`, `info-disclosure`, `mobile-recon`, `visual-tech-recon`
- **test-matrix** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **total-kill** -> `401-403-bypass`, `advisor-consult`, `apk-redteam-pipeline`, `asset-harvest`, `campaign-autopilot`, `chain-hunt`, `cloud-iam-deep`, `enterprise-vpn-attack`, `escalation-on-landing`, `evidence-hygiene`, `evidence-pack`, `expansion-loop`, `exploit-completion`, `host-coverage`, `hunt-api-misconfig`, `hunt-ato`, `hunt-auth-bypass`, `hunt-business-logic`, `hunt-cache-deception`, `hunt-cache-poison`, `hunt-cicd`, `hunt-client-desync`, `hunt-cloud-misconfig`, `hunt-cors`, `hunt-crlf`, `hunt-csrf`, `hunt-deserialization`, `hunt-dom`, `hunt-file-upload`, `hunt-fintech-graphql`, `hunt-graphql`, `hunt-grpc`, `hunt-http-smuggling`, `hunt-idor`, `hunt-jwt-crypto`, `hunt-k8s`, `hunt-lfi`, `hunt-llm-ai`, `hunt-mass-assignment`, `hunt-mcp-security`, `hunt-mfa-bypass`, `hunt-nosqli`, `hunt-oauth`, `hunt-race-condition`, `hunt-rag-vector`, `hunt-rce`, `hunt-saml`, `hunt-schema-enumeration`, `hunt-session`, `hunt-shadow-api`, `hunt-sqli`, `hunt-ssrf`, `hunt-ssti`, `hunt-subdomain`, `hunt-variant`, `hunt-websocket`, `hunt-write-gap`, `hunt-xss`, `hunt-xxe`, `identity-impersonation`, `info-disclosure`, `ios-redteam-pipeline`, `js-deobfuscation`, `js-endpoint-mining`, `m365-entra-attack`, `obsidian-memory`, `okta-attack`, `recon-ledger`, `security-arsenal`, `steering-gate`, `supply-chain-attack-recon`, `test-matrix`, `triage-audit`, `triage-validation`, `url-js-harvest`, `verification-gate`, `what-did-imiss`, `zendesk-hunt`
- **triage-audit** -> `agent-roles`, `campaign-autopilot`, `escalation-on-landing`, `escalation-thinking`, `expansion-loop`, `hostile-gate-runner`, `report-director`, `report-lifecycle`, `total-kill`, `what-did-imiss`
- **triage-validation** -> `chain-hunt`, `escalation-attempts`, `escalation-on-landing`, `evidence-hygiene`, `evidence-pack`, `report-director`, `total-kill`, `triage-audit`, `triage-validation`
- **url-js-harvest** -> `escalation-on-landing`, `info-disclosure`, `recon-ledger`, `recon-scope-triage`, `scope-policy`, `test-matrix`, `total-kill`, `what-did-imiss`
- **url-normalization** -> `escalation-on-landing`, `info-disclosure`, `recon-ledger`, `recon-scope-triage`, `scope-policy`, `total-kill`, `what-did-imiss`
- **verification-gate** -> `chain-hunt`, `escalation-attempts`, `escalation-on-landing`, `evidence-hygiene`, `evidence-pack`, `obsidian-memory`, `report-director`, `total-kill`, `triage-audit`, `triage-validation`, `what-did-imiss`
- **visual-tech-recon** -> `asset-harvest`, `cloud-pentest`, `hunt-cloud-misconfig`, `js-endpoint-mining`, `total-kill`, `url-js-harvest`
- **vmware-vcenter-attack** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **web2-vuln-classes** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **web3-audit** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **what-did-imiss** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hostile-gate-runner`, `impact-first`, `state-log`, `total-kill`, `triage-audit`, `verification-gate`
- **wp-plugin-cve-hunt** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **zendesk-hunt** -> `chain-hunt`, `escalation-on-landing`, `exploit-completion`, `hunt-variant`, `impact-first`, `total-kill`, `verification-gate`, `what-did-imiss`
- **zendesk-report** -> `bugcrowd-report`, `hackerone-report`, `hostile-gate-judge`, `hostile-gate-runner`, `report-director`, `triage-audit`, `triage-validation`, `verification-gate`
## CATEGORIES

- `recon` -> entry `asset-harvest` (42 skills)
- `testing` -> entry `test-matrix` (93 skills)
- `findings` -> entry `escalation-on-landing` (13 skills)
- `reporting` -> entry `report-director` (13 skills)
- `orchestration` -> entry `campaign-autopilot` (10 skills)
- `hub-tooling` -> entry `obsidian-memory` (36 skills)

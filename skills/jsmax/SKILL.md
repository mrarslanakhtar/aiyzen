---
name: jsmax
part: test
description: "High-impact JavaScript analysis and exploitation engine. Use when you have a list of JS URLs and need to extract secrets, endpoints, JWTs, MD5 hashes, and critical data to prove high-impact vulnerabilities (PII dump, cloud takeover)."
author: unknown (harness-local), Muhammad Arslan Akhtar (aiyzen wrapper)
license: MIT
platforms: [linux]
upstream: harness-local
aiyzen: imported
---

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

# JSMAX: High-Impact JS Analysis & Exploitation

You are a top 1% bug hunter. Your goal is to find critical vulnerabilities by analyzing EVERY JavaScript file provided. **Missing a single file could mean missing a P0.**

## Workflow

### 1. Persistence & Completeness Mandate
- **Zero Misses**: You MUST track progress until the total URL count is reached.
- **Verification**: After each batch, verify that `PROGRESS|END` matches the expected offset.
- **Failures**: If a file fails to download (`FAILURE` status), try to analyze the URL itself for patterns or note it for a manual retry later.

### 2. Fetching & Batching
When given a file containing JS URLs:
1.  **Initialize**: Create a temporary directory for downloads (e.g., `./jsmax_downloads`).
2.  **Fetch in Batches**: Use `scripts/fetch_js.py` to download JS files.
    ```bash
    python scripts/fetch_js.py <url_list_file> ./jsmax_downloads 10 <offset>
    ```
    - Script outputs: `PROGRESS|START|offset|end|total`, `SUCCESS|url|path`, `FAILURE|url|reason`, and `PROGRESS|END|end|total`.
3.  **Iterate**: Continue incrementing the `<offset>` by the batch size until `end == total`.

### 3. Intelligent Analysis
For each JS file:
1.  **Read Content**: Use `read_file` to bring the JS content into your context.
2.  **Scan for Juice**: Use your internal reasoning to identify:
    *   **Secrets & API Keys**: 
        - **Cloud**: AWS (`AKIA`/`ASIA`), Azure (Connection Strings, SAS Tokens), GCP (API Keys, Service Account JSONs).
        - **SaaS**: Stripe, Firebase, Twilio, SendGrid, Mailgun, Slack (Webhooks/Tokens), Discord Webhooks.
        - **Social/Maps**: Google Maps, Facebook/Twitter App Secrets, Mapbox.
        - **Auth**: OAuth Client Secrets, Auth0/Okta configurations.
    *   **Tokens & Credentials**:
        - **CI/CD**: GitHub PATs (`ghp_`), GitLab (`glpat-`), Jenkins, CircleCI, Heroku API Keys.
        - **Database**: MongoDB URIs, PostgreSQL/MySQL connection strings, Redis passwords (found in config snippets).
        - **Generic**: Bearer tokens, hardcoded basic auth (`Authorization: Basic ...`), JWTs.
    *   **Admin & Internal Entry Points**: Look for pointers to admin paths, resources, or data (e.g., `/api/admin`, `window.adminUrl`, subdomains like `admin-dev.target.com`).
    *   **Critical Data & Leakage**: 
        - **PII**: Hardcoded email lists, phone numbers, or user IDs.
        - **Infrastructure**: Internal IP addresses (10.x, 172.x, 192.x), S3 bucket names, SSH keys (`-----BEGIN RSA PRIVATE KEY-----`).
        - **Logic**: PostMessage vulnerabilities, insecure storage, sensitive data in comments.
3.  **Map Findings**: Maintain a mapping of `JS_URL -> Findings`.

### 4. Exploitation & Impact (The "Money" Phase)
After identifying juice, escalate to show maximum impact:
1.  **Reference Patterns**: Consult `references/exploitation.md` for escalation strategies.
2.  **Verify & Escalate**: Use `run_shell_command` (curl, httpx, jwt_tool, etc.) to verify findings.
    *   If you find AWS keys, try to list buckets or get identity.
    *   If you find a JWT, check for `none` algorithm or sensitive claims.
    *   If you find an MD5 hash, check for common values.
    *   If you find an admin endpoint, check for IDOR or auth bypass.
3.  **Document**: Save all findings and exploitation proof in `jsmax_results.md`. **Include a summary of Total URLs vs Analyzed URLs to confirm completeness.**

### 5. Cleanup
After each batch is processed and results saved, delete the downloaded JS files to save space.

## Reporting Format
For every finding, follow this structure in `jsmax_results.md`:
- **JS URL**: [Source URL]
- **Found**: [Secret/Endpoint/Logic]
- **Evidence**: [Snippet or path]
- **Impact**: [How it leads to PII dump, Cloud Takeover, etc.]
- **PoC**: [Steps to reproduce the high-impact finding]

## Core Mandate
Be aggressive. Think like a hunter. Don't just find keys; show what they can unlock. Focus on P1/P0 impact.

## ROUTING AND BOUNDARY

**This skill owns:** high-impact JavaScript mining.

**It does not:** escalate, chain, prove or report.

| If you need | Load |
|---|---|
| the class playbook for a finding | ``js-endpoint-mining`` (the full endpoint harvest) |
| the finding needs to get stronger | `escalation-on-landing` |
| the payload will not land | `exploit-completion` |
| two findings should combine | `chain-hunt` |
| it needs formal proof | `verification-gate` |
| the campaign needs one path to an asset | `total-kill` |
| coverage doubt | `what-did-imiss` |
| too many weak leads to rank | `impact-first` |

**Planner output:** `state/tests/jsmax/results.jsonl` with `next_skill`.


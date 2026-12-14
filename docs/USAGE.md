# Usage

## Usage

### AIYZEN CLI

```bash
aiyzen init --scope scope.md --target acme
aiyzen run --target acme
aiyzen status --target acme
aiyzen audit --target acme
aiyzen chain --target acme
aiyzen advise --target acme
aiyzen reality --target acme
aiyzen gate --target acme
aiyzen obsidian --target acme
aiyzen killshot --target acme
```

### OpenCode

```text
/campaign-autopilot acme
/scope-policy acme
/what-did-imiss acme
/hackerone-report
/bugcrowd-report
/hunt-idor acme
```

Or describe the task and let the matching skill load. Imported skills trigger by topic: GraphQL, JWT, SSRF, race, SAML, OAuth, mobile, web3.

### Claude Code, Codex, Hermes

Invoke by name in the prompt:

```text
Use scope-policy on scope.md, then campaign-autopilot on acme.
After every round use what-did-imiss. When the audit is covered, use report-director.
```

### Scripts directly

```bash
python3 scripts/scope_check.py show   --scope ~/recon/acme/state/scope.json
python3 scripts/campaign_loop.py (legacy backend of `aiyzen run`; the agent-facing loop is `category_loop.py`) next --target acme
python3 scripts/round_audit.py        --target acme --round 3
python3 scripts/state_log.py summary  --target acme
python3 scripts/obsidian_sync.py      --target acme
python3 scripts/report_pack.py pack   --report REPORT.md --out dist/acme-idor
```

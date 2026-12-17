# ARTEX-imported skills

Source: ARTEX skill catalogue (local `/home/arslan/ARTEX/skills`), imported into AIYZEN on
2026-12-17 and adapted to the AIYZEN skill contract (frontmatter `part:`/license/platforms,
MISSION, INPUTS, IRON RULES, DEPTH CONTRACT, GATES, OUTPUT, Planner row, ROUTING AND BOUNDARY,
mandatory HANDOFF, categories/PARTS/next-owner wiring). ARTEX-specific skills were left out:
`artex-*` (8), `aiyzen-engine`, `subq-decision`, `burp-mcp` (removed by operator) and
`pentest-report` (`report-director` covers it).

| Skill | Category | Part | Role |
|---|---|---|---|
| `api-recon` | recon | recon | static JS, runtime harvest, permission tree, merged API report (with `scripts/` + `reference.md`) |
| `api-security` | testing | test | REST/GraphQL/WebSocket/SOAP attack playbook over a mapped API |
| `bbot-recon` | recon | recon | bbot recursive event-graph recon under policy gates |
| `codeaudit` | testing | test | white-box source audit, input to adversarial verification |
| `edr-bypass-re` | testing | test | endpoint defense telemetry and countermeasure evaluation in an authorized lab |
| `patch-diff` | testing | test | N-day recovery from a vendor fix via build diff and PoC |
| `php2shell` | testing | test | PHP `session.upload_progress` LFI-to-RCE chain (with vendored PoC) |
| `playwright-cli` | recon | recon | scripted headless browser automation (with references) |
| `rea` | hub-tooling | test | rea MCP static reverse engineering of binaries and packages |
| `scopesentry` | recon | recon | ScopeSentry MCP platform operations |

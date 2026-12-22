#!/usr/bin/env python3
"""Build the 6 compact skill categories (recon, testing, findings, reporting, orchestration, hub-tooling)."""
import json, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SK = ROOT / "skills"

RECON={'asset-harvest','bb-local-toolkit','historical-sweep','host-coverage','hunt-metrics-exposure','hunt-shadow-api','info-disclosure','js-deobfuscation','js-endpoint-mining','osint-footprint','recon-ledger','recon-scope-triage','redteam-mindset','regression-hunting','scope-policy','supply-chain-attack-recon','url-js-harvest','url-normalization','mobile-recon','api-spec-recon','visual-tech-recon','hub-lead-nodes','recon-binary-apps','recon-secrets-config','recon-ai-llm','recon-injection-mapping','recon-push-notifications','recon-oauth-dcr','browse-browser','caido-traffic','api-recon','bbot-recon','playwright-cli','scopesentry','cloud-recon','code-leak-recon','content-discovery','estate-discovery','graphql-ws-grpc-recon','js-bundle-diffing','takeover-recon','tech-cve-triage'}
FIND=('escalation-','chain-hunt','verification-gate','total-kill','kill-shot','triage-','impact-first','what-did-imiss','expansion-loop')
REP=('report-','bugcrowd','hackerone','zendesk-report','redteam-report-template','hostile-','evidence-')
ORCH={'campaign-autopilot','category-loop','agent-roles','route-skills','advisor-consult','lead-file','lead-watchdog','steering-gate','state-log','subq-council'}
def classify(n):
    if n in RECON: return 'recon'
    if n.startswith('hunt-') or n in ('web2-vuln-classes','401-403-bypass','security-arsenal','llm-redteam','mcp-server-audit','api-security','codeaudit','edr-bypass-re','patch-diff','php2shell','test-matrix'): return 'testing'
    if any(n.startswith(p) for p in FIND): return 'findings'
    if any(n.startswith(p) for p in REP): return 'reporting'
    if n in ORCH: return 'orchestration'
    return 'hub-tooling'
META={'recon':('Recon and surface',['recon','surface','assets'],'asset-harvest','Map the estate before testing.'),
'testing':('Testing',['test','hunt','class'],'test-matrix','Every vulnerability class hunt.'),
'findings':('Findings, escalation, chain, kill',['finding','escalation','chain','kill','proof'],'escalation-on-landing','Turn results into proven impact and kills.'),
'reporting':('Reporting and hostile gate',['report','submission','hostile'],'report-director','Base report, platform fields, hostile gate.'),
'orchestration':('Orchestration',['campaign','loop','roles','route'],'campaign-autopilot','Loop, roles, dispatch, category-loop.'),
'hub-tooling':('Hub, memory and tooling',['hub','notes','tooling','arsenal','mcp'],'obsidian-memory','Graph hub, notes, capture tooling.')}
CMDS = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home()/".config"))) / "opencode" / "commands"


def write_surfaces(cats):
    """Write docs/CATEGORIES.md and one OpenCode slash command per category."""
    lines = ["# Skill categories", "",
             "A category is a launch shortcut, not a skill. It names a set and an entry point, so",
             "\"run the hostile skills\" or \"testing\" loads the right set instead of one guess.", "",
             "| Category | Entry | Count | Triggers |", "|---|---|---|---|"]
    for c in cats:
        lines.append(f"| `{c['id']}` | `{c['entry']}` | {c['count']} | {', '.join(c['triggers'])} |")
    lines += ["", "## Skill membership", ""]
    for c in cats:
        lines += [f"### {c['label']} (`{c['id']}`)", "", ", ".join(f"`{s}`" for s in c["skills"]), ""]
    (ROOT / "docs" / "CATEGORIES.md").write_text("\n".join(lines), encoding="utf-8")

    CMDS.mkdir(parents=True, exist_ok=True)
    for c in cats:
        body = f"""---
description: "Launch the {c['label']} category ({c['count']} skills). Usage: /{c['id']} <target>"
---

# /{c['id']} - {c['label']}

{c['description']}

Load `route-skills` first. Then load the category entry **`{c['entry']}`** and follow its router.
This category contains {c['count']} skills:

{', '.join('`' + s + '`' for s in c['skills'])}

Rules for this run:
- Load at most three skill bodies per round; drop one once its route is taken.
- A confirmed result leaves a skill by name: escalate, chain, prove or route. Never stop dead.
- Write results under the campaign work dir the skill's OUTPUT section names, never another project.
- Category membership is in `docs/CATEGORIES.md`; the machine map is `categories.json`.
- Arguments: $ARGUMENTS
"""
        (CMDS / f"{c['id']}.md").write_text(body, encoding="utf-8")

    listing = ["---", 'description: "List every skill category and its entry skill."', "---", "",
               "# /categories", "", "| Category | Entry | Count |", "|---|---|---|"]
    for c in cats:
        listing.append(f"| `{c['id']}` | `{c['entry']}` | {c['count']} |")
    (CMDS / "categories.md").write_text("\n".join(listing) + "\n", encoding="utf-8")


def main():
    names=sorted(p.parent.name for p in SK.glob("*/SKILL.md"))
    g={}
    for n in names: g.setdefault(classify(n),[]).append(n)
    cats=[]
    for cid in ['recon','testing','findings','reporting','orchestration','hub-tooling']:
        label,trig,entry,desc=META[cid]
        cats.append({'id':cid,'label':label,'triggers':trig,'entry':entry,'description':desc,'count':len(g.get(cid,[])),'skills':sorted(g.get(cid,[]))})
    json.dump({'version':1,'generated_by':'scripts/build_categories.py','categories':cats}, open(ROOT/'categories.json','w'), indent=2)
    write_surfaces(cats)
    print("categories",len(cats),"skills",sum(c['count'] for c in cats),"commands",len(cats)+1)
if __name__=='__main__': main()

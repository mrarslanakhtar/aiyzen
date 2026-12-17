#!/usr/bin/env python3
"""Build the 6 compact skill categories (recon, testing, findings, reporting, orchestration, hub-tooling)."""
import json, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
SK = ROOT / "skills"

RECON={'asset-harvest','bb-local-toolkit','historical-sweep','host-coverage','hunt-metrics-exposure','hunt-shadow-api','info-disclosure','js-deobfuscation','js-endpoint-mining','osint-footprint','recon-ledger','recon-scope-triage','redteam-mindset','regression-hunting','scope-policy','supply-chain-attack-recon','url-js-harvest','url-normalization','mobile-recon','api-spec-recon','visual-tech-recon','hub-lead-nodes','recon-binary-apps','recon-secrets-config','recon-ai-llm','recon-injection-mapping','recon-push-notifications','recon-oauth-dcr','browse-browser','caido-traffic','api-recon','bbot-recon','playwright-cli','scopesentry'}
FIND=('escalation-','chain-hunt','verification-gate','total-kill','kill-shot','triage-','impact-first','what-did-imiss','expansion-loop')
REP=('report-','bugcrowd','hackerone','zendesk-report','redteam-report-template','hostile-','evidence-')
ORCH={'campaign-autopilot','category-loop','agent-roles','route-skills','advisor-consult','lead-file','lead-watchdog','steering-gate','state-log','test-matrix','subq-council'}
def classify(n):
    if n in RECON: return 'recon'
    if n.startswith('hunt-') or n in ('web2-vuln-classes','401-403-bypass','security-arsenal','llm-redteam','mcp-server-audit','api-security','codeaudit','edr-bypass-re','patch-diff','php2shell'): return 'testing'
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
def main():
    names=sorted(p.parent.name for p in SK.glob("*/SKILL.md"))
    g={}
    for n in names: g.setdefault(classify(n),[]).append(n)
    cats=[]
    for cid in ['recon','testing','findings','reporting','orchestration','hub-tooling']:
        label,trig,entry,desc=META[cid]
        cats.append({'id':cid,'label':label,'triggers':trig,'entry':entry,'description':desc,'count':len(g.get(cid,[])),'skills':sorted(g.get(cid,[]))})
    json.dump({'version':1,'generated_by':'scripts/build_categories.py','categories':cats}, open(ROOT/'categories.json','w'), indent=2)
    print("categories",len(cats),"skills",sum(c['count'] for c in cats))
if __name__=='__main__': main()

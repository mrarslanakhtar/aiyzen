#!/usr/bin/env python3
"""subq_advisor.py - ONE on-demand advisor round for any project. Operator-invoked only.

This is not a daemon and never runs in the background: it reads the project, asks the
model once (optionally with tools, so it can read the task directory deeply), writes the
round files and exits. It works for any task/project, not only AIYZEN campaigns.

    aiyzen advisor --project <dir>
    python3 subq_advisor.py --project ~/kraken
    python3 subq_advisor.py --project ~/task --no-model     # deterministic inventory only

Output, in the project directory, auto-incrementing the round:
    <PROJECT>_SUBQ_ADVISOR_ROUND_<n>.json   canonical machine-readable round
    <PROJECT>_SUBQ_ADVISOR_ROUND_<n>.md     the same round, human readable

After a round the main agent consumes the .json `actionable_leads` and runs the relevant
skills/automations on them. No advisor process is left behind.
"""
import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from datetime import datetime, timezone

HOME = os.path.expanduser("~")
DEFAULT_MODEL = os.environ.get("ADVISOR_MODEL", "opencode-go/subq-savant-1.4-free")
DEFAULT_TIMEOUT = int(os.environ.get("ADVISOR_TIMEOUT", "600"))
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build",
             ".pytest_cache", ".mypy_cache", ".ruff_cache", ".idea", ".stale"}
CLOSED_MARKERS = ("closed", "negative", "resolved", "duplicate", "false", "n/a", "not-applicable", "exhausted")
MAX_FILES = 4000
MAX_BYTES = 25 * 1024 * 1024
MAX_PROMPT_FILES = 400


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def project_name(project):
    name = os.path.basename(os.path.normpath(project)) or "project"
    return (re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_") or "project").lower()


def next_round(project, prefix):
    mx = 0
    rx = re.compile(rf"^{re.escape(prefix)}_SUBQ_ADVISOR_ROUND_(\d+)\.(md|json)$", re.I)
    try:
        for f in os.listdir(project):
            m = rx.match(f)
            if m:
                mx = max(mx, int(m.group(1)))
    except OSError:
        pass
    return mx + 1


def write_atomic(path, text):
    tmp = f"{path}.tmp.{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(text)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def read_json(p):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def read_jsonl(p, limit=200000):
    rows = []
    try:
        with open(p, encoding="utf-8", errors="replace") as fh:
            for i, ln in enumerate(fh, 1):
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    r = json.loads(ln)
                except ValueError:
                    continue
                if isinstance(r, dict):
                    rows.append((i, r))
                if len(rows) >= limit:
                    break
    except OSError:
        pass
    return rows


def walk_project(project):
    files, total = [], 0
    for root, dirs, names in os.walk(project):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith(".git"))
        for n in sorted(names):
            p = os.path.join(root, n)
            rel = os.path.relpath(p, project)
            if rel.startswith(".."):
                continue
            try:
                sz = os.path.getsize(p)
            except OSError:
                continue
            total += sz
            files.append((rel, sz))
            if len(files) >= MAX_FILES or total >= MAX_BYTES:
                return files
    return files


def category_of(rel):
    low = rel.lower()
    base = os.path.basename(low)
    if "03_vaults" in low or base.endswith("_obsidian_vault") or "/targets/" in low or low.startswith("targets/"):
        return "vault"
    if "10_reports" in low:
        return "reports"
    if "/state/tests/" in low or base in ("report.md", "report.json"):
        return "tests"
    if base in ("scope.md",) or base.startswith("scope.") or "policy" in low or "engagement" in low:
        return "scope"
    if base.startswith(("leads", "lead_")):
        return "leads"
    if base.startswith(("findings", "escalations", "chains", "thinking")):
        return "findings"
    if "brain" in low or base in ("top_issues.json", "brain_brief.json", "hub_digest.json"):
        return "brain"
    if base.endswith((".graph.json",)) or "graph" in base or "neo4j" in low:
        return "graph"
    if base.endswith((".log",)) or "log" in base.split(".")[0][-3:]:
        return "logs"
    return "other"


def lead_status(r):
    """Free-form result strings -> one normalized status."""
    raw = str(r.get("status") or r.get("result") or r.get("state") or "open").strip().lower()
    attempt = int(r.get("attempt") or 0)
    if any(m in raw for m in CLOSED_MARKERS):
        return "EXHAUSTED" if attempt >= 3 else "CLOSED"
    if "partial" in raw:
        return "PARTIAL"
    if any(m in raw for m in ("finding", "confirmed", "chain", "proven")):
        return "CHAINABLE"
    if any(m in raw for m in ("expand", "more", "next")):
        return "EXPANDABLE"
    if raw in ("ok", "done", "pass"):
        return "CLOSED"
    return "OPEN"


def skill_like(values):
    out = []
    for v in values:
        v = str(v or "").strip()
        if v and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)+", v) and v not in out:
            out.append(v)
    return out


def analyse(project):
    """Deterministic inventory: works with no model and on any project layout."""
    name = project_name(project)
    files = walk_project(project)
    by_cat = {}
    for rel, _sz in files:
        by_cat.setdefault(category_of(rel), []).append(rel)

    def p(*parts):
        return os.path.join(project, *parts)

    scope = read_json(p("state", "scope.json")) or {}
    campaign = read_json(p("state", "campaign.json")) or read_json(p("state", "aiyzen.json")) or {}
    lead_rows = read_jsonl(p("state", "leads.jsonl"))
    status_rows = read_jsonl(p("state", "lead_status.jsonl"))
    finding_rows = read_jsonl(p("state", "findings.jsonl"))
    esc_rows = read_jsonl(p("state", "escalations.jsonl"))
    chain_rows = read_jsonl(p("state", "chains.jsonl"))
    graph = read_json(p("state", "lead_graph.json")) or {}

    # last status row per lead id
    last = {}
    for _ln, r in status_rows:
        lid = str(r.get("lead") or r.get("id") or "")
        if lid:
            last[lid] = r
    findings = []
    for ln, r in finding_rows:
        findings.append({
            "id": str(r.get("fid") or r.get("id") or f"F-{ln}"),
            "severity": str(r.get("severity") or ""),
            "state": str(r.get("end_state") or r.get("status") or "open"),
            "host": str(r.get("host") or r.get("target") or ""),
            "title": str(r.get("title") or r.get("name") or "")[:160],
            "ref": f"state/findings.jsonl:{ln}",
        })
    chains = []
    for ln, r in chain_rows:
        chains.append({"ref": f"state/chains.jsonl:{ln}",
                       "from": str(r.get("from") or r.get("src") or r.get("a") or ""),
                       "to": str(r.get("to") or r.get("dst") or r.get("b") or ""),
                       "impact": str(r.get("impact") or r.get("title") or "")[:160]})

    leads = {}
    origins = {}
    for ln, r in lead_rows:
        lid = str(r.get("id") or r.get("value") or r.get("host") or f"lead-{ln}")
        value = str(r.get("value") or r.get("host") or r.get("url") or lid)
        kind = str(r.get("kind") or r.get("type") or "asset")
        cat = str(r.get("category") or "")
        origin = kind or cat or "leads.jsonl"
        origins[origin] = origins.get(origin, 0) + 1
        sr = last.get(lid, {})
        status = lead_status(sr) if sr else "OPEN"
        skills = skill_like([sr.get("next_skill"), r.get("next_skill"), cat] +
                            ([sr.get("skill")] if sr else []))
        chain_with = [f["id"] for f in findings
                      if (f["host"] and f["host"] in value) or (cat and cat in (f["title"] + f["state"]).lower())]
        expand = list(skills)
        if chain_with and "chain-hunt" not in expand:
            expand.append("chain-hunt")
        if any(f["state"] not in ("proven_p1", "closed_negative", "hard_gate") for f in findings
               if f["id"] in chain_with) and "escalation-on-landing" not in expand:
            expand.append("escalation-on-landing")
        actionable = status not in ("CLOSED", "EXHAUSTED")
        leads[lid] = {
            "id": lid,
            "origin": origin,
            "status": status,
            "potential_target": value,
            "chain_with_findings": chain_with,
            "expand_via": expand,
            "skills": skills,
            "actionable": actionable,
            "next_action": (f"run {expand[0]} on {value}" if expand
                            else f"triage {value}: no skill mapped yet, open the evidence"),
            "evidence_refs": [f"state/leads.jsonl:{ln}"] + ([f"state/lead_status.jsonl"] if sr else []),
        }
    # status entries for leads that only exist in lead_status.jsonl
    for lid, r in last.items():
        if lid not in leads:
            leads[lid] = {
                "id": lid, "origin": "lead_status.jsonl", "status": lead_status(r),
                "potential_target": str(r.get("lead") or lid), "chain_with_findings": [],
                "expand_via": skill_like([r.get("next_skill"), r.get("skill")]), "skills": skill_like([r.get("skill")]),
                "actionable": lead_status(r) not in ("CLOSED", "EXHAUSTED"),
                "next_action": f"run {r.get('next_skill') or 'triage'} on {r.get('lead') or lid}",
                "evidence_refs": ["state/lead_status.jsonl"],
            }

    # targets: the campaign itself plus one bucket per lead origin/category (bounded)
    in_scope = scope.get("in_scope") or scope.get("in") or []
    target_name = str(campaign.get("target") or name)
    buckets = {}
    for l in leads.values():
        key = l["origin"] if len(leads) > 1 else target_name
        buckets.setdefault(key, []).append(l)
    targets = []
    for tname, group in list(buckets.items())[:20]:
        open_leads = [l for l in group if l["actionable"]]
        skills = sorted({s for l in group for s in l["skills"]})
        targets.append({"target": str(tname), "state": "needs_more" if open_leads else "exhausted",
                        "skills": skills[:20]})
    if not targets:
        targets = [{"target": target_name, "state": "needs_more", "skills": []}]
    if not any(t["target"] == target_name for t in targets):
        targets.insert(0, {"target": target_name,
                           "state": "needs_more" if any(l["actionable"] for l in leads.values()) else "exhausted",
                           "skills": sorted({s for l in leads.values() for s in l["skills"]})[:20]})

    exhausted = [t["target"] for t in targets if t["state"] == "exhausted"]
    needs_more = [t["target"] for t in targets if t["state"] != "exhausted"]
    status_counts = {}
    for l in leads.values():
        status_counts[l["status"]] = status_counts.get(l["status"], 0) + 1
    actionable = sorted(l["id"] for l in leads.values() if l["actionable"])

    qa = {
        "1_fully_exhausted_targets": [{"target": t, "skills": next(x["skills"] for x in targets if x["target"] == t)}
                                      for t in exhausted],
        "2_targets_needing_more_work": [{"target": t, "skills": next(x["skills"] for x in targets if x["target"] == t)}
                                        for t in needs_more],
        "3_leads_and_status": {"total": len(leads), "by_status": status_counts,
                               "per_lead": {k: v["status"] for k, v in sorted(leads.items())[:200]}},
        "4_lead_origins": origins,
        "5_potential_targets": {k: v["potential_target"] for k, v in sorted(leads.items())[:200]},
        "6_chainable_leads": {k: v["chain_with_findings"] for k, v in sorted(leads.items())
                              if v["chain_with_findings"]},
        "7_how_to_chain_and_expand": [
            "take one actionable lead with a mapped skill and run that skill against its potential_target",
            "when the skill lands a finding, open an escalation row (escalation_log.py) and iterate one premise per attempt",
            "chain the new primitive with the findings listed in chain_with_findings via chain-hunt, then re-run the advisor round",
            "retire the lead to CLOSED/EXHAUSTED only with evidence; otherwise it stays actionable",
        ],
        "8_graph_connections": {
            "lead_graph_nodes": len(graph.get("nodes") or []),
            "lead_graph_links": len(graph.get("links") or graph.get("edges") or []),
            "chains": len(chains),
            "vault_files": len(by_cat.get("vault", [])),
            "brain_files": len(by_cat.get("brain", [])),
            "test_reports": len(by_cat.get("tests", [])),
            "scope_entries": len(in_scope) if isinstance(in_scope, list) else 0,
            "findings": len(findings),
            "escalation_rows": len(esc_rows),
        },
    }
    data = {
        "round": 0,
        "project": name,
        "project_dir": project,
        "generated_at": now(),
        "targets": targets,
        "leads": [leads[k] for k in sorted(leads)],
        "counts": {},
        "questions_answers": qa,
        "actionable_leads": actionable,
        "model_status": "skipped (--no-model)",
        "model": "",
        "inventory": {
            "files": len(files),
            "by_category": {k: len(v) for k, v in sorted(by_cat.items())},
            "top_files": [r for r, _s in files[:MAX_PROMPT_FILES]],
            "findings": findings[:100],
            "chains": chains[:100],
        },
    }
    data["counts"] = counts_of(data)
    return data


def counts_of(d):
    leads = d.get("leads") or []
    st = {}
    for l in leads:
        s = str(l.get("status") or "OPEN")
        st[s] = st.get(s, 0) + 1
    return {
        "leads": len(leads),
        "targets": len(d.get("targets") or []),
        "findings": len((d.get("inventory") or {}).get("findings") or []),
        "chains": len((d.get("inventory") or {}).get("chains") or []),
        "actionable": len(d.get("actionable_leads") or []),
        "by_status": st,
    }


def prompt_for(data, max_chars=60000):
    inv = dict(data["inventory"])
    inv["top_files"] = inv["top_files"][:MAX_PROMPT_FILES]
    skeleton = {"targets": data["targets"], "leads": data["leads"][:80],
                "questions_answers": data["questions_answers"], "counts": data["counts"]}
    return (
        "You are the SubQ advisor doing ONE operator-invoked round for a project directory.\n"
        f"Project: {data['project']} ({data['project_dir']})\n"
        "You may use tools to read files under this project directory (and nothing outside it). "
        "Study the WHOLE project deeply: scope, resources, targets, attack surface, findings, leads, "
        "logs/test reports, vault, graphs.\n\n"
        "Answer, and go beyond, these questions: which targets are fully exhausted (with every applicable "
        "skill marked); which need more work (with skills); how many leads and their status (OPEN/CLOSED/"
        "PARTIAL/CHAINABLE/EXPANDABLE/EXHAUSTED) with skills; where each lead comes from; what target each "
        "lead points to; which lead chains with which finding(s); how to chain and expand; what the vault and "
        "graph nodes say about their connections.\n\n"
        "Deterministic inventory and skeleton (canonical counts stay authoritative):\n"
        + json.dumps({"inventory": inv, "skeleton": skeleton}, indent=1)[:max_chars] +
        "\n\nReply with ONE JSON object only (no prose, no code fence needed), same keys as the skeleton:\n"
        '{"targets":[{"target":"...","state":"exhausted|needs_more","skills":["..."]}],'
        '"leads":[{"id":"...","origin":"...","status":"OPEN|CLOSED|PARTIAL|CHAINABLE|EXPANDABLE|EXHAUSTED",'
        '"potential_target":"...","chain_with_findings":["..."],"expand_via":["..."],"skills":["..."],'
        '"actionable":true,"next_action":"...","evidence_refs":["..."]}],'
        '"questions_answers":{"1_fully_exhausted_targets":[],"2_targets_needing_more_work":[],'
        '"3_leads_and_status":{},"4_lead_origins":{},"5_potential_targets":{},"6_chainable_leads":{},'
        '"7_how_to_chain_and_expand":[],"8_graph_connections":{}},'
        '"actionable_leads":["..."]}\n'
        "Keep every concrete lead you can justify; mark skills for each; be specific in next_action."
    )


def _parse_events(stdout):
    """opencode --format json event stream -> the text it carries."""
    out = ""
    raw = (stdout or "").strip()
    if raw.startswith("["):
        try:
            arr = json.loads(raw)
        except ValueError:
            arr = None
        if isinstance(arr, list):
            for it in arr:
                if not isinstance(it, dict):
                    continue
                if isinstance(it.get("text"), str):
                    out += it["text"]
                elif isinstance(it.get("content"), str):
                    out += it["content"]
                elif isinstance(it.get("content"), list):
                    for c in it["content"]:
                        if isinstance(c, dict) and isinstance(c.get("text"), str):
                            out += c["text"]
            return out
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if not isinstance(obj, dict):
            continue
        part = obj.get("part") if isinstance(obj.get("part"), dict) else {}
        if obj.get("type") == "text" and isinstance(part.get("text"), str):
            out += part["text"]
        elif isinstance(obj.get("text"), str):
            out += obj["text"]
    return out


def extract_json(text):
    if not text:
        return None
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    cand = m.group(1) if m else ""
    if not cand:
        i, j = text.find("{"), text.rfind("}")
        cand = text[i:j + 1] if i >= 0 and j > i else ""
    if not cand:
        return None
    try:
        obj = json.loads(cand)
    except ValueError:
        return None
    return obj if isinstance(obj, dict) else None


def model_command(args):
    raw = (os.environ.get("AIYZEN_ADVISOR_CMD") or "").strip()
    if raw:
        return shlex.split(raw)
    oc = (os.environ.get("ADVISOR_OPENCODE") or shutil.which("opencode")
          or os.path.join(HOME, ".opencode/bin/opencode"))
    model = args.model or os.environ.get("ADVISOR_MODEL") or DEFAULT_MODEL
    return [oc, "run", "-m", model, "--format", "json"]


def run_model(args, data):
    cmd = model_command(args)
    model = args.model or os.environ.get("ADVISOR_MODEL") or DEFAULT_MODEL
    try:
        r = subprocess.run(cmd + [prompt_for(data)], capture_output=True, text=True,
                           timeout=args.timeout, cwd=data["project_dir"])
    except subprocess.TimeoutExpired:
        return None, model, "unavailable: model timed out"
    except FileNotFoundError:
        return None, model, f"unavailable: agent command not found ({cmd[0]})"
    except OSError as exc:
        return None, model, f"unavailable: {exc}"
    text = _parse_events(r.stdout)
    obj = extract_json(text)
    if r.returncode != 0:
        return obj, model, f"model exit {r.returncode} (kept deterministic inventory)"
    if obj is None:
        return None, model, "unavailable: model reply had no parseable JSON"
    return obj, model, "ok"


def merge(data, model_obj):
    if not isinstance(model_obj, dict):
        return data
    if isinstance(model_obj.get("targets"), list) and model_obj["targets"]:
        data["targets"] = model_obj["targets"]
    if isinstance(model_obj.get("leads"), list) and model_obj["leads"]:
        det = {l["id"]: l for l in data["leads"]}
        merged = []
        for l in model_obj["leads"]:
            if not isinstance(l, dict):
                continue
            lid = str(l.get("id") or l.get("value") or f"model-lead-{len(merged)}")
            base = dict(det.get(lid, {
                "id": lid, "origin": "", "status": "OPEN", "potential_target": "",
                "chain_with_findings": [], "expand_via": [], "skills": [],
                "actionable": True, "next_action": "", "evidence_refs": []}))
            base.update({k: v for k, v in l.items() if v not in (None, "")})
            base["id"] = lid
            merged.append(base)
        for lid, l in det.items():
            if lid not in {m["id"] for m in merged}:
                merged.append(l)
        data["leads"] = merged
    if isinstance(model_obj.get("questions_answers"), dict):
        qa = dict(data["questions_answers"])
        qa.update(model_obj["questions_answers"])
        data["questions_answers"] = qa
    if isinstance(model_obj.get("actionable_leads"), list):
        data["actionable_leads"] = [str(x) for x in model_obj["actionable_leads"]]
    return data


def render_md(d):
    L = []
    L.append(f"# {d['project']} SubQ Advisor - Round {d['round']}")
    L.append("")
    L.append(f"- project: `{d['project_dir']}`")
    L.append(f"- generated: {d['generated_at']}")
    L.append(f"- model: {d['model'] or '-'} ({d['model_status']})")
    c = d["counts"]
    L.append(f"- counts: {c['leads']} leads ({c['actionable']} actionable), {c['targets']} targets, "
             f"{c['findings']} findings, {c['chains']} chains")
    L.append("")
    L.append("## Targets")
    L.append("")
    L.append("| target | state | applicable skills |")
    L.append("|---|---|---|")
    for t in d["targets"]:
        L.append(f"| {t.get('target','')} | {t.get('state','')} | {', '.join(t.get('skills') or []) or '-'} |")
    L.append("")
    L.append(f"## Leads ({len(d['leads'])})")
    L.append("")
    for l in d["leads"]:
        L.append(f"### {l.get('id')} - {l.get('status')}{' (actionable)' if l.get('actionable') else ''}")
        L.append(f"- origin: {l.get('origin') or '-'}")
        L.append(f"- potential target: {l.get('potential_target') or '-'}")
        L.append(f"- skills: {', '.join(l.get('skills') or []) or '-'}")
        L.append(f"- chains with findings: {', '.join(l.get('chain_with_findings') or []) or '-'}")
        L.append(f"- expand via: {', '.join(l.get('expand_via') or []) or '-'}")
        L.append(f"- next action: {l.get('next_action') or '-'}")
        L.append(f"- evidence: {', '.join(l.get('evidence_refs') or []) or '-'}")
        L.append("")
    L.append("## Questions")
    L.append("")
    for k, v in d["questions_answers"].items():
        L.append(f"### {k}")
        L.append("")
        if isinstance(v, str):
            L.append(v)
        else:
            L.append("```json")
            L.append(json.dumps(v, indent=2)[:12000])
            L.append("```")
        L.append("")
    L.append("## Main agent: next steps")
    L.append("")
    L.append(f"Consume `{os.path.basename(d['_json_path'])}` -> `actionable_leads` "
             f"({len(d['actionable_leads'])}): run the mapped skills on each lead, log escalation premises, "
             "chain with the listed findings, then re-run the advisor when the operator asks.")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description="one on-demand advisor round for a project (operator-invoked only)")
    ap.add_argument("--project", default=os.getcwd(), help="task/project directory to study (default: cwd)")
    ap.add_argument("--model", default=None)
    ap.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    ap.add_argument("--no-model", action="store_true", help="deterministic inventory only, no model call")
    a = ap.parse_args()
    project = os.path.abspath(os.path.expanduser(a.project))
    if not os.path.isdir(project):
        print(f"subq_advisor: not a directory: {project}", file=sys.stderr)
        return 2
    data = analyse(project)
    if not a.no_model:
        obj, model, status = run_model(a, data)
        data["model"], data["model_status"] = model, status
        data = merge(data, obj)
    # canonical: round, counts and actionable ids are always recomputed
    prefix = project_name(project)
    data["round"] = next_round(project, prefix)
    data["counts"] = counts_of(data)
    data["actionable_leads"] = sorted({str(l.get("id")) for l in data["leads"] if l.get("actionable")})
    data["next_round_hint"] = f"operator-invoked only: re-run aiyzen advisor --project {project}"
    json_path = os.path.join(project, f"{prefix}_SUBQ_ADVISOR_ROUND_{data['round']}.json")
    md_path = os.path.join(project, f"{prefix}_SUBQ_ADVISOR_ROUND_{data['round']}.md")
    data["_json_path"] = json_path
    write_atomic(json_path, json.dumps(data, indent=2) + "\n")
    write_atomic(md_path, render_md(data))
    print(f"subq advisor round {data['round']} [{data['model_status']}]")
    print(f"  json: {json_path}")
    print(f"  md:   {md_path}")
    print(f"  actionable leads: {len(data['actionable_leads'])} - consume them and run the mapped skills")
    return 0


if __name__ == "__main__":
    sys.exit(main())

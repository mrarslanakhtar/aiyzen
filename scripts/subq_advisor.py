#!/usr/bin/env python3
"""subq_advisor.py - ONE on-demand advisor round for one project. Operator-invoked only.

Not a daemon: it reads one project, asks the model once, writes one JSON round and exits.
It is global (any task/project), but one launch is strictly scoped to ONE project:
every read and write is jailed to the project directory, and the model runs with no
filesystem tools, so it can only see what this runner collected from that project.

    aiyzen advisor --project <dir>
    python3 subq_advisor.py --project ~/kraken

Output (project root, auto-increment, JSON is canonical and the only artifact):
    <project_name>_SUBQ_ADVISOR_ROUND_<n>.json

Model: forced to opencode-go/subq-savant-1.4-free. Each attempt uses a unique
x-opencode-session header (provider headers via OPENCODE_CONFIG_CONTENT) and a matching
`--session` id; the model recorded for the session is checked after the run. On failure
it retries once with a fresh session, then fails loudly and writes NO round file.
"""
import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import uuid
from datetime import datetime, timezone

HOME = os.path.expanduser("~")
FORCED_MODEL = "opencode-go/subq-savant-1.4-free"
FORCED_PROVIDER = "opencode-go"
FORCED_AGENT = "subq-advisor"
SESSION_HEADER = "x-opencode-session"
DEFAULT_TIMEOUT = int(os.environ.get("ADVISOR_TIMEOUT", "600"))
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build",
             ".pytest_cache", ".mypy_cache", ".ruff_cache", ".idea", ".stale"}
CLOSED_MARKERS = ("closed", "negative", "resolved", "duplicate", "false", "n/a", "not-applicable", "exhausted")
MAX_FILES = 4000
MAX_BYTES = 25 * 1024 * 1024
CONTEXT_BUDGET = 120000
PER_FILE = 8000


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def project_name(project):
    name = os.path.basename(os.path.normpath(project)) or "project"
    return (re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_") or "project").lower()


def inside(root, path):
    """Hard path jail: the resolved path must stay inside the project."""
    root = os.path.realpath(root)
    rp = os.path.realpath(path)
    try:
        return os.path.commonpath([root, rp]) == root
    except ValueError:
        return False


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


def read_bytes(project, path, limit):
    if not inside(project, path) or not os.path.isfile(path):
        return b""
    try:
        with open(path, "rb") as fh:
            return fh.read(limit)
    except OSError:
        return b""


def read_json(project, path):
    b = read_bytes(project, path, 20 * 1024 * 1024)
    try:
        return json.loads(b.decode("utf-8", "replace"))
    except (ValueError, UnicodeError):
        return None


def read_jsonl(project, path, limit=200000):
    rows = []
    b = read_bytes(project, path, 200 * 1024 * 1024)
    if not b:
        return rows
    for i, ln in enumerate(b.decode("utf-8", "replace").splitlines(), 1):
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
    return rows


def walk_project(project):
    files, total = [], 0
    for root, dirs, names in os.walk(project):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith(".git")
                         and inside(project, os.path.join(root, d)))
        for n in sorted(names):
            p = os.path.join(root, n)
            rel = os.path.relpath(p, project)
            if rel.startswith("..") or not inside(project, p):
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
    if base.startswith("_subq_advisor_round_") or "_subq_advisor_round_" in base:
        return "advisor_rounds"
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
    if base.endswith((".log",)):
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


def clean_refs(refs):
    """Model-provided evidence refs must stay project-relative (no absolute/.. paths)."""
    out = []
    for r in refs or []:
        s = str(r).strip()
        if not s or s.startswith(("/", "~")) or ".." in s.split("/"):
            continue
        out.append(s[:300])
    return out[:50]


def analyse(project):
    """Deterministic inventory. Reads ONLY inside the project."""
    name = project_name(project)
    files = walk_project(project)
    by_cat = {}
    for rel, _sz in files:
        by_cat.setdefault(category_of(rel), []).append(rel)

    def p(*parts):
        return os.path.join(project, *parts)

    scope = read_json(project, p("state", "scope.json")) or {}
    campaign = read_json(project, p("state", "campaign.json")) or read_json(project, p("state", "aiyzen.json")) or {}
    lead_rows = read_jsonl(project, p("state", "leads.jsonl"))
    status_rows = read_jsonl(project, p("state", "lead_status.jsonl"))
    finding_rows = read_jsonl(project, p("state", "findings.jsonl"))
    esc_rows = read_jsonl(project, p("state", "escalations.jsonl"))
    chain_rows = read_jsonl(project, p("state", "chains.jsonl"))
    graph = read_json(project, p("state", "lead_graph.json")) or {}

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
            "evidence_refs": [f"state/leads.jsonl:{ln}"] + (["state/lead_status.jsonl"] if sr else []),
        }
    for lid, r in last.items():
        if lid not in leads:
            leads[lid] = {
                "id": lid, "origin": "lead_status.jsonl", "status": lead_status(r),
                "potential_target": str(r.get("lead") or lid), "chain_with_findings": [],
                "expand_via": skill_like([r.get("next_skill"), r.get("skill")]),
                "skills": skill_like([r.get("skill")]),
                "actionable": lead_status(r) not in ("CLOSED", "EXHAUSTED"),
                "next_action": f"run {r.get('next_skill') or 'triage'} on {r.get('lead') or lid}",
                "evidence_refs": ["state/lead_status.jsonl"],
            }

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
        "project": project,
        "project_name": name,
        "task_id": name,
        "generated_at": now(),
        "targets": targets,
        "leads": [leads[k] for k in sorted(leads)],
        "counts": {},
        "questions_answers": qa,
        "actionable_leads": actionable,
        "model": FORCED_MODEL,
        "model_provider": FORCED_PROVIDER,
        "inventory": {
            "files": len(files),
            "by_category": {k: len(v) for k, v in sorted(by_cat.items())},
            "findings": findings[:100],
            "chains": chains[:100],
        },
    }
    data["counts"] = counts_of(data)
    return data, files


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


def read_context(project, files):
    """Bounded file contents, project-only, prioritised. This is the model's whole view."""
    prio = {"scope": 0, "findings": 1, "leads": 2, "tests": 3, "brain": 4, "graph": 5, "vault": 6, "reports": 7}
    rows = []
    for rel, sz in files:
        if category_of(rel) == "advisor_rounds":
            continue
        if sz > 2 * 1024 * 1024:
            continue
        rows.append((prio.get(category_of(rel), 8), sz, rel))
    rows.sort()
    out, budget = [], CONTEXT_BUDGET
    for _pr, _sz, rel in rows:
        if budget <= 0:
            break
        b = read_bytes(project, os.path.join(project, rel), PER_FILE)
        if not b or b"\0" in b:
            continue
        t = b.decode("utf-8", "replace")
        chunk = f"--- FILE {rel} ---\n{t}\n"
        out.append(chunk)
        budget -= len(chunk)
    return "".join(out)


def prompt_for(data, context):
    skeleton = {"targets": data["targets"], "leads": data["leads"][:80],
                "questions_answers": data["questions_answers"], "counts": data["counts"]}
    return (
        "You are the SubQ advisor doing ONE operator-invoked round for ONE project.\n"
        f"Project: {data['project_name']} ({data['project']})\n"
        "You have NO tools: the project files below are everything you may use. Never mention "
        "or invent anything outside this project.\n\n"
        "Study the WHOLE project: scope, resources, targets, attack surface, findings, leads, "
        "logs/test reports, vault, graphs.\n\n"
        "Answer, and go beyond, these questions: which targets are fully exhausted (with every "
        "applicable skill marked); which need more work (with skills); how many leads and their "
        "status (OPEN/CLOSED/PARTIAL/CHAINABLE/EXPANDABLE/EXHAUSTED) with skills; where each lead "
        "comes from; what target each lead points to; which lead chains with which finding(s); how "
        "to chain and expand; what the vault and graph nodes say about their connections.\n\n"
        "Deterministic skeleton (counts stay canonical):\n" + json.dumps(skeleton, indent=1)[:40000] +
        "\n\nProject files (bounded):\n" + context +
        "\n\nReply with ONE JSON object only (no prose, no code fence), same keys as the skeleton:\n"
        '{"targets":[{"target":"...","state":"exhausted|needs_more","skills":["..."]}],'
        '"leads":[{"id":"...","origin":"...","status":"OPEN|CLOSED|PARTIAL|CHAINABLE|EXPANDABLE|EXHAUSTED",'
        '"potential_target":"...","chain_with_findings":["..."],"expand_via":["..."],"skills":["..."],'
        '"actionable":true,"next_action":"...","evidence_refs":["relative/path"]}],'
        '"questions_answers":{"1_fully_exhausted_targets":[],"2_targets_needing_more_work":[],'
        '"3_leads_and_status":{},"4_lead_origins":{},"5_potential_targets":{},"6_chainable_leads":{},'
        '"7_how_to_chain_and_expand":[],"8_graph_connections":{}}}\n'
        "evidence_refs must be project-relative paths. Keep every concrete lead you can justify."
    )


def _parse_events(stdout):
    """opencode --format json event stream -> (text, model ids seen, tokens, error message)."""
    out, models, tokens, err = "", [], {}, ""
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
            return out, models, tokens, err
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
        if obj.get("type") == "error":
            e = obj.get("error") or {}
            err = str(e.get("message") or e)[:400]
            continue
        mid = obj.get("modelID") or part.get("modelID")
        pid = obj.get("providerID") or part.get("providerID")
        if mid and pid:
            mid = str(mid)
            models.append(mid if mid.startswith(str(pid) + "/") else f"{pid}/{mid}")
        if isinstance(part.get("tokens"), dict):
            tk = part["tokens"]
            tokens["input"] = tokens.get("input", 0) + int(tk.get("input") or 0)
            tokens["output"] = tokens.get("output", 0) + int(tk.get("output") or 0)
            if tk.get("cost") is not None:
                tokens["cost"] = tokens.get("cost", 0) + float(tk.get("cost") or 0)
        if part.get("cost") is not None:
            tokens["cost"] = tokens.get("cost", 0) + float(part.get("cost") or 0)
        if obj.get("type") == "text" and isinstance(part.get("text"), str):
            out += part["text"]
        elif isinstance(obj.get("text"), str):
            out += obj["text"]
    return out, models, tokens, err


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


def opencode_bin():
    return (os.environ.get("ADVISOR_OPENCODE") or shutil.which("opencode")
            or os.path.join(HOME, ".opencode/bin/opencode"))


def new_session_id():
    return "ses_advisor" + uuid.uuid4().hex


def session_env(sid):
    """Per-run provider headers: the OpenCode Go endpoint sometimes needs x-opencode-session."""
    cfg = {"provider": {FORCED_PROVIDER: {"options": {"headers": {SESSION_HEADER: sid}}}}}
    return json.dumps(cfg)


def run_env(sid):
    e = dict(os.environ)
    e["OPENCODE_CONFIG_CONTENT"] = session_env(sid)
    e["AIYZEN_NO_FALLBACK"] = "1"       # never let the auto-fallback plugin switch the advisor model
    e["OPENCODE_ADVISOR_SESSION"] = sid
    return e


def model_command(args, sid):
    raw = (os.environ.get("AIYZEN_ADVISOR_CMD") or "").strip()
    if raw:
        return shlex.split(raw)
    return [opencode_bin(), "run", "--standalone", "-m", FORCED_MODEL, "--format", "json",
            "--archived", "--agent", FORCED_AGENT, "--session", sid]


def verify_session_header(project, sid):
    """Prove the per-run x-opencode-session header reaches the provider config."""
    if (os.environ.get("AIYZEN_ADVISOR_CMD") or "").strip():
        return {"header": SESSION_HEADER, "session": sid, "verified": True,
                "how": "OPENCODE_CONFIG_CONTENT handed to the agent command"}
    try:
        r = subprocess.run([opencode_bin(), "debug", "config", "--standalone"],
                           capture_output=True, text=True, timeout=90, cwd=project, env=run_env(sid))
        for src in json.loads(r.stdout):
            prov = ((src.get("info") or {}).get("providers") or {}).get(FORCED_PROVIDER) or {}
            heads = ((prov.get("options") or {}).get("headers") or prov.get("headers") or {})
            if SESSION_HEADER in heads:
                return {"header": SESSION_HEADER, "session": sid, "verified": True,
                        "how": "opencode debug config --standalone shows the merged provider header"}
    except (OSError, ValueError, subprocess.TimeoutExpired):
        pass
    return {"header": SESSION_HEADER, "session": sid, "verified": False,
            "how": "opencode debug config --standalone did not show the provider header"}


def verify_session_model(project, sid):
    """Ask the CLI which model the session actually used (its own record)."""
    if (os.environ.get("AIYZEN_ADVISOR_CMD") or "").strip():
        return None
    try:
        r = subprocess.run([opencode_bin(), "session", "export", sid, "--standalone"],
                           capture_output=True, text=True, timeout=90, cwd=project, env=run_env(sid))
        info = (json.loads(r.stdout) or {}).get("info") or {}
        m = info.get("model") or {}
        if m.get("id"):
            return f"{m.get('providerID')}/{m.get('id')}"
    except (OSError, ValueError, subprocess.TimeoutExpired):
        pass
    return None


def call_model(args, data, sid):
    prompt = prompt_for(data, read_context(data["project"], data["_files"]))
    cmd = model_command(args, sid)
    try:
        r = subprocess.run(cmd + [prompt], capture_output=True, text=True,
                           timeout=args.timeout, cwd=data["project"], env=run_env(sid))
    except subprocess.TimeoutExpired:
        return None, {}, f"timed out after {args.timeout}s"
    except FileNotFoundError:
        return None, {}, f"agent command not found ({cmd[0]})"
    except OSError as exc:
        return None, {}, str(exc)
    text, models, tokens, err = _parse_events(r.stdout)
    meta = {"observed_models": sorted(set(models)), "tokens": tokens}
    wrong = [m for m in set(models) if m != FORCED_MODEL]
    if wrong:
        return None, meta, f"WRONG MODEL executed: {', '.join(sorted(wrong))} (forced {FORCED_MODEL})"
    if r.returncode != 0:
        return None, meta, f"model exit {r.returncode}: {(err or r.stderr or '').strip()[:300]}"
    if err:
        return None, meta, f"provider error: {err}"
    if not text.strip():
        return None, meta, "empty model reply"
    return text, meta, None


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
            base["evidence_refs"] = clean_refs(base.get("evidence_refs"))
            merged.append(base)
        have = {m["id"] for m in merged}
        for lid, l in det.items():
            if lid not in have:
                merged.append(l)
        data["leads"] = merged
    if isinstance(model_obj.get("questions_answers"), dict):
        qa = dict(data["questions_answers"])
        qa.update(model_obj["questions_answers"])
        data["questions_answers"] = qa
    return data


def main():
    ap = argparse.ArgumentParser(description="one on-demand advisor round for one project (operator-invoked only)")
    ap.add_argument("--project", default=os.getcwd(), help="task/project directory to study (default: cwd)")
    ap.add_argument("--model", default=None, help=f"optional; must be {FORCED_MODEL}")
    ap.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    a = ap.parse_args()
    project = os.path.realpath(os.path.abspath(os.path.expanduser(a.project)))
    if not os.path.isdir(project):
        print(f"subq_advisor: not a directory: {project}", file=sys.stderr)
        return 2
    if a.model and a.model.strip() != FORCED_MODEL:
        print(f"subq_advisor: REFUSED model {a.model!r} - the advisor only runs {FORCED_MODEL} "
              "(no fallback, no other model)", file=sys.stderr)
        return 2
    name = project_name(project)
    data, files = analyse(project)
    data["_files"] = files

    attempts, text, meta, err, sid = [], None, {}, None, None
    for i in (1, 2):
        sid = new_session_id()
        hdr = verify_session_header(project, sid)
        if not hdr["verified"]:
            print(f"subq_advisor: cannot prove {SESSION_HEADER} reaches the provider "
                  f"({hdr['how']}); refusing to run", file=sys.stderr)
            return 1
        text, meta, err = call_model(a, data, sid)
        used = verify_session_model(project, sid) if text else None
        if used and used != FORCED_MODEL:
            text, err = None, f"WRONG MODEL in session record: {used} (forced {FORCED_MODEL})"
        attempts.append({"attempt": i, "session": sid, "header_verified": hdr["verified"],
                         "observed_models": meta.get("observed_models", []),
                         "session_model": used, "error": err})
        if text:
            break
        print(f"subq_advisor: attempt {i} failed: {err}", file=sys.stderr)
    if not text:
        print(f"subq_advisor: FAILED - {FORCED_MODEL} could not be used; no round file written", file=sys.stderr)
        return 1

    obj = extract_json(text)
    if obj is None:
        print("subq_advisor: FAILED - model reply was not the required JSON object; no round file written",
              file=sys.stderr)
        return 1
    data = merge(data, obj)

    prefix = name
    data["round"] = next_round(project, prefix)
    data["counts"] = counts_of(data)
    data["actionable_leads"] = sorted({str(l.get("id")) for l in data["leads"] if l.get("actionable")})
    data["session"] = sid
    data["session_header"] = SESSION_HEADER
    data["model_enforced"] = "opencode run -m with AIYZEN_NO_FALLBACK=1"
    data["model_verified"] = ("session-record" if attempts[-1].get("session_model")
                              else "event-stream" if attempts[-1].get("observed_models")
                              else "requested (CLI -m, no model id in the event stream)")
    data["tokens"] = meta.get("tokens") or {}
    data["attempts"] = attempts
    data.pop("_files", None)
    json_path = os.path.join(project, f"{prefix}_SUBQ_ADVISOR_ROUND_{data['round']}.json")
    if not inside(project, json_path):
        print(f"subq_advisor: REFUSED output outside the project: {json_path}", file=sys.stderr)
        return 1
    write_atomic(json_path, json.dumps(data, indent=2, default=str) + "\n")
    print(f"subq advisor round {data['round']} [{FORCED_MODEL}]")
    print(f"  json: {json_path}")
    print(f"  session: {sid} ({SESSION_HEADER} sent, model_verified={data['model_verified']})")
    print(f"  actionable leads: {len(data['actionable_leads'])} - consume them and run the mapped skills")
    return 0


if __name__ == "__main__":
    sys.exit(main())

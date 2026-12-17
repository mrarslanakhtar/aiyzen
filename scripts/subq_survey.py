#!/usr/bin/env python3
"""subq_survey.py - the long-context analyst step of the SubQ council (Savant 1.4).

Feeds the canonical snapshot to subq/subq-savant-1.4 and asks for the ordered candidate list:
chainable leads, escalateable leads/findings, evidence gaps, missing graph edges. Returns a
validated candidate list (ids, source ids, evidence refs, next test, falsify condition,
expected impact, owning skill, confidence). Nothing is changed here; the decision step and
the orchestrator (subq_sync.py) persist it.
"""
import argparse
import json
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
if S not in sys.path:
    sys.path.insert(0, S)

import subq_model  # noqa: E402
import subq_snapshot  # noqa: E402

MAX_CANDIDATES = int(os.environ.get("SUBQ_MAX_CANDIDATES", "20"))
VALID_KINDS = ("lead", "chain", "escalation", "finding", "gap")
VALID_IMPACT = ("critical", "high", "medium", "low")


def valid_skill_names():
    path = os.path.join(subq_snapshot.ROOT, "categories.json")
    try:
        cats = json.loads(open(path, encoding="utf-8").read()).get("categories", [])
        return {s for c in cats for s in c.get("skills", [])}
    except Exception:
        return set()


def build_prompt(snap, max_candidates=MAX_CANDIDATES):
    return (
        "You are the SubQ Savant, the long-context analyst of the AIYZEN pentest engine.\n"
        f"Project: {os.path.basename(snap['project'])}.\n"
        f"The attached file is the canonical snapshot {snap['snapshot_id']} "
        f"({snap['chars']} chars) of the WHOLE campaign: the state files, the whole vault and "
        "the full skill catalogue. It is everything you may use. Never invent an id, path or "
        "fact that is not in it.\n\n"
        "Mission: identify the best candidate actions for the engine's next moves, in "
        "priority order, to maximise validated Critical impact per unit of effort. Cover:\n"
        "- chainable leads (a confirmed primitive that can combine with another finding/asset);\n"
        "- escalateable leads/findings (escalation-on-landing / total-kill paths and the "
        "missing proof steps);\n"
        "- unclosed coverage or evidence gaps that block a kill;\n"
        "- missing graph edges (the exact next test that links two nodes).\n"
        "Do NOT re-propose a lead or action that is already closed, parked or falsified "
        "unless the snapshot contains NEW evidence for it; if you do, cite that evidence.\n\n"
        "Rules for every candidate:\n"
        "- source_ids: exact identifiers from the snapshot (finding/lead/chain ids, node names);\n"
        "- evidence_refs: project-relative paths that appear in the snapshot;\n"
        "- next_test: one concrete, single-premise test (what to send or run next);\n"
        "- falsify_if: the observation that would kill it;\n"
        "- expected_impact: critical | high | medium | low;\n"
        "- skill: the exact owning skill name from the catalogue (it must exist there);\n"
        "- confidence: 0..1, your calibrated probability that the candidate is real and "
        "worth pursuing.\n\n"
        "Return ONLY one JSON object, no prose and no code fence:\n"
        '{"situation":"3-6 sentences: where the campaign stands and the biggest gap",'
        '"candidates":[{"id":"C1","kind":"lead|chain|escalation|finding|gap","title":"...",'
        '"target":"...","source_ids":["..."],"evidence_refs":["..."],"why":"...",'
        '"missing_edge":"...","next_test":"...","falsify_if":"...",'
        '"expected_impact":"critical|high|medium|low","chain_with":["..."],'
        '"skill":"<skill-name>","confidence":0.0}],"notes":"..."}\n'
        f"At most {max_candidates} candidates. Order them by what you would pursue first."
    )


def _clean_refs(refs):
    out = []
    for r in refs or []:
        s = str(r).strip()
        if not s or s.startswith(("/", "~")) or ".." in s.split("/"):
            continue
        if s not in out:
            out.append(s[:300])
    return out[:50]


def _clean_ids(ids):
    out = []
    for i in ids or []:
        s = str(i).strip()[:120]
        if s and s not in out:
            out.append(s)
    return out[:30]


def normalize_candidates(obj, valid_skills):
    raw = obj.get("candidates") if isinstance(obj, dict) else None
    if not isinstance(raw, list):
        return []
    out, seen = [], set()
    for i, c in enumerate(raw):
        if not isinstance(c, dict):
            continue
        cid = str(c.get("id") or "").strip()
        if not cid or cid in seen:
            cid = f"C{i + 1}"
            while cid in seen:
                cid += "x"
        seen.add(cid)
        kind = str(c.get("kind") or "lead").strip().lower()
        if kind not in VALID_KINDS:
            kind = "lead"
        impact = str(c.get("expected_impact") or "medium").strip().lower()
        if impact not in VALID_IMPACT:
            impact = "medium"
        try:
            conf = float(c.get("confidence") or 0.5)
        except (TypeError, ValueError):
            conf = 0.5
        conf = max(0.0, min(1.0, conf))
        skill = str(c.get("skill") or "").strip().lower()
        out.append({
            "id": cid,
            "kind": kind,
            "title": str(c.get("title") or "").strip()[:300],
            "target": str(c.get("target") or "").strip()[:300],
            "source_ids": _clean_ids(c.get("source_ids")),
            "evidence_refs": _clean_refs(c.get("evidence_refs")),
            "why": str(c.get("why") or "").strip()[:1200],
            "missing_edge": str(c.get("missing_edge") or "").strip()[:600],
            "next_test": str(c.get("next_test") or "").strip()[:600],
            "falsify_if": str(c.get("falsify_if") or "").strip()[:400],
            "expected_impact": impact,
            "chain_with": _clean_ids(c.get("chain_with")),
            "skill": skill,
            "skill_valid": (skill in valid_skills) if valid_skills else bool(skill),
            "confidence": round(conf, 4),
            "order": i,
        })
        if len(out) >= MAX_CANDIDATES:
            break
    return out


def run(project, snapshot=None, timeout=None, max_candidates=MAX_CANDIDATES, write=True):
    """Build the snapshot (or use the given one) and call the Savant. Returns a result dict."""
    snap = snapshot or subq_snapshot.build(project)
    if not snap.get("state_dir"):
        return {"ok": False, "error": "no state directory found (looked for state/ and 07_state/)"}
    txt_path, meta = subq_snapshot.write_snapshot(snap["state_dir"], snap)
    res = subq_model.call_savant(build_prompt(snap, max_candidates), txt_path,
                                 snap["project"], timeout=timeout)
    out = {"ok": False, "error": res.get("error", ""), "snapshot": meta,
           "snapshot_id": snap["snapshot_id"], "session": res.get("session"),
           "tokens": res.get("tokens", {}), "model_requested": subq_model.SAVANT_MODEL,
           "observed_models": res.get("observed_models", []),
           "session_model": res.get("session_model"), "situation": "",
           "candidates": [], "raw_text": res.get("text", ""), "notes": ""}
    if not res.get("ok"):
        return out
    obj = subq_model.extract_json(res.get("text", ""))
    if obj is None:
        out["error"] = "model reply was not the required JSON object"
        return out
    cands = normalize_candidates(obj, valid_skill_names())
    out.update({"ok": True, "situation": str(obj.get("situation") or "")[:2000],
                "candidates": cands, "notes": str(obj.get("notes") or "")[:2000]})
    if write:
        subq = os.path.join(snap["state_dir"], "subq")
        os.makedirs(os.path.join(subq, "surveys"), exist_ok=True)
        round_no = 1
        last = os.path.join(subq, "last.json")
        if os.path.isfile(last):
            try:
                round_no = int(json.loads(open(last).read()).get("round", 0)) + 1
            except Exception:
                pass
        payload = {"round": round_no, "ts": subq_snapshot.now_iso(),
                   "snapshot_id": snap["snapshot_id"], "situation": out["situation"],
                   "candidates": cands, "notes": out["notes"],
                   "model": subq_model.SAVANT_MODEL, "session": out["session"],
                   "tokens": out["tokens"]}
        path = os.path.join(subq, "surveys", f"survey-{round_no}.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2)
        out["survey_file"] = path
        out["round"] = round_no
    return out


def main():
    ap = argparse.ArgumentParser(description="SubQ council survey (Savant 1.4)")
    ap.add_argument("--project", default=os.getcwd())
    ap.add_argument("--timeout", type=int)
    ap.add_argument("--max-candidates", type=int, default=MAX_CANDIDATES)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    r = run(a.project, timeout=a.timeout, max_candidates=a.max_candidates)
    if a.json:
        print(json.dumps({k: v for k, v in r.items() if k != "raw_text"}, indent=2))
    else:
        if not r.get("ok"):
            print(f"subq survey FAILED: {r.get('error')}")
        else:
            print(f"subq survey round {r.get('round')} [{r.get('model_requested')}] "
                  f"snapshot {r['snapshot_id'][:12]} -> {len(r['candidates'])} candidates")
            print(f"  survey: {r.get('survey_file')}")
            print(f"  situation: {r.get('situation','')[:300]}")
    return 0 if r.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())

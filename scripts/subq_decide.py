#!/usr/bin/env python3
"""subq_decide.py - the judge step of the SubQ council (Snap 1.3 decision model).

Takes the top N candidates from the Savant survey (default 10) plus the snapshot id and asks
subq/subq-snap-1.3 three calibrated questions through the OpenCode decision endpoint:
  pursue_next   choice  which candidate should the engine pursue next?
  escalate_best choice  which candidate is most likely to convert to Critical/P1?
  top_ready     predicate is the top candidate ready to act on now without more recon?
Returns the choice distribution (per-candidate probabilities + confidence) and a structured
decision. Pure function over the candidates: no state is changed here.
"""
import argparse
import json
import os
import sys

S = os.path.dirname(os.path.abspath(__file__))
if S not in sys.path:
    sys.path.insert(0, S)

import subq_model  # noqa: E402

DEFAULT_TOP = int(os.environ.get("SUBQ_TOP_CANDIDATES", "10"))


def _choice_desc(c):
    bits = [str(c.get("kind") or "lead"), str(c.get("title") or "")[:140]]
    imp = c.get("expected_impact")
    if imp:
        bits.append(f"impact {imp}")
    bits.append(f"conf {c.get('confidence')}")
    if c.get("skill"):
        bits.append(f"skill {c.get('skill')}")
    return " | ".join(bits)[:260]


def build_payload(candidates, snapshot_id, project="", top=DEFAULT_TOP):
    short = list(candidates[:top])
    choices = [{"value": c["id"], "description": _choice_desc(c)} for c in short]
    choices.append({"value": "none",
                    "description": "No candidate is ready; pause and wait for new evidence."})
    intro = (
        f"Snapshot {snapshot_id}. You are the SubQ Snap judge for the AIYZEN pentest engine. "
        f"Project: {os.path.basename(project) if project else 'campaign'}. "
        f"Below are the {len(short)} candidates the long-context analyst proposed from the whole "
        "campaign state (vault + hub + graph + state files), with their evidence, missing edge, "
        "next test and falsify condition. Pick the best next move: maximise validated Critical "
        "impact per unit of effort. Prefer candidates with concrete evidence and a single "
        "high-value test; avoid candidates that repeat closed work."
    )
    questions = [
        {"type": "choice", "name": "pursue_next",
         "instructions": "Which candidate should the engine pursue next?",
         "choices": choices},
        {"type": "choice", "name": "escalate_best",
         "instructions": "Which candidate is most likely to convert into a Critical/P1 finding (total kill) with the least extra work?",
         "choices": choices},
        {"type": "predicate", "name": "top_ready",
         "instructions": "The most probable pursue_next candidate has enough evidence in the snapshot to act on right now without more recon."},
    ]
    input_parts = [
        {"type": "text", "text": intro},
        {"type": "json", "value": {"snapshot_id": snapshot_id, "project": project,
                                   "candidates": short}},
    ]
    return {"input": input_parts, "questions": questions, "short": short}


def _parse_choice(ans):
    probs = ans.get("probabilities") or []
    out = []
    for p in probs:
        try:
            out.append({"value": p.get("value"), "probability": float(p.get("probability") or 0)})
        except (TypeError, ValueError):
            continue
    out.sort(key=lambda x: -x["probability"])
    choice = ans.get("choice")
    if choice is None and out:
        choice = out[0]["value"]
    top_prob = next((p["probability"] for p in out if p["value"] == choice),
                    out[0]["probability"] if out else 0.0)
    try:
        conf = float(ans.get("confidence") or 0)
    except (TypeError, ValueError):
        conf = 0.0
    return {"choice": str(choice), "probability": round(top_prob, 4),
            "confidence": round(conf, 4),
            "probabilities": [{"value": str(p["value"]), "probability": round(p["probability"], 4)}
                              for p in out]}


def ask(candidates, snapshot_id, project="", top=DEFAULT_TOP, timeout=None):
    """Call the Snap decision model. Returns a structured decision dict."""
    payload = build_payload(candidates, snapshot_id, project, top)
    res = subq_model.call_snap(payload["input"], payload["questions"], timeout=timeout)
    out = {"ok": False, "error": res.get("error", ""), "snapshot_id": snapshot_id,
           "model": subq_model.SNAP_MODEL, "chosen": "none", "chosen_probability": 0.0,
           "confidence": 0.0, "ranking": [], "escalate_best": {"choice": "none",
           "probability": 0.0, "confidence": 0.0, "probabilities": []},
           "top_ready": 0.0, "answers": res.get("answers") or [],
           "tokens": res.get("tokens") or {}}
    if not res.get("ok"):
        return out
    by_name = {a.get("name"): a for a in out["answers"] if isinstance(a, dict)}
    for a in out["answers"]:
        if isinstance(a, dict) and a.get("type") == "error":
            out["error"] = f"answer error on {a.get('name')}: {a.get('reason')} {a.get('message', '')}"
            return out
    pursue = by_name.get("pursue_next")
    if not isinstance(pursue, dict) or pursue.get("type") != "choice":
        out["error"] = "missing pursue_next choice answer"
        return out
    pc = _parse_choice(pursue)
    out.update({"chosen": pc["choice"], "chosen_probability": pc["probability"],
                "confidence": pc["confidence"], "ranking": pc["probabilities"]})
    esc = by_name.get("escalate_best")
    if isinstance(esc, dict) and esc.get("type") == "choice":
        out["escalate_best"] = _parse_choice(esc)
    tr = by_name.get("top_ready")
    if isinstance(tr, dict) and tr.get("type") == "predicate":
        try:
            out["top_ready"] = round(float(tr.get("probability") or 0), 4)
        except (TypeError, ValueError):
            pass
    out["ok"] = True
    return out


def _load_candidates(path):
    d = json.loads(open(path, encoding="utf-8").read())
    if isinstance(d, dict):
        return d.get("candidates") or [], d.get("snapshot_id") or ""
    return d, ""


def main():
    ap = argparse.ArgumentParser(description="SubQ council decide step (Snap 1.3)")
    ap.add_argument("--candidates", required=True, help="survey JSON with candidates[] and snapshot_id")
    ap.add_argument("--project", default="")
    ap.add_argument("--top", type=int, default=DEFAULT_TOP)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    cands, sid = _load_candidates(a.candidates)
    r = ask(cands, sid, a.project, a.top)
    if a.json:
        print(json.dumps(r, indent=2))
    else:
        if not r["ok"]:
            print(f"subq decide FAILED: {r['error']}")
        else:
            print(f"subq decide [{r['model']}]: pursue {r['chosen']} "
                  f"(p={r['chosen_probability']}, conf={r['confidence']}) | "
                  f"escalate {r['escalate_best']['choice']} "
                  f"(p={r['escalate_best']['probability']}) | top_ready={r['top_ready']}")
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

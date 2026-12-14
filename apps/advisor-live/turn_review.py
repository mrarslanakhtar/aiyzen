#!/usr/bin/env python3
"""turn_review.py - passive per-turn advisor (OMP-style essence, AIYZEN-sized).

Called by the advisor-feed plugin on session.idle with the session transcript in
<campaign>/state/turn_context.json. Reviews ONLY the new delta of the transcript and
emits at most 3 short notes tagged blocker/concern/nit; stays silent (NONE) when the
turn is fine. Stateful guards keep it from repeating itself:

  - delta: only messages after the last reviewed index per session
  - emission guard: fingerprints of past notes; a repeat is dropped unless it escalates
    to blocker
  - silent default, max 3 notes, bounded context (1200 chars/message)
  - never blocks the session: any error returns silently
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
DEFAULT_MODEL = "opencode-go/subq-savant-1.4-free"
MAX_NOTES = 3


def parse_json_events(stdout):
    out = ""
    for line in (stdout or "").splitlines():
        line = line.strip()
        if not line or not line.startswith("{"):
            continue
        try:
            o = json.loads(line)
        except Exception:
            continue
        part = o.get("part") if isinstance(o.get("part"), dict) else {}
        if o.get("type") == "text" and part.get("text"):
            out += part["text"]
    return out


def msg_text(m):
    t = m.get("text")
    if isinstance(t, str):
        return t
    c = m.get("content")
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return " ".join((p.get("text") or "") for p in c if isinstance(p, dict))
    return ""


def fingerprint(note):
    body = re.sub(r"^(blocker|concern|nit)\s*[:|-]\s*", "", note.strip(), flags=re.I)
    return hashlib.sha1(body.lower().encode()).hexdigest()[:12]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", required=True)
    ap.add_argument("--target", default="")
    ap.add_argument("--session", default="")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--timeout", type=int, default=120)
    a = ap.parse_args()
    real = os.path.realpath(a.campaign)
    project = os.path.dirname(real) if os.path.basename(real).startswith(("01_recon", "recon")) else real
    st = os.path.join(real, "state")
    try:
        ctx = json.load(open(os.path.join(st, "turn_context.json"), encoding="utf-8"))
    except Exception:
        return 0
    msgs = ctx.get("messages") or []
    sid = a.session or ctx.get("session") or "main"
    statep = os.path.join(st, "advisor_turn_state.json")
    try:
        state = json.load(open(statep))
    except Exception:
        state = {}
    by = state.setdefault("by_session", {})
    ss = by.setdefault(sid, {"seen": 0, "fps": []})
    seen = int(ss.get("seen", 0))
    if len(msgs) <= seen:
        return 0
    delta = msgs[seen:]
    ss["seen"] = len(msgs)

    lines = []
    for m in delta[-8:]:
        role = m.get("role", "?")
        text = (msg_text(m) or "").strip().replace("\r", "")
        if text:
            lines.append(f"[{role}] {text[:1200]}")
    if not lines:
        json.dump(state, open(statep, "w"))
        return 0

    prompt = (
        "You are a passive shadow advisor for an AIYZEN agent session. Review ONLY this new "
        "transcript delta. Reply NONE if the turn is fine or nothing matters. Otherwise give at "
        "most 3 notes, one per line, each starting with `blocker:`, `concern:`, or `nit:` "
        "followed by one concrete sentence (risk, next step, forgotten gate/ledger/tool/negative). "
        "Do not restate what the agent already knows. Be terse.\n\n"
        + "\n".join(lines)
    )
    oc = os.environ.get("AIYZEN_OPENCODE") or shutil.which("opencode") or os.path.join(HOME, ".opencode/bin/opencode")
    try:
        r = subprocess.run([oc, "run", "-m", a.model, "--format", "json", "--archived", "--agent", "plan", prompt],
                           capture_output=True, text=True, timeout=a.timeout, cwd=project)
    except Exception:
        json.dump(state, open(statep, "w"))
        return 0
    text = parse_json_events(r.stdout).strip() if r.returncode == 0 else ""
    if not text or text.upper() == "NONE":
        json.dump(state, open(statep, "w"))
        return 0
    notes, fps = [], ss.setdefault("fps", [])
    for ln in text.splitlines():
        ln = ln.strip(" -*•\t")
        m = re.match(r"^(blocker|concern|nit)\s*[:|-]\s*(.+)$", ln, re.I)
        if not m:
            continue
        sev, body = m.group(1).lower(), m.group(2).strip()
        fp = fingerprint(body)
        if fp in fps and sev != "blocker":
            continue
        fps.append(fp)
        notes.append(f"{sev}: {body}")
        if len(notes) >= MAX_NOTES:
            break
    if not notes:
        json.dump(state, open(statep, "w"))
        return 0
    ss["fps"] = fps[-100:]
    json.dump(state, open(statep, "w"))
    note = "[ADVISOR TURN] " + " | ".join(notes)
    with open(os.path.join(st, "advisor_feed.jsonl"), "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                             "target": a.target or os.path.basename(real), "model": a.model,
                             "advice": note}) + "\n")
    open(os.path.join(st, "advisor_feed.latest"), "w", encoding="utf-8").write(note + "\n")
    os.makedirs(os.path.join(project, "00_memory"), exist_ok=True)
    with open(os.path.join(project, "00_memory", "ADVISOR_LIVE.md"), "a", encoding="utf-8") as fh:
        fh.write(f"\n## {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} (turn)\n\n{note}\n")
    print(note)
    return 0


if __name__ == "__main__":
    sys.exit(main())

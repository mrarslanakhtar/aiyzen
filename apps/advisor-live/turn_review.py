#!/usr/bin/env python3
"""turn_review.py - passive per-turn advisor (OMP-style essence, AIYZEN-sized).

Content-addressed delta per session: the cursor is a hash of the last reviewed message,
committed only after a successful review. Notes are ranked (blocker/concern/nit), capped
at 2, deduped by fingerprint (blocker may repeat), and routed:
  - blocker/concern -> state/advisor_turn.latest (delivered to the same session, or by the
    next prompt hook when synthetic delivery is unavailable) + advisor_feed.jsonl + memory
  - nit -> feed + memory only (no interruption)
State is flock-guarded and written atomically; repeated failures back off and halt at 5.
"""
import argparse
import fcntl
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
MAX_NOTES = 2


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


REDACT = [
    (re.compile(r"(?i)(cookie|authorization|token|bearer|apikey|api_key)\s*[:=]\s*(?:bearer\s+)?\S+"), r"\1: <redacted>"),
    (re.compile(r"eyJ[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"), "<jwt>"),
]


def redact(s):
    for rx, rep in REDACT:
        s = rx.sub(rep, s)
    return s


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
    sid = re.sub(r"[^A-Za-z0-9._-]", "_", a.session or "main")
    ctxp = os.path.join(st, f"turn_context.{sid}.json")
    try:
        ctx = json.load(open(ctxp, encoding="utf-8"))
    except Exception:
        return 0
    msgs = ctx.get("messages") or []
    if not msgs:
        return 0
    content_sig = hashlib.sha1(json.dumps(msgs[-1], sort_keys=True).encode()).hexdigest()[:16]

    statep = os.path.join(st, "advisor_turn_state.json")
    lock = open(statep + ".lock", "a+")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            state = json.load(open(statep))
        except Exception:
            state = {}
        by = state.setdefault("by_session", {})
        ss = by.setdefault(sid, {"sig": "", "fps": [], "fails": 0, "halt_until": 0})
        if ss.get("sig") == content_sig:
            return 0
        if ss.get("fails", 0) >= 5 and time.time() < ss.get("halt_until", 0):
            return 0

        lines = []
        for m in msgs[-8:]:
            role = m.get("role", "?")
            text = redact((msg_text(m) or "").strip().replace("\r", ""))
            if text:
                lines.append(f"[{role}] {text[:1200]}")
        prompt = (
            "You are a passive shadow advisor for an AIYZEN agent session. You have NO tools; the transcript is all you have. Review ONLY this new "
            "transcript delta. Reply NONE if the turn is fine or nothing matters. Otherwise give at "
            "most 2 notes, one per line, each starting with `blocker:`, `concern:`, or `nit:` "
            "followed by one concrete sentence (risk, next step, forgotten gate/ledger/tool/negative). "
            "Do not restate what the agent already knows. Be terse.\n\n" + "\n".join(lines)
        )
        oc = os.environ.get("AIYZEN_OPENCODE") or shutil.which("opencode") or os.path.join(HOME, ".opencode/bin/opencode")
        text = ""
        try:
            r = subprocess.run([oc, "run", "-m", a.model, "--format", "json", "--archived", "--agent", "plan", prompt],
                               capture_output=True, text=True, timeout=a.timeout, cwd=project)
            if r.returncode == 0:
                text = parse_json_events(r.stdout).strip()
            else:
                ss["fails"] = ss.get("fails", 0) + 1
                ss["halt_until"] = time.time() + 1800 if ss["fails"] >= 5 else 0
                json.dump(state, open(statep + ".tmp", "w")); os.replace(statep + ".tmp", statep)
                return 0
        except Exception:
            ss["fails"] = ss.get("fails", 0) + 1
            ss["halt_until"] = time.time() + 1800 if ss["fails"] >= 5 else 0
            json.dump(state, open(statep + ".tmp", "w")); os.replace(statep + ".tmp", statep)
            return 0
        # success: commit cursor now
        ss["sig"] = content_sig
        ss["fails"] = 0
        ss["halt_until"] = 0
        if not text or text.upper() == "NONE":
            json.dump(state, open(statep + ".tmp", "w")); os.replace(statep + ".tmp", statep)
            return 0
        fps = ss.setdefault("fps", [])
        notes, urgent = [], []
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
            if sev in ("blocker", "concern"):
                urgent.append(f"{sev}: {body}")
            if len(notes) >= MAX_NOTES:
                break
        ss["fps"] = fps[-100:]
        json.dump(state, open(statep + ".tmp", "w")); os.replace(statep + ".tmp", statep)
    finally:
        try:
            fcntl.flock(lock, fcntl.LOCK_UN); lock.close()
        except Exception:
            pass

    if not notes:
        return 0
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    note = "[ADVISOR TURN] " + " | ".join(notes)
    with open(os.path.join(st, "advisor_feed.jsonl"), "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"ts": ts, "target": a.target or os.path.basename(real), "model": a.model,
                             "kind": "turn", "advice": note}) + "\n")
    os.makedirs(os.path.join(project, "00_memory"), exist_ok=True)
    with open(os.path.join(project, "00_memory", "ADVISOR_LIVE.md"), "a", encoding="utf-8") as fh:
        fh.write(f"\n## {ts} (turn)\n\n{note}\n")
    # separate file so the daemon's three-section latest is never overwritten
    if urgent:
        tmp = os.path.join(st, "advisor_turn.latest.tmp")
        open(tmp, "w", encoding="utf-8").write("[ADVISOR TURN] " + " | ".join(urgent) + "\n")
        os.replace(tmp, os.path.join(st, "advisor_turn.latest"))
        print("[ADVISOR TURN] " + " | ".join(urgent))
    return 0


if __name__ == "__main__":
    sys.exit(main())

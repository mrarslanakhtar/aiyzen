#!/usr/bin/env python3
"""subq_model.py - shared model calls for the SubQ council.

Two official SubQ models:
  subq/subq-savant-1.4  chat, 4M context  -> the long-context analyst (survey)
  subq/subq-snap-1.3    decision model     -> the judge (classify over the shortlist)

The Savant runs through `opencode run --standalone -m ... --agent subq-advisor` with the
canonical snapshot attached as a file (never through argv: a 4M-char snapshot can exceed the
single-argument limit). The Snap runs through the running OpenCode server's decision endpoint
(`opencode api POST /api/experimental/generate/decisions`), which is the same channel the
`classify` tool uses.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid

HOME = os.path.expanduser("~")
SAVANT_MODEL = os.environ.get("SUBQ_SAVANT_MODEL", "subq/subq-savant-1.4")
SNAP_MODEL = os.environ.get("SUBQ_SNAP_MODEL", "subq/subq-snap-1.3")
SAVANT_AGENT = os.environ.get("SUBQ_SAVANT_AGENT", "subq-advisor")
SAVANT_TIMEOUT = int(os.environ.get("SUBQ_SAVANT_TIMEOUT", "1200"))
SNAP_TIMEOUT = int(os.environ.get("SUBQ_SNAP_TIMEOUT", "240"))


def opencode_bin():
    return (os.environ.get("SUBQ_OPENCODE") or shutil.which("opencode")
            or os.path.join(HOME, ".opencode/bin/opencode"))


def parse_events(stdout):
    """opencode --format json event stream -> (text, models, tokens, error)."""
    out, models, tokens, err = "", [], {}, ""
    raw = (stdout or "").strip()
    for line in raw.splitlines():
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
        if obj.get("type") == "text" and isinstance(part.get("text"), str):
            out += part["text"]
    return out, sorted(set(models)), tokens, err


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


def _session_export_model(sid, project):
    try:
        r = subprocess.run([opencode_bin(), "session", "export", sid, "--standalone"],
                           capture_output=True, text=True, timeout=90, cwd=project)
        info = (json.loads(r.stdout) or {}).get("info") or {}
        m = info.get("model") or {}
        if m.get("id"):
            return f"{m.get('providerID')}/{m.get('id')}"
    except (OSError, ValueError, subprocess.TimeoutExpired):
        pass
    return None


def call_savant(prompt, snapshot_file, project, timeout=None, model=None):
    """One SubQ Savant call. Returns dict(ok, text, model, session, tokens, error)."""
    model = model or SAVANT_MODEL
    timeout = timeout or SAVANT_TIMEOUT
    sid = "ses_subq" + uuid.uuid4().hex[:24]
    cmd = [opencode_bin(), "run", "--standalone", "-m", model, "--format", "json",
           "--archived", "--agent", SAVANT_AGENT, "--session", sid, "--file", snapshot_file,
           prompt]
    env = dict(os.environ)
    env["AIYZEN_NO_FALLBACK"] = "1"  # never let the fallback plugin switch the model
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           cwd=project, env=env)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"timed out after {timeout}s", "session": sid,
                "text": "", "tokens": {}}
    except FileNotFoundError:
        return {"ok": False, "error": f"opencode not found ({cmd[0]})", "session": sid,
                "text": "", "tokens": {}}
    text, models, tokens, err = parse_events(r.stdout)
    wrong = [m for m in models if m != model]
    used = _session_export_model(sid, project)
    res = {"session": sid, "tokens": tokens, "observed_models": models,
           "session_model": used, "text": text, "ok": False, "error": ""}
    if wrong:
        res["error"] = f"WRONG MODEL executed: {', '.join(wrong)} (forced {model})"
        return res
    if used and used != model:
        res["error"] = f"WRONG MODEL in session record: {used} (forced {model})"
        return res
    if r.returncode != 0:
        res["error"] = f"model exit {r.returncode}: {(err or r.stderr or '').strip()[:300]}"
        return res
    if err:
        res["error"] = f"provider error: {err}"
        return res
    if not text.strip():
        res["error"] = "empty model reply"
        return res
    res["ok"] = True
    return res


def call_snap(input_parts, questions, timeout=None, model=None):
    """One SubQ Snap decision call via the running server's decision endpoint.

    Returns dict(ok, answers, tokens, raw, error).
    """
    model = model or SNAP_MODEL
    timeout = timeout or SNAP_TIMEOUT
    provider, mid = model.split("/", 1)
    payload = {"model": {"providerID": provider, "id": mid},
               "input": input_parts, "questions": questions}
    body = json.dumps(payload)
    last_err = ""
    for attempt in (1, 2):
        try:
            r = subprocess.run([opencode_bin(), "api", "POST",
                                "/api/experimental/generate/decisions", "-d", body],
                               capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return {"ok": False, "error": f"snap timed out after {timeout}s", "answers": []}
        except FileNotFoundError:
            return {"ok": False, "error": "opencode not found", "answers": []}
        raw = (r.stdout or "").strip()
        try:
            obj = json.loads(raw)
        except ValueError:
            last_err = f"non-JSON answer: {(raw or r.stderr or '')[:300]}"
            break
        if isinstance(obj, dict) and "_tag" in obj:
            last_err = f"{obj.get('_tag')}: {obj.get('message', '')[:300]}"
            if "ModelNotFound" in str(obj.get("_tag")) and attempt == 1:
                # the running server may still have the old model registry cached
                try:
                    subprocess.run([opencode_bin(), "models"], capture_output=True,
                                   text=True, timeout=30)
                except Exception:
                    pass
                time.sleep(3)
                continue
            break
        data = (obj.get("data") or {}) if isinstance(obj, dict) else {}
        if "answers" not in data:
            last_err = f"unexpected answer shape: {raw[:300]}"
            break
        return {"ok": True, "answers": data.get("answers") or [],
                "tokens": data.get("tokens") or {}, "raw": obj, "error": ""}
    return {"ok": False, "error": last_err or "snap failed", "answers": []}

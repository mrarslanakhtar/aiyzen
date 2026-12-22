#!/usr/bin/env python3
"""redact_logs.py - strip credentials out of run logs before they are mirrored.

Subagent logs echo tool output, and tool output sometimes quotes a live token
(Bearer JWT, API key, cookie, password field). The repo is private, but a log is
not a vault: redact in place, idempotently, and keep the evidence readable.

    python3 redact_logs.py --campaign ~/work/example-campaign [--apply]
"""
import argparse
import os
import re
import time

def _basic_repl(m):
    """Only redact a Basic token that really decodes to user:password.
    'Basic challenge' is prose; 'Basic dXNlcjpwYXNz' is a credential."""
    import base64
    tok = m.group(2)
    try:
        dec = base64.b64decode(tok + "=" * (-len(tok) % 4), validate=False).decode("utf-8", "ignore")
    except Exception:  # noqa: BLE001
        return m.group(0)
    return f"{m.group(1)} [REDACTED]" if ":" in dec and len(dec) >= 3 else m.group(0)


PATTERNS = [
    (re.compile(r"(?i)\b(Bearer)\s+[A-Za-z0-9._~+/=-]{16,}"), r"\1 [REDACTED]"),
    (re.compile(r"(?i)\b(Basic)\s+([A-Za-z0-9+/]{6,}={0,2})(?![A-Za-z0-9+/])"), _basic_repl),
    (re.compile(r"(https?://)[^/\s:@]+:[^/\s@]+@"), r"\1[REDACTED]@"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S), "[REDACTED-PEM]"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{6,}\b"), "[REDACTED-JWT]"),
    (re.compile(r"\b(?:sk-(?:proj-)?[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|coa_[a-f0-9]{24,}|AIza[0-9A-Za-z_-]{20,}|AKIA[0-9A-Z]{16})\b"), "[REDACTED-KEY]"),
    (re.compile(r"(?i)\b((?:access_token|refresh_token|id_token|client_secret|password|passwd|api_key|apikey|session_token|api-key)=)(?!\[REDACTED)[^&\s\"']{8,}"), r"\1[REDACTED]"),
    (re.compile(r"(?i)\b((?:cookie|set-cookie|x-session-id|api-key|authorization|x-api-key)\s*[:=]\s*)(?!\[REDACTED)[A-Za-z0-9%._~+/=-]{12,}"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(\"(?:password|passwd|access_token|refresh_token|id_token|client_secret|api_key|token|session|cookie|authorization|csrf)\"\s*:\s*\")(?!\[REDACTED)[^\"]{3,}"), r"\1[REDACTED]"),
]


def redact(text):
    n = 0
    for rx, rep in PATTERNS:
        before = text
        text, k = rx.subn(rep, text)
        if text != before:
            n += k
    return text, n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=os.environ.get("AIYZEN_CAMPAIGN", os.getcwd()))
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    total_files = total_hits = 0
    roots = [os.path.join(camp, "state", "tests"), os.path.join(camp, "00_memory", "loop")]
    for root, _dirs, files in ((r, d, f) for base in roots if os.path.isdir(base) for r, d, f in os.walk(base)):
        for fn in files:
            if not fn.endswith(".log") or "/raw" in (root + "/"):
                continue  # raw evidence is never rewritten; only logs are sanitized
            p = os.path.join(root, fn)
            try:
                if time.time() - os.path.getmtime(p) < 10:
                    continue  # a live writer holds the fd: an in-place edit would lose its next lines
                text = open(p, errors="replace").read()
            except OSError:
                continue
            new, n = redact(text)
            if n:
                total_files += 1
                total_hits += n
                print(f"{'redacted' if a.apply else 'would redact'} {n:3d} in {os.path.relpath(p, camp)}")
                if a.apply:
                    # in place: os.replace would leave the old inode to any writer
                    with open(p, "r+") as fh:
                        fh.seek(0)
                        fh.write(new)
                        fh.truncate()
    print(f"{'redacted' if a.apply else 'dry run'}: {total_hits} hit(s) in {total_files} file(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

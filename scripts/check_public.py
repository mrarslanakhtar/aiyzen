#!/usr/bin/env python3
"""check_public.py - guard the public repository against private references and secrets.

Run before every push:
    python3 scripts/check_public.py

It checks all tracked text files for:
1. private corpus identifiers and local absolute paths;
2. literal passwords and token shapes that are not placeholders;
3. private program names or report links in native skills;
4. unexpected email addresses outside known placeholder domains.

Imported skills are allowed to keep their public upstream report links; provenance
is recorded in frontmatter and NOTICE-CLAUDE-BUGHUNTER.
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {".git", "dist", "recon", "__pycache__", ".venv", "venv"}
TEXT_EXT = {".md", ".py", ".sh", ".json", ".yml", ".yaml", ".txt", ""}

# Keep this list empty in the public tree. Add project-specific strings in a
# local, untracked override if needed; the manual review in PUBLIC_CONTENT.md
# covers names that must not be written down here.
PRIVATE_STRINGS = []

# Add project-specific program names here if they must never appear in a native
# skill. Keep this list out of the repository when the names themselves are
# sensitive; use the manual review questions in PUBLIC_CONTENT.md then.
NATIVE_PRIVATE_PROGRAMS = []
# environment-specific but intentionally shipped defaults (warn only)
ENV_STRINGS = ("explorer.exe", "/mnt/c/Users")  # WSL-only conveniences, warn not fail

PLACEHOLDER_EMAIL_DOMAINS = {
    "example.com", "example.net", "example.org", "test.com", "evil.com",
    "target.com", "target.tld", "company.com", "acme.com", "mail.com",
    "attacker.tld", "victim.org", "exploit.net", "gmail.com", "localhost",
    "bugcrowdninja.com", "amazon.com", "github.com", "google.com",
    "vsphere.local", "org.com", "new.com", "xyz.com", "email.com",
    "fakedomain12345.com", "parent-corp.example", "customer.parent-corp.example",
    "sub.target.tld", "target-corp.co", "attacker.com", "evil.example.com",
    "target.example", "company.com.evil.com", "domain.com", "gserviceaccount.com", "....gserviceaccount.com", "oob.example", "related-domain.tld",
}

SECRET_PATTERNS = [
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS access key"),
    (re.compile(r"ghp_[A-Za-z0-9]{20,}"), "GitHub PAT"),
    (re.compile(r"sk-[A-Za-z0-9]{20,}"), "API key"),
    (re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"), "Slack token"),
    (re.compile(r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----"), "private key"),
]

PASSWORD_ASSIGN = re.compile(
    r"(?:password|passwd|pwd|PW)[\"']?\s*[=:]\s*['\"]([^'\"]{6,})['\"]", re.I
)
PASSWORD_ALLOW = {"password", "passwd", "pass", "test", "test123", "password123", "changeme", "pw", "x"}


def files():
    out = subprocess.run(["git", "-C", ROOT, "ls-files"], capture_output=True, text=True)
    if out.returncode == 0 and out.stdout.strip():
        names = out.stdout.splitlines()
    else:
        names = []
        for root, dirs, fs in os.walk(ROOT):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for name in fs:
                names.append(os.path.relpath(os.path.join(root, name), ROOT))
    for name in sorted(names):
        if any(part in SKIP_DIRS for part in name.split(os.sep)):
            continue
        if os.path.splitext(name)[1] not in TEXT_EXT and not os.path.basename(name).startswith("."):
            continue
        path = os.path.join(ROOT, name)
        if os.path.isfile(path):
            yield name, path


def native(path):
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return False
    return "aiyzen: imported" not in text and "aiyzen-exhaustion-overlay:start" not in text


def main():
    errors = []
    for name, path in files():
        try:
            text = open(path, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        for needle in PRIVATE_STRINGS:
            if needle in text:
                errors.append(f"{name}: private string `{needle}`")
        is_native = native(path) and name.startswith("skills/")
        if is_native:
            low = text.lower()
            for word in NATIVE_PRIVATE_PROGRAMS:
                if word in low:
                    errors.append(f"{name}: private program name `{word}`")
            if "hackerone.com/reports/" in text:
                errors.append(f"{name}: report link in native skill")
        for pattern, label in SECRET_PATTERNS:
            for match in pattern.finditer(text):
                value = match.group(0)
                if "AKIAIOSFODNN7EXAMPLE" in value:
                    continue
                if "MINIMAL_SCOPE_TOKEN" in value or "YOUR" in value or "USER" in value:
                    continue
                window = text[match.start():match.start() + 120]
                if label == "private key" and "..." in window:
                    continue
                errors.append(f"{name}: possible {label} `{value[:12]}...`")
        for match in PASSWORD_ASSIGN.finditer(text):
            value = match.group(1)
            if value.lower() in PASSWORD_ALLOW or value.startswith("<") or value.startswith("$"):
                continue
            placeholder = ("example", "test", "pass", "pwned", "correct", "brandnew", "invalid", "old", "new", "changeme")
            if any(word in value.lower() for word in placeholder):
                continue
            errors.append(f"{name}: literal password `{value[:4]}...`")
        for match in re.finditer(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})", text):
            domain = match.group(1).lower()
            if domain not in PLACEHOLDER_EMAIL_DOMAINS:
                errors.append(f"{name}: unexpected email domain `{domain}`")

    try:
        reporoot = pathlib.Path(__file__).resolve().parents[1]
        blob = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in reporoot.rglob("*.py") if p.is_file() and ".git" not in str(p))
        hits = [w for w in ENV_STRINGS if w in blob]
        if hits:
            print("WARNING env-default strings present (review each):", ", ".join(hits))
    except Exception:
        pass
    if errors:
        for err in sorted(set(errors)):
            print("FAIL", err)
        print(f"public-check errors={len(set(errors))}")
        return 1
    print("public-check errors=0")
    return 0


if __name__ == "__main__":
    sys.exit(main())

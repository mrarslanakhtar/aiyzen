#!/usr/bin/env python3
"""github_history.py - GitHub history mining (backlog C28, code-leak-recon).

A repo today is a fraction of what an org published before: deleted repos,
author emails in commits, gist drops and Actions artifact names. This tool
walks a bounded set of candidate orgs/users and records those.

    python3 github_history.py --campaign ~/work/example-campaign [--orgs example-org,example-brand]

Output:
  state/gh_history.tsv    org, repo, kind(repo|commit_email|gist|artifact|deleted_repo), value
  state/gh_emails.txt     author emails from commits
  state/gh_internal_refs.txt  internal-looking hostnames in commit messages
Doctrine: 1 request/second (gh), bounded pages, read-only.
"""
import argparse
import json
import os
import re
import subprocess
import time

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
HOST = re.compile(r"\b(?:[a-z0-9-]+\.)+(?:im|app|eu|at|com|org|net|dev|io|pk)\b", re.I)


def gh(path, timeout=60):
    r = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=timeout)
    time.sleep(1)
    if r.returncode != 0:
        return None
    try:
        return json.loads(r.stdout)
    except ValueError:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    ap.add_argument("--orgs", default="", help="comma list; default: brand labels + relations")
    ap.add_argument("--max-repos", type=int, default=30)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    orgs = [x.strip() for x in a.orgs.split(",") if x.strip()]
    if not orgs:
        try:
            est = json.load(open(os.path.join(camp, "state", "estate.json")))["domains"]
            orgs = sorted({d.split(".")[-2] for d in est})
        except (OSError, ValueError, KeyError):
            orgs = []
        try:
            for line in open(os.path.join(camp, "osint", "relations.jsonl"), errors="replace"):
                r = json.loads(line)
                for v in (r.get("from"), r.get("to")):
                    if isinstance(v, str) and "github" in v.lower():
                        orgs.append(v.rstrip("/").split("/")[-1])
        except (OSError, ValueError):
            pass
    orgs = list(dict.fromkeys(o for o in orgs if o))
    try:
        estate_domains = set(json.load(open(os.path.join(camp, "state", "estate.json")))["domains"])
    except (OSError, ValueError, KeyError):
        estate_domains = set()

    def associated(text):
        """A repo is the target's only when it names an estate domain."""
        low = (text or "").lower()
        return any(d in low for d in estate_domains)
    rows, emails, refs = [], set(), set()
    for org in orgs:
        who = gh(f"users/{org}")
        if not who:
            rows.append((org, "", "missing", "no such user/org"))
            continue
        kind = who.get("type", "User").lower()
        owner_assoc = associated(" ".join(str(who.get(k) or "") for k in ("blog", "company", "bio", "name", "location")))
        repos = gh(f"{'orgs' if kind == 'organization' else 'users'}/{org}/repos?per_page=100") or []
        rows.append((org, "", "repo_count", str(len(repos))))
        for repo in repos[: a.max_repos]:
            name = repo.get("name", "")
            meta = gh(f"repos/{org}/{name}") or {}
            blob = " ".join(str(meta.get(k) or "") for k in ("description", "homepage", "name")) + " " + name
            if not (owner_assoc or associated(blob)):
                rows.append((org, name, "candidate_unproven", repo.get("html_url", "")))
                continue
            rows.append((org, name, "repo", repo.get("html_url", "")))
            is_fork = bool(meta.get("fork"))
            commits = gh(f"repos/{org}/{name}/commits?per_page=100") or []
            for c in commits:
                if is_fork and ((c.get("author") or {}).get("login") or "") != org:
                    continue  # a fork carries upstream authors; they are not the target
                msg = ((c.get("commit") or {}).get("message") or "")
                em = (((c.get("commit") or {}).get("author") or {}).get("email") or "")
                if em:
                    emails.add(em)
                    rows.append((org, name, "commit_email", em))
                for h in HOST.findall(msg):
                    if not h.lower().endswith(("github.com", "github.io")):
                        refs.add(h.lower())
                        rows.append((org, name, "commit_ref", h.lower()))
            arts = gh(f"repos/{org}/{name}/actions/artifacts?per_page=50")
            for art in (arts or {}).get("artifacts", [])[:20]:
                rows.append((org, name, "artifact", art.get("name", "")))
        gists = (gh(f"users/{org}/gists?per_page=50") or []) if owner_assoc else []
        for g in gists[:20]:
            files = list((g.get("files") or {}).keys())
            rows.append((org, "gists", "gist", ",".join(files)[:120]))
    st = os.path.join(camp, "state")
    os.makedirs(st, exist_ok=True)
    with open(os.path.join(st, "gh_history.tsv"), "w") as fh:
        fh.write("org\trepo\tkind\tvalue\n")
        for r in rows:
            fh.write("\t".join(r) + "\n")
    open(os.path.join(st, "gh_emails.txt"), "w").write("\n".join(sorted(emails)) + ("\n" if emails else ""))
    open(os.path.join(st, "gh_internal_refs.txt"), "w").write("\n".join(sorted(refs)) + ("\n" if refs else ""))
    kinds = {}
    for r in rows:
        kinds[r[2]] = kinds.get(r[2], 0) + 1
    print(f"{len(orgs)} org(s), {len(rows)} row(s) {kinds}, {len(emails)} email(s), {len(refs)} internal ref(s)")


if __name__ == "__main__":
    main()

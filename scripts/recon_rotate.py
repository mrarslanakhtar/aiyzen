#!/usr/bin/env python3
"""recon_rotate.py - recon category x free-model rotation matrix (resumable).

Every recon skill runs once per free model, 2 skills per subagent, 5 subagents per
wave. Existing outputs are NEVER deleted: new results go to
<state>/tests/<skill>/rot/<model-slug>/ (separate from the original round dirs).

    python3 recon_rotate.py --target kraken init          # build matrix from category_loop RECON
    python3 recon_rotate.py --target kraken next          # 5 batches (<=2 skills, 1 model) with prompts
    python3 recon_rotate.py --target kraken done --skill host-coverage --model opencode/big-pickle
    python3 recon_rotate.py --target kraken status
"""
import argparse
import fcntl
import json
import os
import re
import sys
import time

HOME = os.path.expanduser("~")
S = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(S)

MAX_PARALLEL = 5
FREE_MODELS = [
    "opencode/big-pickle",
    "opencode/deepseek-v4.1-flash-free",
    "opencode/flint-v1.1-free",
    "opencode/hy4-flash-free",
    "opencode/mimo-v2.6-flash-free",
    "opencode/nemotron-3.5-lightning-free",
    "subq/subq-savant-1.4",
    "tokenrouter/deepseek/deepseek-v4.1-flash-1017-free",
    "crowllm/nemotron-3-ultra-550b-a55b:free",
]


def slug(m):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", m)


def paths(target, base):
    d = os.path.join(os.path.expanduser(base), target)
    return d, os.path.join(d, "state", "recon_matrix.json")


def recon_skills():
    t = open(os.path.join(S, "category_loop.py"), encoding="utf-8").read()
    m = re.search(r"RECON\s*=\s*\[(.*?)\]", t, re.S)
    return re.findall(r'"([a-z0-9-]+)"', m.group(1))


def load(p):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def save(p, d):
    tmp = p + ".tmp"
    json.dump(d, open(tmp, "w", encoding="utf-8"), indent=2)
    os.replace(tmp, p)


class matrix_lock:
    """Exclusive lock around a read-modify-write of the matrix file."""

    def __init__(self, mp):
        self.mp = mp

    def __enter__(self):
        os.makedirs(os.path.dirname(self.mp), exist_ok=True)
        self.fh = open(self.mp + ".lock", "a+")
        fcntl.flock(self.fh, fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc):
        try:
            fcntl.flock(self.fh, fcntl.LOCK_UN)
            self.fh.close()
        except Exception:
            pass


def init(target, base):
    d, mp = paths(target, base)
    if not os.path.isdir(os.path.join(d, "state")):
        print(f"no campaign state: {d}")
        return 2
    old = load(mp) or {}
    done = set(old.get("done") or [])
    skills = recon_skills()
    m = {"target": target, "skills": skills, "models": FREE_MODELS, "done": sorted(done),
         "total": len(skills) * len(FREE_MODELS)}
    save(mp, m)
    print(f"matrix: {len(skills)} skills x {len(FREE_MODELS)} models = {m['total']} runs ({len(done)} already done)")
    return 0


def next_wave(target, base, size=MAX_PARALLEL, retry_unavailable=False):
    d, mp = paths(target, base)
    m = load(mp)
    if not m:
        print("matrix missing; run init"); return 2
    done = set(m.get("done") or [])
    unavailable = [] if retry_unavailable else list((m.get("unavailable") or {}).keys())

    def lane_down(model):
        return any(u.endswith("/*") and model.startswith(u[:-1]) or u == model for u in unavailable)

    pairs = []
    # model-major so one subagent gets 2 skills on the SAME model
    for model in m["models"]:
        if lane_down(model):
            continue
        for skill in m["skills"]:
            key = f"{skill}|{model}"
            if key not in done:
                pairs.append((skill, model))
    if not pairs:
        if unavailable:
            print(f"NO RUNNABLE PAIRS (lanes unavailable: {', '.join(unavailable)}; retry with --retry-unavailable)")
        else:
            print("ALL DONE")
        return 0
    # group 2 skills per model per batch
    batches = []
    i = 0
    while i < len(pairs) and len(batches) < size:
        skill, model = pairs[i]
        grp = [skill]
        j = i + 1
        while j < len(pairs) and len(grp) < 2 and pairs[j][1] == model:
            grp.append(pairs[j][0]); j += 1
        batches.append({"skills": grp, "model": model})
        i = j
    out = []
    for b in batches:
        prompt = make_prompt(target, d, b)
        out.append({**b, "prompt": prompt})
    print(json.dumps({"remaining": len(pairs), "wave": out}, indent=2))
    return 0


def make_prompt(target, campaign, b):
    skills = b["skills"]
    model = b["model"]
    lines = [
        f"RECON ROTATION RUN - target {target}, model {model}.",
        f"Work dir: {campaign} (campaign state in {campaign}/state). You are ONE worker in a matrix; DO NOT touch other runs' files.",
        f"POLICY FIRST: read the program's verbatim policy copy - the exact PDF/text the operator was given, never a summary ({campaign}/02_scope/ plus {campaign}/state/scope.json). List the program's reward anchors / paid categories and test those anchors and their assets FIRST. In ARTEX tasks the reward-anchor goals carry the marker [URGENT] - find them (GET /api/tasks/<ID>/goals) and pursue them urgently before everything else.",
        "",
        "RULES (hard):",
        "- Disk-first: write every result under the per-run dir given below BEFORE anything else.",
        f"- NEVER delete or overwrite existing campaign data (state/, tests/<skill>/ old round dirs, vault). Only create/extend your own rot dir: {campaign}/state/tests/<skill>/rot/{slug(model)}/",
        f"- Model label for your rows: {model} (record it in every jsonl row as \"model\").",
        "- Keep the run bounded: read the SKILL.md, apply it to what already exists on disk (hosts, urls, js, apps, specs), write real rows with evidence paths. No invented hosts.",
        "- If a step needs a tool that is missing, record it as a row {status:\"blocked\", reason} and continue.",
        "",
        "SKILLS:",
    ]
    for s in skills:
        lines.append(f"- {os.path.join(REPO, 'skills', s, 'SKILL.md')} -> outputs {campaign}/state/tests/{s}/rot/{slug(model)}/")
    lines += [
        "",
        "OUTPUT per skill (under state/tests/<skill>/rot/<model>/ write report.md + report.json + results.jsonl + raw/; report.md min 400 chars):",
        f"  {campaign}/state/tests/<skill>/rot/{slug(model)}/report.md   (what was done, evidence, verdict, next_skill)",
        f"  {campaign}/state/tests/<skill>/rot/{slug(model)}/report.json",
        f"  {campaign}/state/tests/<skill>/rot/{slug(model)}/results.jsonl (one typed row per finding/lead: {{model, skill, url|host, class, status, evidence, next_skill}})",
        f"  {campaign}/state/tests/<skill>/rot/{slug(model)}/raw/ (every download/response saved)",
        "",
        "Landing (do it at the end):",
        f"- python3 {S}/skill_sync.py --target {target}",
        f"- python3 {S}/hub_feeder.py --target {target} --once",
        "",
        "Reply: per skill -> rows written, key leads (max 5), verdict, next_skill, errors.",
    ]
    return "\n".join(lines)


def done(target, base, skill, model):
    d, mp = paths(target, base)
    with matrix_lock(mp):
        m = load(mp)
        if not m:
            print("matrix missing"); return 2
        if skill not in m["skills"]:
            print(f"unknown skill: {skill}"); return 2
        if model not in m["models"]:
            print(f"unknown model: {model}"); return 2
        key = f"{skill}|{model}"
        if key not in (m.get("done") or []):
            m.setdefault("done", []).append(key)
            (m.get("failed") or {}).pop(key, None)  # a later success supersedes an earlier failure
            save(mp, m)
    print(f"done {key} ({len(m['done'])}/{m['total']})")
    return 0


def norm_key(v):
    v = re.sub(r"\s*\[[^\]]*\]", "", str(v or "")).strip().lower()
    v = re.sub(r"^[a-z]+://", "", v)
    v = v.split("#")[0]
    host, _, path = v.partition("/")
    host = host.split(":")[0]
    return f"{host}/{path.rstrip('/')}"


def ingest(target, base):
    """Dedupe every rotation result into one canonical lead file.

    Nothing is thrown away silently: kept rows carry models[]/evidence[]/skills[],
    dropped rows go to rot_duplicates.jsonl with their source, and existing leads are
    consulted so a new model never re-adds an old lead.
    """
    d, mp = paths(target, base)
    tests = os.path.join(d, "state", "tests")
    existing = set()
    lp = os.path.join(d, "state", "leads.jsonl")
    if os.path.isfile(lp):
        for ln in open(lp, encoding="utf-8", errors="replace"):
            try:
                r = json.loads(ln)
            except Exception:
                continue
            if r.get("kind") == "rot-lead":
                continue  # our own previous output; never treat it as pre-existing
            existing.add(norm_key(r.get("value")))
    canon, dups = {}, []
    carried = set()
    # carry forward what we already canonicalised (idempotent, never shrink)
    prev = os.path.join(d, "state", "rot_leads.jsonl")
    if os.path.isfile(prev):
        for ln in open(prev, encoding="utf-8", errors="replace"):
            try:
                c = json.loads(ln)
            except Exception:
                continue
            if c.get("key"):
                canon[c["key"]] = c
                carried.add(c["key"])
    src_rows = 0
    for skill in sorted(os.listdir(tests)) if os.path.isdir(tests) else []:
        rdir = os.path.join(tests, skill, "rot")
        if not os.path.isdir(rdir):
            continue
        for model_dir in sorted(os.listdir(rdir)):
            rp = os.path.join(rdir, model_dir, "results.jsonl")
            if not os.path.isfile(rp):
                continue
            for ln in open(rp, encoding="utf-8", errors="replace"):
                try:
                    r = json.loads(ln)
                except Exception:
                    continue
                src_rows += 1
                value = (r.get("url") or r.get("host") or r.get("value") or r.get("asset")
                         or r.get("target") or r.get("endpoint") or "")
                if not value and r.get("action"):
                    value = f"{skill}: {r.get('action')}"
                if not value and r.get("class"):
                    value = f"{skill}: class {r.get('class')}"
                if not value:
                    continue
                k = norm_key(value)
                model = r.get("model") or model_dir
                if k in existing:
                    dups.append({"key": k, "value": value, "model": model, "skill": skill,
                                 "reason": "already in leads.jsonl"})
                    continue
                c = canon.get(k)
                if c is None:
                    canon[k] = {"key": k, "value": str(value), "kind": r.get("kind") or "rot-lead",
                                "class": r.get("class") or "", "models": [model], "skills": [skill],
                                "status": r.get("status") or r.get("result") or "",
                                "next_skills": [r.get("next_skill")] if r.get("next_skill") else [],
                                "evidence": [r.get("evidence")] if r.get("evidence") else []}
                else:
                    is_carried = k in carried
                    for f, v in (("models", model), ("skills", skill),
                                 ("next_skills", r.get("next_skill")), ("evidence", r.get("evidence"))):
                        if v and v not in c[f]:
                            c[f].append(v)
                    if not is_carried:
                        dups.append({"key": k, "value": value, "model": model, "skill": skill,
                                     "reason": f"merged into {c['value'][:60]}"})
    out = os.path.join(d, "state", "rot_leads.jsonl")
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        for c in sorted(canon.values(), key=lambda x: -len(x["models"])):
            fh.write(json.dumps(c) + "\n")
    os.replace(tmp, out)
    dp = os.path.join(d, "state", "rot_duplicates.jsonl")
    with open(dp, "w", encoding="utf-8") as fh:
        for r in dups:
            fh.write(json.dumps(r) + "\n")
    with matrix_lock(mp):
        m = load(mp) or {}
        m["ingest"] = {"rows": src_rows, "unique": len(canon), "duplicates": len(dups),
                       "already_existing": sum(1 for x in dups if x["reason"].startswith("already")),
                       "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        m.setdefault("done", [])
        save(mp, m)
    print(f"ingest: {src_rows} rows -> {len(canon)} unique rot leads, {len(dups)} duplicates recorded "
          f"({m['ingest']['already_existing']} already existed) -> {out}")
    return 0


def audit(target, base):
    """Report duplicates in existing state files without deleting anything."""
    d, _ = paths(target, base)
    rows = []
    for name in ("leads.jsonl", "lead_categories.jsonl", "lead_directions.jsonl"):
        p = os.path.join(d, "state", name)
        if not os.path.isfile(p):
            continue
        seen, dup = {}, 0
        for ln in open(p, encoding="utf-8", errors="replace"):
            try:
                r = json.loads(ln)
            except Exception:
                continue
            k = r.get("id") or norm_key(r.get("value"))
            if k in seen:
                dup += 1
            else:
                seen[k] = 1
        rows.append((name, sum(seen.values()) + dup, len(seen), dup))
    print("file\trows\tunique\tduplicates")
    for r in rows:
        print("\t".join(str(x) for x in r))
    return 0


def requeue(target, base, skills, models=None):
    """Move pairs from done back to open (scope or rule change means re-run)."""
    d, mp = paths(target, base)
    with matrix_lock(mp):
        m = load(mp)
        if not m:
            print("matrix missing"); return 2
        models = models or m["models"]
        moved = []
        done = list(m.get("done") or [])
        for k in list(done):
            s, mo = k.split("|", 1)
            if s in skills and mo in models:
                done.remove(k); moved.append(k)
        m["done"] = done
        m.setdefault("requeued", []).extend(moved)
        save(mp, m)
    print(f"requeued {len(moved)} run(s): {', '.join(moved[:6])}{' ...' if len(moved) > 6 else ''}")
    return 0


def fail(target, base, skill, model, reason=""):
    d, mp = paths(target, base)
    with matrix_lock(mp):
        m = load(mp)
        if not m:
            print("matrix missing"); return 2
        key = f"{skill}|{model}"
        if key in (m.get("done") or []):
            print(f"{key} is already done; not marking failed"); return 2
        m.setdefault("failed", {})[key] = {"reason": reason, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        save(mp, m)
    print(f"failed {key} (not counted in rotation)")
    return 0


def status(target, base):
    d, mp = paths(target, base)
    m = load(mp)
    if not m:
        print("matrix missing"); return 2
    per_model = {}
    per_skill = {}
    for k in m.get("done", []):
        s, mo = k.split("|", 1)
        per_model[mo] = per_model.get(mo, 0) + 1
        per_skill[s] = per_skill.get(s, 0) + 1
    failed = m.get("failed") or {}
    print(f"{len(m['done'])}/{m['total']} runs" + (f" ({len(failed)} failed, not counted)" if failed else ""))
    print(f"slots: {MAX_PARALLEL} parallel")
    print("per model:", {k: f"{v}/{len(m['skills'])}" for k, v in sorted(per_model.items())})
    print("per skill complete:", sum(1 for v in per_skill.values() if v >= len(m["models"])), f"of {len(m['skills'])}")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.join(HOME, "recon"))
    ap.add_argument("cmd", choices=["init", "next", "done", "fail", "status", "ingest", "audit", "requeue"])
    ap.add_argument("--skill", default="")
    ap.add_argument("--model", default="")
    ap.add_argument("--size", type=int, default=MAX_PARALLEL)
    ap.add_argument("--reason", default="")
    ap.add_argument("--retry-unavailable", action="store_true")
    a = ap.parse_args()
    if a.cmd == "init":
        return init(a.target, a.base)
    if a.cmd == "next":
        return next_wave(a.target, a.base, a.size, a.retry_unavailable)
    if a.cmd == "audit":
        return audit(a.target, a.base)
    if a.cmd == "ingest":
        return ingest(a.target, a.base)
    if a.cmd == "requeue":
        return requeue(a.target, a.base, [x for x in (a.skill or "").split(",") if x],
                       [x for x in (a.model or "").split(",") if x] or None)
    if a.cmd == "fail":
        return fail(a.target, a.base, a.skill, a.model, a.reason)
    if a.cmd == "done":
        return done(a.target, a.base, a.skill, a.model)
    return status(a.target, a.base)


if __name__ == "__main__":
    sys.exit(main())

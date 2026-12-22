#!/usr/bin/env python3
"""obsidian_sync.py - mirror campaign state into an Obsidian work hub.

The machine state in ~/recon/<target>/ stays authoritative. This writes the
human-readable, interconnected mirror: a Work Hub map of content, one note per
target, finding, identity, chain, evidence index, part and skill, with wikilinks
and a graph configuration so the vault renders as a connected graph.

Usage:
  python3 scripts/obsidian_sync.py --target acme
  python3 scripts/obsidian_sync.py --target acme --vault ~/recon/acme/acme_obsidian_vault --base ~/recon

The vault must belong to this project alone. It is never written into another
project's vault, a parent personal vault, or a shared engine vault. See
scripts/check_vault_isolation.py.
"""
import argparse
import glob
import hashlib
import json
import os
import sys
import re
from datetime import date, datetime, timezone

PART_TITLES = {
    "recon": "01 - Recon",
    "test": "02 - Test",
    "escalation": "03 - Escalation",
    "verification": "04 - Verification",
    "report": "05 - Report",
    "triager-audit": "06 - Triager Audit",
    "notes": "07 - Notes",
}



SHARED_VAULTS = ("Documents/Obsidian/Main", ".aiyzen/aiyzen-vault")


def vault_isolation_problem(vault, target, allow_shared=False):
    """One project, one vault. Returns a reason string, or None when isolated."""
    if allow_shared:
        return None
    v = os.path.abspath(os.path.expanduser(vault))
    parent = os.path.dirname(v)
    while parent and parent != "/":
        if os.path.isdir(os.path.join(parent, ".obsidian")):
            return f"{v} is nested inside another vault ({parent}); create a sibling vault"
        parent = os.path.dirname(parent)
    home = os.path.expanduser("~")
    for rel in SHARED_VAULTS:
        shared = os.path.abspath(os.path.join(home, rel))
        if v == shared or v.startswith(shared + os.sep):
            return f"{v} is a shared archive/engine vault; a live target belongs in its own vault"
    tdir = os.path.join(v, "Targets")
    if os.path.isdir(tdir):
        others = sorted(x for x in os.listdir(tdir)
                        if os.path.isdir(os.path.join(tdir, x)) and x != target)
        if others:
            return f"{v} already holds another target ({', '.join(others)}); one project, one vault"
    name = os.path.basename(v.rstrip(os.sep))
    if name and not name.endswith("_obsidian_vault"):
        return f"{v} does not follow <directory_name>_obsidian_vault; rename it before use"
    return None


def read_json(path):
    if os.path.exists(path):
        try:
            return json.load(open(path, encoding="utf-8"))
        except json.JSONDecodeError:
            return {}
    return {}


def read_jsonl(path):
    rows = []
    if os.path.exists(path):
        for line in open(path, encoding="utf-8", errors="replace"):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return rows


def read_lines(path):
    if not os.path.exists(path):
        return []
    return [line.rstrip("\n") for line in open(path, encoding="utf-8", errors="replace") if line.strip()]


def slug(s, limit=48):
    s = re.sub(r"[^A-Za-z0-9._ -]+", "", str(s or "")).strip()
    s = re.sub(r"\s+", " ", s)
    return s[:limit].strip() or "note"


def extract_section(md, title):
    pattern = re.compile(rf"^#+\s+{re.escape(title)}\s*$(.*?)(?=^#+\s|\Z)", re.M | re.S | re.I)
    match = pattern.search(md)
    return match.group(1).strip() if match else ""


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # skip identical rewrites: a full sync touches ~19k asset notes and every
    # mtime change makes rsync copy them and SilverBullet rescan the whole
    # space for minutes (pinned CPU / fan noise)
    try:
        with open(path, encoding="utf-8") as fh:
            if fh.read() == text:
                return
    except OSError:
        pass
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def vault_display_name(target):
    parts = [w for w in re.split(r"[-_\s]+", str(target).lower()) if w and not w.isdigit()]
    return "-".join(parts) or str(target)


def target_link(target):
    return f"[[Targets/{target}/Overview|{target}]]"


def write_overview(vault, target, state, d, hosts, findings, identities, reports=None, analysis=None):
    tdir = os.path.join(vault, "Targets", target)
    lines = [
        "---",
        f"target: {target}",
        f"type: target",
        f"phase: {state.get('phase', 'unknown')}",
        f"round: {state.get('round', 0)}",
        f"updated: {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        "tags: [target, hub]",
        f"aliases: [\"{target} overview\"]",
        "---",
        "",
        f"# {target}",
        "",
        f"Back to [[Work Hub]]. Part map: [[Parts/00 - Parts|Parts]].",
        "",
        f"Status: {state.get('phase', 'unknown')}, round {state.get('round', 0)}.",
        "",
        "## Findings",
        "",
    ]
    if findings:
        for f in findings:
            lines.append(f"- {finding_link(target, f)} {f.get('severity','?')} {f.get('class','?')}")
    else:
        lines.append("No findings recorded yet.")
    lines += ["", "## Identities", ""]
    if identities:
        for e in identities[:80]:
            lines.append(f"- [[Targets/{target}/Identities/{slug(e)}|{e}]]")
    else:
        lines.append("No identities recorded yet.")
    assets_idx = os.path.join(vault, "Targets", target, "Assets", "Assets Index.md")
    lines += ["", "## Assets", ""]
    lines.append("[[Targets/%s/Assets/Assets Index|Assets Index]]" % target
                 if os.path.exists(assets_idx) else "Run asset_graph.py then obsidian_sync to populate.")
    if reports:
        lines += ["", "## Reports", ""]
        for r in reports:
            lines.append(f"- [[Targets/{target}/Reports/{slug(r)}|{r}]]")
    if analysis:
        lines += ["", "## Analysis", ""]
        for a in analysis:
            lines.append(f"- [[Targets/{target}/Analysis/{slug(a[:-3])}|{a}]]")
    ks = os.path.join(vault, "Targets", target, "Kill Shots.md")
    lines += ["", "## Kill shots", ""]
    lines.append(f"[[Targets/{target}/Kill Shots|Kill Shots]]" if os.path.exists(ks) else "Run `aiyzen killshot` to generate.")
    lines += ["", "## Sessions", ""]
    sess = sorted(glob.glob(os.path.join(tdir, "Sessions", "*.md")))
    if sess:
        for p in sess[-30:]:
            n = os.path.splitext(os.path.basename(p))[0]
            lines.append(f"- [[Targets/{target}/Sessions/{n}|{n}]]")
    else:
        lines.append("No sessions yet.")
    lines += ["", "## Evidence", ""]
    ev = os.path.join(tdir, "Evidence", "Evidence Index.md")
    lines.append("[[Targets/%s/Evidence/Evidence Index|Evidence Index]]" % target if os.path.exists(ev) else "No evidence index yet.")
    lines += ["", "## Knowledge (brain)", ""]
    for label, rel, link in [("Brain", "Brain/Brain Index", "Brain/Brain Index"),
                             ("Direction log", "Direction", f"Targets/{target}/Direction"),
                             ("Leads Categories", "Leads Categories", f"Targets/{target}/Leads Categories"),
                             ("Leads Hub", "Leads Hub", f"Targets/{target}/Leads Hub")]:
        base = os.path.join(vault, rel + ".md") if rel.startswith("Brain/") else os.path.join(tdir, rel + ".md")
        if os.path.exists(base):
            lines.append(f"- [[{link}|{label}]]")
    lines += ["", "## Links", ""]
    report = ""
    for root, _dirs, files in os.walk(d):
        for fn in files:
            if re.search(r"_p[1-5]\.md$", fn):
                report = os.path.join(root, fn)
                break
        if report:
            break
    # legacy fallback: old bundles used REPORT.md; new bundles use <slug>_p<sev>.md
    if not report and os.path.exists(os.path.join(d, "REPORT.md")):  # legacy
        report = os.path.join(d, "REPORT.md")  # legacy
    if report:
        lines.append(f"- Report source: `{report}`")
    lines += [f"- Machine state: `{d}`", "", "## Latest audit", ""]
    audit_files = sorted(
        [f for f in os.listdir(os.path.join(d, "audit")) if f.startswith("round-") and f.endswith(".md")],
        key=lambda x: int(re.search(r"round-(\d+)", x).group(1)) if re.search(r"round-(\d+)", x) else 0,
    ) if os.path.isdir(os.path.join(d, "audit")) else []
    latest = ""
    if audit_files:
        latest = extract_section(open(os.path.join(d, "audit", audit_files[-1]), encoding="utf-8", errors="replace").read(), "Coverage")
    lines.append(latest or "No audit yet.")
    write(os.path.join(tdir, "Overview.md"), "\n".join(lines) + "\n")


def finding_link(target, f):
    fid = f.get("fid") or f.get("id") or "F-?"
    title = f.get("title") or f.get("class") or "finding"
    name = os.path.basename(f["_path"])[:-3] if f.get("_path") else f"{slug(fid)}-{slug(title, 40).replace(' ', '-')}"
    return f"[[Targets/{target}/Findings/{name}|{fid} {title}]]"


def write_findings(vault, target, d, findings):
    values = {r.get("id"): r for r in read_jsonl(os.path.join(d, "state", "values.jsonl"))}
    thinking = read_jsonl(os.path.join(d, "state", "thinking.jsonl"))
    scope = read_json(os.path.join(d, "state", "scope.json"))
    bar = (scope.get("impact_contract") or {}).get("min_value", 15)
    lens_by_id = {}
    for row in thinking:
        lens_by_id.setdefault(row.get("id"), {}).setdefault(row.get("lens", "?"), []).append(row)
    for f in findings:
        fid = f.get("fid") or f.get("id") or "F-?"
        title = f.get("title") or f.get("class") or "finding"
        path = f.get("_path") or os.path.join(vault, "Targets", target, "Findings", f"{slug(fid)}-{slug(title, 40).replace(' ', '-')}.md")
        ev = f.get("evidence") or ""
        val = values.get(fid, {})
        value = val.get("value")
        reportable = val.get("reportable")
        got = set(lens_by_id.get(fid, {}).keys())
        pending = [l for l in ("iterate", "escalate", "chain") if l not in got]
        weak = value is not None and value < bar
        gap = weak and bool(pending)
        tags = [f"finding", f"severity/{str(f.get('severity', 'unknown')).lower()}", "type/finding"]
        if value is not None:
            tags.append("value/strong" if reportable else "value/weak")
        if gap:
            tags.append("think/gap")
        body = [
            "---",
            f"target: {target}",
            "type: finding",
            f"id: {fid}",
            f"severity: {f.get('severity','unknown')}",
            f"class: {f.get('class','unknown')}",
            f"status: {f.get('status','unknown')}",
            f"engine_id: {fid}",
            f"source: \"{f.get('source') or f.get('artifact') or ''}\"",
            f"evidence: \"{f.get('evidence') or ''}\"",
            f"root_cause: \"{f.get('root_cause') or ''}\"",
            f"chain: \"{f.get('chain') or ''}\"",
            f"value: {value if value is not None else 'unscored'}",
            f"reportable: {reportable if reportable is not None else 'unknown'}",
            f"tags: [{', '.join(tags)}]",
            f"aliases: [\"{fid}\"]",
            "---",
            "",
            f"# {fid} {title}",
            "",
            f"Target: {target_link(target)}",
            "",
            "## Summary",
            "",
            f.get("summary") or f.get("description") or "No summary recorded.",
            "",
            "## Value",
            "",
            f"- value: **{value}** (bar {bar})  reportable: **{reportable}**",
            f"- class: {val.get('class', f.get('class','?'))}",
            "",
            "## Thinking (weak-to-strong)",
            "",
            f"- lenses done: {sorted(got) or 'none'}",
            f"- lenses pending: {pending or 'none (thought out)'}",
        ]
        for lens, rows in (lens_by_id.get(fid) or {}).items():
            for r in rows:
                body.append(f"- {lens}: {r.get('hypothesis','')} -> `{r.get('test','')}` => {r.get('result','')}")
        body += [
            "",
            "## Endpoint",
            "",
            f"- `{f.get('endpoint','not recorded')}`",
            "",
            "## Impact",
            "",
            f.get("impact") or "No impact recorded.",
            "",
            "## Source",
            "",
            f"- artifact: `{f.get('source') or f.get('artifact') or 'not recorded'}`",
            f"- engine id: `{fid}`",
            "",
            "## Evidence",
            "",
            f"- capture: `{ev}`" if ev else "- none recorded",
            (f"- index: [[Targets/{target}/Evidence/Evidence Index|Evidence Index]]"
             if os.path.exists(os.path.join(vault, "Targets", target, "Evidence", "Evidence Index.md"))
             else "- index: not created yet"),
            "",
            "## Links",
            "",
            f"- [[Targets/{target}/Thinking|Thinking]]",
            "- [[Parts/04 - Verification|Verification]]",
            "- [[Parts/05 - Report|Report]]",
        ]
        write(path, "\n".join(body) + "\n")


def write_thinking(vault, target, d, findings):
    """Per-target thinking note: every weak finding and its iterate/escalate/chain gap."""
    values = {r.get("id"): r for r in read_jsonl(os.path.join(d, "state", "values.jsonl"))}
    thinking = read_jsonl(os.path.join(d, "state", "thinking.jsonl"))
    scope = read_json(os.path.join(d, "state", "scope.json"))
    bar = (scope.get("impact_contract") or {}).get("min_value", 15)
    lens_by_id = {}
    for row in thinking:
        lens_by_id.setdefault(row.get("id"), {}).setdefault(row.get("lens", "?"), []).append(row)
    weak = []
    for f in findings:
        fid = f.get("fid") or f.get("id") or "F-?"
        value = values.get(fid, {}).get("value")
        if value is None or value >= bar:
            continue
        got = set(lens_by_id.get(fid, {}).keys())
        pending = [l for l in ("iterate", "escalate", "chain") if l not in got]
        weak.append((f, value, got, pending))
    lines = ["---", f"target: {target}", "type: thinking", f"tags: [thinking, moc, {'think/gap' if any(p for _, _, _, p in weak) else 'think/clear'}]", "---", "",
             f"# Thinking: {target}", "",
             f"Target: {target_link(target)}",
             "",
             f"One place to understand the weak nodes. Value bar: **{bar}**. A weak finding below the bar is made strong by thinking: "
             "**iterate** variants, **escalate** the capability or impact class, **chain** it with another finding. "
             "A finding is thought out only when every lens has a test.", ""]
    if not weak:
        lines.append("No weak findings below the bar. Every recorded finding is strong, or none recorded yet.")
    for f, value, got, pending in weak:
        fid = f.get("fid") or f.get("id") or "F-?"
        lines.append(f"## {finding_link(target, f)} - value {value}")
        lines.append("")
        lines.append(f"- class: {f.get('class')} | severity: {f.get('severity')} | status: {f.get('status')}")
        lines.append(f"- lenses done: {sorted(got) or 'none'}")
        lines.append(f"- lenses pending: {pending or 'none (thought out)'}")
        for lens, rows in (lens_by_id.get(fid) or {}).items():
            for r in rows:
                lines.append(f"  - {lens}: {r.get('hypothesis','')} -> `{r.get('test','')}` => {r.get('result','')}")
        lines.append("")
    write(os.path.join(vault, "Targets", target, "Thinking.md"), "\n".join(lines) + "\n")


def write_identities(vault, target, d):
    ident = []
    for name in ("identities.txt", "emails_captured_during_research.txt"):
        p = os.path.join(d, name)
        if os.path.exists(p):
            for line in read_lines(p):
                if "@" in line and not line.startswith("#"):
                    ident.append(line.split()[0].strip().lower())
    p = os.path.join(d, "state", "identities.tsv")
    if os.path.exists(p):
        for line in read_lines(p):
            for tok in line.split():
                if "@" in tok:
                    ident.append(tok.strip().lower())
                    break
    seen = []
    for e in ident:
        if e not in seen:
            seen.append(e)
    for e in seen:
        path = os.path.join(vault, "Targets", target, "Identities", slug(e) + ".md")
        body = [
            "---",
            f"target: {target}",
            "type: identity",
            f"email: {e}",
            "tags: [identity, email]",
            "---",
            "",
            f"# {e}",
            "",
            f"Target: {target_link(target)}",
            "",
            "Claimed or observed identity. Record access, role and ticket counts here.",
        ]
        write(path, "\n".join(body) + "\n")
    return seen


def write_assets(vault, target, d, findings):
    """Mirror the asset graph into vault nodes so the hub can guide over the
    surface: host/service/endpoint/tech/auth-surface/data-class/app/api/cloud.
    Each asset note links its target and any findings anchored on it, so
    asset -> finding -> chain -> kill is a real walk, not prose."""
    g = read_json(os.path.join(d, "state", "asset_graph.json"))
    nodes = g.get("nodes") or []
    anchors = g.get("anchors") or []
    if not nodes:
        return []
    vtype = {"root_domain": "asset", "subdomain": "host", "service": "service",
             "endpoint": "endpoint", "tech": "tech", "auth_surface": "auth-surface",
             "data_class": "data-class", "app": "app", "api": "api", "cloud": "cloud"}
    # finding id -> wikilink
    flink = {f.get("id"): finding_link(target, f) for f in findings}
    anchor_by_node = {}
    for a in anchors:
        anchor_by_node.setdefault(a.get("node"), []).append(a.get("finding"))
    CAP = 25000
    order = {"host": 0, "app": 1, "api": 2, "auth-surface": 3, "service": 4,
             "tech": 5, "endpoint": 6, "data-class": 7, "asset": 8, "cloud": 9}
    nodes = sorted(nodes, key=lambda n: (0 if anchor_by_node.get(n.get("id")) else 1,
                                         order.get(vtype.get(n.get("type"), ""), 9)))
    out = []
    seen_names = set()
    for n in nodes:
        if len(out) >= CAP and not anchor_by_node.get(n.get("id")):
            continue
        vt = vtype.get(n.get("type"))
        if not vt:
            continue
        nid = n.get("id", "")
        value = n.get("value", "")
        fname = f"{vt}-{slug(value)}"
        md_name = fname + ".md"
        if md_name in seen_names:
            # slug() truncates long values, so sibling nodes can collide and
            # overwrite each other on every sync; disambiguate with a stable
            # id hash instead of churning the same file twice per run
            fname = f"{fname}-{hashlib.sha1(str(nid).encode('utf-8')).hexdigest()[:8]}"
            md_name = fname + ".md"
        olinks = [f"- {finding_link(target, {'id': fid})}" for fid in anchor_by_node.get(nid, []) if fid]
        body = [
            "---",
            f"target: {target}",
            f"type: {vt}",
            f"asset_id: {nid}",
            f"value: \"{value}\"",
            f"tags: [asset, type/{vt}]",
            "---",
            "",
            f"# {vt}: {value}",
            "",
            f"Target: {target_link(target)}",
            f"Asset index: [[Targets/{target}/Assets/Assets Index|Assets Index]]",
            "",
            "## Findings anchored here",
            "",
            "\n".join(olinks) if olinks else "No finding anchored yet.",
        ]
        write(os.path.join(vault, "Targets", target, "Assets", md_name), "\n".join(body) + "\n")
        seen_names.add(md_name)
        out.append((vt, value, fname))
    # prune stale asset notes (regenerable mirror)
    adir = os.path.join(vault, "Targets", target, "Assets")
    if os.path.isdir(adir):
        for fn in os.listdir(adir):
            if fn.endswith(".md") and fn not in seen_names and fn != "Assets Index.md":
                try:
                    os.remove(os.path.join(adir, fn))
                except OSError:
                    pass
    # assets index
    idx = ["---", f"target: {target}", "type: index", "tags: [asset, index, moc]", "---", "",
           f"# {target} assets", "",
           f"Target: {target_link(target)}", "",
           "One line per asset node (host, service, endpoint, tech, auth-surface, data-class).",
           ""]
    for vt, value, fname in sorted(out):
        idx.append(f"- [[Targets/{target}/Assets/{fname}|{vt}: {value}]]")
    write(os.path.join(vault, "Targets", target, "Assets", "Assets Index.md"), "\n".join(idx) + "\n")
    return out


def _verdict_line(md):
    for pat in (r"(?im)^\**verdict\**\s*[:=]\s*(.+)$",
                r"(?im)^.*\bP1\s*(?:YES|NO)\b.*$",
                r"(?im)^.*\bVERDICT\b.*$",
                r"(?im)^.*\b(POSITIVE|NEGATIVE|BLOCKED)\b.*$"):
        m = re.search(pat, md)
        if m:
            return re.sub(r"\s+", " ", m.group(0)).strip()[:240]
    return ""


def _report_headline(md):
    for ln in md.splitlines()[:40]:
        s = ln.strip().strip("#").strip()
        if s and not s.startswith("|") and not s.startswith("```") and len(s) > 12:
            return re.sub(r"\s+", " ", s)[:240]
    return ""


def write_tests(vault, target, d):
    """Mirror every subagent test report (state/tests/**/report.md) into the vault
    as a note under Targets/<target>/Tests/ plus an index. Without this the
    subagent verdicts stay disk-only and never reach the brain."""
    tdir = os.path.join(d, "state", "tests")
    if not os.path.isdir(tdir):
        return 0
    out = os.path.join(vault, "Targets", target, "Tests")
    rows = []
    n = 0
    for root, dirs, files in os.walk(tdir):
        dirs[:] = sorted(x for x in dirs if x != "raw" and not x.startswith("."))
        if "report.md" not in files:  # state/tests/<name>/report.md
            continue
        rel = os.path.relpath(root, tdir).replace(os.sep, "/")
        rp = os.path.join(root, "report.md")  # state/tests/ report
        try:
            md = open(rp, encoding="utf-8", errors="replace").read()
            mt = os.path.getmtime(rp)
        except OSError:
            continue
        verdict = _verdict_line(md)
        headline = _report_headline(md)
        name = slug(rel.replace("/", " "))[:80] or "test"
        note = os.path.join(out, name + ".md")
        con = ["---", f"target: {target}", "type: test", f"worker: {rel}", "tags: [test, subagent, verdict]",
               f"verdict: {verdict.replace(':', ' ') if verdict else 'see report'}", "---", "",
               f"# {rel}", "",
               f"Target: {target_link(target)} | [[Targets/{target}/Tests/Tests Index|Tests Index]]", "",
               (f"**Verdict:** {verdict}" if verdict else ""),
               ("**Headline:** " + headline if headline else ""), "",
               f"Evidence on disk: `state/tests/{rel}/report.md` (+ `report.json`, `results.jsonl`, `raw/`).", "",
               "## Report excerpt", "", "```", md[:1500].rstrip(), "```", ""]
        write(note, "\n".join(x for x in con if x is not None))
        n += 1
        try:
            import datetime as _dt
            ts = _dt.datetime.fromtimestamp(mt).strftime("%Y-%m-%d")
        except Exception:
            ts = ""
        rows.append((rel, ts, verdict or headline, name))
    rows.sort()
    idx = ["---", f"target: {target}", "type: test-index", "tags: [test, subagent]", "---", "",
           f"# Tests index", "", f"Target: {target_link(target)}", "",
           "| Test | Date | Verdict / headline |", "|---|---|---|"]
    for rel, ts, v, name in rows:
        idx.append(f"| [[Targets/{target}/Tests/{name}\\|{rel}]] | {ts} | {v[:150]} |")
    write(os.path.join(out, "Tests Index.md"), "\n".join(idx) + "\n")
    return n


def write_evidence_index(vault, target, d):
    ev = os.path.join(d, "evidence")
    if not os.path.isdir(ev):
        return
    def count(sub):
        p = os.path.join(ev, sub)
        return len(os.listdir(p)) if os.path.isdir(p) else 0
    lines = [
        "---",
        f"target: {target}",
        "type: evidence",
        "tags: [evidence, artifacts]",
        "---",
        "",
        f"# {target} evidence index",
        "",
        f"Target: {target_link(target)}",
        "",
        "| Folder | Files |",
        "|---|---|",
        f"| Screenshots | {count('screenshots')} |",
        f"| Attachments | {count('attachments')} |",
        f"| Tickets | {count('tickets')} |",
        f"| TOTP | {count('TOTP')} |",
        "",
        f"Root: `{ev}`",
    ]
    write(os.path.join(vault, "Targets", target, "Evidence", "Evidence Index.md"), "\n".join(lines) + "\n")


def read_skill_frontmatter(path):
    t = open(path, encoding="utf-8", errors="replace").read()
    m = re.match(r"^---\n(.*?)\n---\n", t, re.S)
    if not m:
        return None
    fm = m.group(1)
    name = re.search(r"^name:\s*(.+)$", fm, re.M)
    part = re.search(r"^part:\s*(.+)$", fm, re.M)
    desc = re.search(r"^description:\s*\"?(.+?)\"?\s*$", fm, re.M)
    if not name:
        return None
    return {
        "name": name.group(1).strip(),
        "part": part.group(1).strip() if part else "test",
        "desc": desc.group(1).strip() if desc else "",
    }


def write_reports(vault, target, d):
    reports = os.path.join(d, "10_reports")
    if not os.path.isdir(reports):
        import glob
        alt = [p for p in glob.glob(os.path.join(d, "*_reports")) + glob.glob(os.path.join(d, "reports"))
               if os.path.isdir(p) and os.path.basename(p) != "10_reports"]
        for p in alt:
            print(f"warning: reports root is {p}; it must be {os.path.join(d, '10_reports')} "
                  "(run directory-organizer)", file=sys.stderr)
        return []
    items = []
    # real finding ids of this target (never a synthetic F-<n> guess only)
    _ids = set()
    for _f in read_jsonl(os.path.join(d, "state", "findings.jsonl")):
        for _k in ("fid", "id"):
            if _f.get(_k):
                _ids.add(str(_f[_k]))
    _fdir = os.path.join(vault, "Targets", target, "Findings")
    _idmap = {}
    if os.path.isdir(_fdir):
        for _fn in os.listdir(_fdir):
            _stem = os.path.splitext(_fn)[0]
            _sid = _stem.split("-")[0]
            _ids.add(_sid)
            _idmap.setdefault(_sid, _stem)
    for name in sorted(os.listdir(reports)):
        p = os.path.join(reports, name)
        if not os.path.isdir(p):
            continue
        if not any(fs for _r, _d, fs in os.walk(p)):
            continue  # empty report folder: not a report yet
        items.append(name)
        # a report is a leaf: it must name the findings it covers, never replace them
        _corpus = name + " " + " ".join(os.listdir(p) if os.path.isdir(p) else [])
        covered = sorted({fid for fid in _ids if fid and fid in _corpus}) or \
            sorted(set(re.findall(r"\b(F-\d+)\b", _corpus)))
        body = [
            "---",
            f"target: {target}",
            "type: report",
            f"report: {name}",
            f"findings: [{', '.join(covered)}]",
            "tags: [report, filing]",
            "---",
            "",
            f"# {name}",
            "",
            "Findings covered: " + (", ".join(f"- [[{_idmap.get(x, x)}]]" for x in covered) if covered else "NONE RECORDED (this is a graph gap)"),
            "",
            f"Target: {target_link(target)}",
            "",
            f"Folder: `{p}`",
            "",
            "Links: [[Parts/05 - Report|Report part]].",
        ]
        write(os.path.join(vault, "Targets", target, "Reports", slug(name) + ".md"), "\n".join(body) + "\n")
    return items


def write_analysis(vault, target, d):
    an = os.path.join(d, "20_analysis")
    if not os.path.isdir(an):
        return []
    items = []
    for name in sorted(os.listdir(an)):
        if not name.endswith(".md"):
            continue
        items.append(name)
        body = [
            "---",
            f"target: {target}",
            "type: analysis",
            f"file: {name}",
            "tags: [analysis]",
            "---",
            "",
            f"# {name}",
            "",
            f"Target: {target_link(target)}",
            "",
            f"File: `{os.path.join(an, name)}`",
        ]
        write(os.path.join(vault, "Targets", target, "Analysis", slug(name[:-3]) + ".md"), "\n".join(body) + "\n")
    return items


def write_vault_setup(vault):
    body = """---
type: setup
tags: [setup, troubleshooting]
---

# Vault Setup

This note is regenerated every sync so the vault and MCP setup is never lost.

## Location

The shared engine vault is `~/.aiyzen/aiyzen-vault`. Per-project vaults live inside their own directory and are named `<directory_name>_obsidian_vault` (for example `~/rapyd/rapyd_obsidian_vault`). Keep the vault on a native, writable path.

## MCP

`obsidian-mcp` must run as `serve --vault id=path`, one pair per vault, maximum ten. A bare `obsidian-mcp` command exposes no tools.

## Required

Every vault needs a `.obsidian` directory. The installer and sync create it.

## Verify

```bash
obsidian-mcp doctor --vault main=$HOME/.aiyzen/aiyzen-vault
```

## Failures and fixes

| Symptom | Cause | Fix |
|---|---|---|
| no obsidian tools | command lacks serve --vault | write the full command, restart OpenCode |
| VAULT_NOT_INITIALIZED | no .obsidian directory | create .obsidian, or open once in Obsidian |
| vault in Windows Documents | old default path | use the engine vault path |
| edits not persisting | vault on a read-only or synced mount | move the vault to a native writable path |

Full page: `docs/OBSIDIAN.md` in the AIYZEN repo.
"""
    write(os.path.join(vault, "Vault Setup.md"), body)

def write_parts_and_skills(vault, skills_dir):
    if not os.path.isdir(skills_dir):
        return
    by_part = {}
    for path in sorted(glob.glob(os.path.join(skills_dir, "*", "SKILL.md"))):
        info = read_skill_frontmatter(path)
        if not info:
            continue
        by_part.setdefault(info["part"], []).append(info)
        sk = [
            "---",
            "type: skill",
            f"skill: {info['name']}",
            f"part: {info['part']}",
            "tags: [skill, part/%s]" % info["part"],
            "---",
            "",
            f"# {info['name']}",
            "",
            f"Part: [[Parts/{PART_TITLES.get(info['part'], info['part'])}]]",
            "",
            info["desc"] or "No description.",
        ]
        write(os.path.join(vault, "Skills", info["name"] + ".md"), "\n".join(sk) + "\n")
    parts = [
        "---", "type: part-index", "tags: [part, hub]", "---", "",
        "# Parts", "", "Back to [[Work Hub]].", "",
    ]
    for p in sorted(by_part):
        parts.append(f"- [[Parts/{PART_TITLES.get(p,p)}]] ({len(by_part[p])})")
    write(os.path.join(vault, "Parts", "00 - Parts.md"), "\n".join(parts) + "\n")
    for p, items in by_part.items():
        lines = [
            "---", f"type: part", f"part: {p}", f"tags: [part, part/{p}]", "---", "",
            f"# {PART_TITLES.get(p,p)}", "",
            "Back to [[Parts/00 - Parts|Parts]] and [[Work Hub]].", "",
            "| Skill | Purpose |", "|---|---|",
        ]
        for it in sorted(items, key=lambda x: x["name"]):
            lines.append(f"| [[Skills/{it['name']}]] | {it['desc'][:110]} |")
        write(os.path.join(vault, "Parts", PART_TITLES.get(p, p) + ".md"), "\n".join(lines) + "\n")


def write_hub(vault, targets):
    lines = [
        "---", "type: hub", "tags: [hub, moc]", "aliases: [\"Home\", \"Index\"]", "---", "",
        "# Work Hub", "",
        "One map of content for the whole engagement. Everything links from here.",
        "",
        "[[Vault Setup]] covers vault location, MCP and troubleshooting.", "",
        "## Parts",
        "",
        "[[Parts/00 - Parts|Parts]] and the seven lifecycle parts:",
        "",
    ]
    for p in PART_TITLES:
        lines.append(f"- [[Parts/{PART_TITLES[p]}]]")
    lines += ["", "## Targets", ""]
    if targets:
        for t in sorted(targets):
            lines.append(f"- {target_link(t)}")
    else:
        lines.append("- none yet")
    lines += ["", "## How to use", "",
              "1. Open a target note, then a finding note.",
              "2. Follow links to verification and report.",
              "3. The graph groups colors by folder and value: targets blue, findings red, strong findings green (value/strong), weak findings amber (value/weak), thinking gaps red (think/gap), identities orange, sessions green, evidence teal, skills grey, parts purple, thinking purple.",
              "", "## Graph", "",
              "Open Graph View (Ctrl/Cmd + G). Use the groups in `.obsidian/graph.json`.",
              "", "## Recovery", "",
              "If the chat is gone, read this hub, the target overview and the latest session note, then continue from `~/recon/<target>/`."]
    write(os.path.join(vault, "Work Hub.md"), "\n".join(lines) + "\n")


def write_graph_config(vault):
    graph = {
        "collapse-filter": False,
        "search": "",
        "showTags": True,
        "showAttachments": True,
        "hideUnresolved": True,
        "showOrphans": True,
        "collapse-color-groups": False,
        "colorGroups": [
            {"query": "path:\"Work Hub\"", "color": {"a": 1, "rgb": 0xD4AC0D}},
            {"query": "path:\"Parts\"", "color": {"a": 1, "rgb": 0x8E44AD}},
            {"query": "path:\"Skills\"", "color": {"a": 1, "rgb": 0x7F8C8D}},
            {"query": "path:\"Targets\" AND path:\"Findings\"", "color": {"a": 1, "rgb": 0xB03A2E}},
            {"query": "tag:#think/gap", "color": {"a": 1, "rgb": 0xE74C3C}},
            {"query": "tag:#value/strong", "color": {"a": 1, "rgb": 0x27AE60}},
            {"query": "tag:#value/weak", "color": {"a": 1, "rgb": 0xF1C40F}},
            {"query": "path:\"Thinking\"", "color": {"a": 1, "rgb": 0x9B59B6}},
            {"query": "path:\"Targets\" AND path:\"Identities\"", "color": {"a": 1, "rgb": 0xCA6F1E}},
            {"query": "path:\"Targets\" AND path:\"Sessions\"", "color": {"a": 1, "rgb": 0x1E8449}},
            {"query": "path:\"Targets\" AND path:\"Evidence\"", "color": {"a": 1, "rgb": 0x16A085}},
            {"query": "path:\"Targets\"", "color": {"a": 1, "rgb": 0x2E6DA4}},
        ],
        "collapse-display": False,
        "showArrow": True,
        "textFadeMultiplier": 0,
        "nodeSizeMultiplier": 1.2,
        "lineSizeMultiplier": 1.1,
        "collapse-forces": False,
        "centerStrength": 0.5,
        "repelStrength": 10,
        "linkStrength": 1,
        "linkDistance": 220,
        "scale": 1.1,
        "close": False,
    }
    write(os.path.join(vault, ".obsidian", "graph.json"), json.dumps(graph, indent=2) + "\n")


def main():
    ap = argparse.ArgumentParser(description="mirror campaign state to an Obsidian work hub")
    ap.add_argument("--target", required=True)
    ap.add_argument("--vault", default="")
    ap.add_argument("--base", default="~/recon")
    ap.add_argument("--date")
    ap.add_argument("--skills-dir", default="")
    ap.add_argument("--vault-name", default="")
    ap.add_argument("--allow-shared", action="store_true", help="engine-meta vault only; never for a live target")
    args = ap.parse_args()

    d = os.path.join(os.path.expanduser(args.base), args.target)
    if not os.path.isdir(d):
        raise SystemExit(f"target dir not found: {d}")
    if args.vault:
        vault = os.path.expanduser(args.vault)
    else:
        tgt = args.vault_name or os.path.basename(os.path.normpath(d))
        _real = os.path.realpath(d); _proj = os.path.dirname(_real)
        _canon = os.path.join(_proj, "03_vaults", tgt + "_obsidian_vault")
        vault = _canon if os.path.isdir(_canon) else os.path.join(d, tgt + "_obsidian_vault")

    reason = vault_isolation_problem(vault, args.target, args.allow_shared)
    if reason:
        raise SystemExit(f"refusing vault: {reason}\n"
                         f"Use {os.path.join(d, os.path.basename(os.path.normpath(d)) + '_obsidian_vault')} "
                         f"or pass --allow-shared only for engine-meta work.")

    state = read_json(os.path.join(d, "state", "campaign.json"))
    hosts = read_lines(os.path.join(d, "hosts.txt"))
    findings = read_jsonl(os.path.join(d, "state", "findings.jsonl"))
    _fdir = os.path.join(vault, "Targets", args.target, "Findings")
    if os.path.isdir(_fdir):
        _have = {str(f.get("fid") or f.get("id") or "") for f in findings}
        for _fn in sorted(os.listdir(_fdir)):
            if not _fn.endswith(".md"):
                continue
            _stem = _fn[:-3]
            # a known fid wins over regex guessing: "CB-1-idor" starts with fid CB-1
            _km = [f for f in _have if f and (_stem == f or _stem.startswith(f + "-") or _stem.startswith(f + "_"))]
            _m = re.match(r"^([A-Za-z]+-[A-Za-z0-9]+-\d+)[-\s]+(.+)$", _stem)
            _fid = max(_km, key=len) if _km else (_m.group(1) if _m else _stem)
            if _fid in _have:
                continue
            _txt = open(os.path.join(_fdir, _fn), encoding="utf-8", errors="replace").read()[:800]
            _sev = re.search(r"^severity:\s*(\S+)", _txt, re.M)
            _cls = re.search(r"^class:\s*(\S+)", _txt, re.M)
            _title = (_m.group(2) if _m else _fn[:-3]).replace("-", " ")
            findings.append({"fid": _fid, "title": _title, "_path": os.path.join(_fdir, _fn),
                             "severity": _sev.group(1) if _sev else "?",
                             "class": _cls.group(1) if _cls else "?"})
    _idx = os.path.join(vault, "index.md")
    if (not os.path.exists(_idx)) or "${query" in open(_idx, encoding="utf-8", errors="replace").read():
        open(_idx, "w", encoding="utf-8").write("# AIYZEN-HUB\n\n[[Work Hub]]\n")

    identities = write_identities(vault, args.target, d)
    write_findings(vault, args.target, d, findings)
    assets = write_assets(vault, args.target, d, findings)
    write_thinking(vault, args.target, d, findings)
    write_evidence_index(vault, args.target, d)
    write_tests(vault, args.target, d)
    reports = write_reports(vault, args.target, d)
    analysis = write_analysis(vault, args.target, d)
    write_overview(vault, args.target, state, d, hosts, findings, identities, reports, analysis)

    today = args.date or date.today().isoformat()
    session_path = os.path.join(vault, "Targets", args.target, "Sessions", f"{today}.md")
    if not os.path.exists(session_path):
        write(session_path, f"---\ntype: session\ntarget: {args.target}\ntags: [session]\n---\n\n# {args.target} session {today}\n\n")
    entry = [
        f"## Round {state.get('round', 0)} at {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
        "",
        f"Phase: {state.get('phase', 'unknown')}.",
        f"Hosts: {len(hosts)}. Findings: {len(findings)}. Identities: {len(identities)}.",
        "",
        f"Target: {target_link(args.target)}",
        "",
    ]
    with open(session_path, "a", encoding="utf-8") as fh:
        fh.write("\n".join(entry) + "\n")

    skills_dir = args.skills_dir or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skills")
    write_parts_and_skills(vault, skills_dir)

    targets_dir = os.path.join(vault, "Targets")
    targets = [x for x in os.listdir(targets_dir) if os.path.isdir(os.path.join(targets_dir, x))] if os.path.isdir(targets_dir) else []
    write_vault_setup(vault)
    write_hub(vault, targets)
    write_graph_config(vault)

    print(f"wrote {os.path.join(vault, 'Targets', args.target, 'Overview.md')}")
    print(f"wrote {os.path.join(vault, 'Work Hub.md')}")
    print(f"targets={len(targets)} findings={len(findings)} identities={len(identities)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

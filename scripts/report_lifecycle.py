#!/usr/bin/env python3
"""Move a report bundle through its lifecycle, but only on evidence.

The reports root is always <project>/10_reports, directly under the project
directory. Never 01_reports and never nested. States and folders under it:
  <NN>_<slug>_p<sev>/                       draft (work in progress)
  ready_for_operator_review/<bundle>/       every gate passed
  submitted/open/<bundle>/                  operator filed it, decision pending
  submitted/decided/<bundle>/               decision recorded, slot freed
  parked/<bundle>/                          deliberately not filed

Commands:
  status
  promote --bundle <name|path> [--dry-run]
  filed   --bundle <name|path> --platform bugcrowd --ref <id-or-url> [--date]
  decided --bundle <name|path> --verdict accepted|duplicate|na|paid|closed [--reward] [--note]

Every command rewrites 10_reports/INDEX.md and, when a vault is found, appends
one line to the target's session note. It never files anything.
"""
import argparse
import json
import os
import subprocess
import re
import shutil
import sys
from datetime import date, datetime, timezone

FOLDER = re.compile(r"^(\d{2})_([a-z0-9]+(?:-[a-z0-9]+){0,3})_p([1-5])$")
REPORTS = re.compile(r"^(\d{2}_reports|reports?)$", re.I)
FORBIDDEN = {"report.md", "submission.md", "description.md", "REPORT.md",
             "full-report.md", "quick-report.md"}
STATES = {
    "draft": "",
    "ready": "ready_for_operator_review",
    "open": os.path.join("submitted", "open"),
    "decided": os.path.join("submitted", "decided"),
    "parked": "parked",
}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def reports_root(bundle):
    p = os.path.abspath(bundle)
    while p and p != "/":
        b = os.path.basename(p)
        if b == "10_reports":
            return p
        if REPORTS.match(b):
            return p  # wrong name; main() refuses it with a migration hint
        p = os.path.dirname(p)
    return os.path.join(os.getcwd(), "10_reports")


def state_of(path, root):
    rel = os.path.relpath(os.path.abspath(path), root)
    for key in ("ready_for_operator_review", os.path.join("submitted", "open"),
                os.path.join("submitted", "decided"), "parked"):
        if rel.startswith(key + os.sep):
            return {"ready_for_operator_review": "ready",
                    os.path.join("submitted", "open"): "open",
                    os.path.join("submitted", "decided"): "decided",
                    "parked": "parked"}[key]
    return "draft"


def find_bundle(root, value, prefer=None):
    if os.path.isdir(value):
        return os.path.abspath(value)
    name = os.path.basename(value.rstrip("/"))
    hits = []
    for dirpath, dirs, _files in os.walk(root):
        for d in dirs:
            if d == name:
                hits.append(os.path.join(dirpath, d))
    if not hits:
        return None
    order = [STATES.get(prefer, ""), "ready_for_operator_review",
             os.path.join("submitted", "open"), os.path.join("submitted", "decided"),
             "parked"]
    order = [x for x in order if x]
    def rank(p):
        rel = os.path.relpath(p, root)
        for i, k in enumerate(order):
            if rel.startswith(k + os.sep):
                return i
        return len(order)
    return sorted(hits, key=rank)[0]


def main_report(bundle):
    m = FOLDER.match(os.path.basename(bundle.rstrip("/")))
    if not m:
        return None, "folder must match <NN>_<slug>_p<1-5>"
    slug, sev = m.group(2), "p" + m.group(3)
    main = os.path.join(bundle, f"{slug}_{sev}.md")
    if not os.path.isfile(main):
        return None, f"missing main report {os.path.basename(main)}"
    return main, None


def naming_problems(bundle):
    m = FOLDER.match(os.path.basename(bundle.rstrip("/")))
    if not m:
        return ["folder must match <NN>_<slug>_p<1-5>"]
    main, err = main_report(bundle)
    if err:
        return [err]
    bad = [f for f in os.listdir(bundle) if f.lower() in FORBIDDEN]
    return [f"forbidden name: {b}" for b in bad]


def _project_script(name):
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(here, name),
        os.path.join(os.path.dirname(os.path.dirname(here)), "skills", "report-director", "scripts", name),
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return None


def _run_json_script(name, args):
    script = _project_script(name)
    if not script:
        return None
    try:
        r = subprocess.run([sys.executable, script] + args, capture_output=True, text=True, timeout=180)
        return json.loads(r.stdout)
    except Exception:
        return None


def gate_problems(bundle):
    """Every gate that must pass before ready_for_operator_review."""
    audit = os.path.join(bundle, "audit")
    p = []
    if not os.path.isdir(audit):
        return ["no audit/ directory: run the gates first"]

    gates = [f for f in ("report_gate.tsv", "hostile-gate.tsv")
             if os.path.isfile(os.path.join(audit, f))]
    if not gates:
        p.append("no report_gate.tsv or hostile-gate.tsv")
    FAIL_WORDS = {"fail", "failed", "failure", "blocked", "error"}
    for f in gates:
        rows = passes = 0
        for i, line in enumerate(open(os.path.join(audit, f), encoding="utf-8", errors="replace"), 1):
            if not line.strip():
                continue
            rows += 1
            cells = [c.strip().lower() for c in line.split("\t")]
            if any(c in FAIL_WORDS for c in cells):
                p.append(f"{f}:{i} reports a non-pass status")
            if "pass" in cells or "passed" in cells:
                passes += 1
        if rows == 0:
            p.append(f"{f} is empty")
        elif passes == 0:
            p.append(f"{f} has no pass row")

    hj = os.path.join(audit, "hostile.json")
    if not os.path.isfile(hj):
        p.append("no audit/hostile.json (mechanical gate)")
    else:
        try:
            d = json.load(open(hj, encoding="utf-8"))
            counts = d.get("counts")
            if not isinstance(counts, dict):
                p.append("hostile.json has no counts object")
            elif counts.get("P0", 0) != 0 or counts.get("P1", 0) != 0:
                p.append("hostile.json has a P0/P1 defect")
            if d.get("status") not in ("pass", "pass_with_notes"):
                p.append(f"hostile.json status={d.get('status')!r}, expected pass")
        except Exception as e:
            p.append(f"hostile.json unreadable: {e}")

    judges = [f for f in os.listdir(audit)
              if f.startswith("hostile-") and f.endswith(".json") and f != "hostile.json"]
    if not judges:
        p.append("no audit/hostile-<finding>.json (judge verdict)")
    for f in judges:
        try:
            d = json.load(open(os.path.join(audit, f), encoding="utf-8"))
            if d.get("accept_valid") is not True:
                p.append(f"{f}: accept_valid is not true")
            if str(d.get("reproduce", "")).lower() != "yes":
                p.append(f"{f}: reproduce is not yes")
        except Exception as e:
            p.append(f"{f} unreadable: {e}")

    runs = [f for f in os.listdir(audit)
            if f.startswith("sandbox-run-") and f.endswith(".json")]
    if not runs:
        p.append("no audit/sandbox-run-*.json (runner evidence)")
    for f in runs:
        try:
            d = json.load(open(os.path.join(audit, f), encoding="utf-8"))
            cycles = d.get("cycles")
            runs_field = d.get("runs")
            n = len(cycles) if isinstance(cycles, list) else (
                len(runs_field) if isinstance(runs_field, list) else
                len(runs_field) if isinstance(runs_field, dict) else 0)
            if n < 2:
                p.append(f"{f}: fewer than two reproduction cycles")
            integrity = d.get("integrity")
            if isinstance(integrity, str) and integrity.lower() not in ("ok", "pass"):
                p.append(f"{f}: integrity={integrity!r}")
            if isinstance(integrity, dict) and integrity.get("defects"):
                p.append(f"{f}: integrity defects present")
            if d.get("agreement") in ("no", False):
                p.append(f"{f}: agreement=no (reproduction disagreed)")
            counts = d.get("counts")
            if isinstance(counts, dict) and int(counts.get("P0", 0) or 0) > 0:
                p.append(f"{f}: P0 defects present ({counts.get('P0')})")
            control = d.get("control")
            if isinstance(control, dict):
                bad = (str(control.get("succeeded", "")).lower() in ("yes", "true")
                       or str(control.get("succeeded-as-expected", "")).lower() in ("no", "false"))
                if bad:
                    p.append(f"{f}: negative control succeeded (trivial claim)")
            mech = d.get("mechanical") or {}
            if isinstance(mech, dict) and any(str(mech.get(k, "yes")).lower() == "no"
                    for k in ("self-contained", "deterministic", "control-proves")):
                p.append(f"{f}: mechanical check reports no")
        except Exception as e:
            p.append(f"{f} unreadable: {e}")

    # language gate: semantic scan (AI-work signals count as hard violations) and bundle scan
    main, _ = main_report(bundle)
    if main and os.path.isfile(main):
        scan = _run_json_script("report_semantic_scan.py", ["--report", main, "--json"])
        if isinstance(scan, list) and scan:
            scan = scan[0]
        if not isinstance(scan, dict):
            p.append("semantic scan could not run on the main report")
        else:
            if int(scan.get("hard", 0) or 0) != 0:
                p.append("semantic scan hard violations: " + json.dumps({
                    "symbols": scan.get("symbols"),
                    "hedges": scan.get("hedges"),
                    "emoji": scan.get("emoji"),
                    "first_person_singular": (scan.get("voice") or {}).get("first_person_singular"),
                    "ai_work_signals": scan.get("ai_work_signals"),
                }, sort_keys=True))
            if scan.get("low_burstiness"):
                p.append("semantic scan: low sentence-length variance; vary sentence length")
        bscan = _run_json_script("report_bundle_scan.py", ["--bundle", bundle, "--json"])
        if not isinstance(bscan, dict):
            p.append("bundle scan could not run")
        elif bscan.get("findings"):
            p.append("bundle scan found internal words or unredacted secrets: " + "; ".join(
                f"{x.get('file')}:{x.get('kind')}:{x.get('label')} x{x.get('count')}"
                for x in bscan["findings"][:6]))

    # stale gate: the proof must be newer than the report it proves
    main, _ = main_report(bundle)
    if main:
        rt = os.path.getmtime(main)
        for f in gates + ["hostile.json"] + judges + runs:
            fp = os.path.join(audit, f) if f != "hostile.json" else hj
            if os.path.isfile(fp) and os.path.getmtime(fp) + 1 < rt:
                p.append(f"{f} is older than the report; re-run the gate")

    return list(dict.fromkeys(p + naming_problems(bundle)))


def lifecycle(bundle):
    p = os.path.join(bundle, "LIFECYCLE.json")
    if os.path.isfile(p):
        try:
            return json.load(open(p, encoding="utf-8"))
        except Exception:
            pass
    return {"state": "draft", "transitions": []}


def save_lifecycle(bundle, state, event):
    d = lifecycle(bundle)
    d["state"] = state
    d.setdefault("transitions", []).append({"ts": now(), "state": state, **event})
    open(os.path.join(bundle, "LIFECYCLE.json"), "w", encoding="utf-8").write(
        json.dumps(d, indent=2, sort_keys=True) + "\n")


def move(bundle, root, state):
    destdir = os.path.join(root, STATES[state]) if STATES[state] else root
    os.makedirs(destdir, exist_ok=True)
    dest = os.path.join(destdir, os.path.basename(bundle.rstrip("/")))
    if os.path.abspath(dest) == os.path.abspath(bundle):
        return bundle
    if os.path.exists(dest):
        raise SystemExit(f"refusing: destination exists {dest}")
    os.rename(bundle, dest)
    return dest


def write_record(bundle, platform, ref, url, when):
    p = os.path.join(bundle, "SUBMISSION_RECORD.md")
    body = [f"- Platform: {platform}", f"- Reference: {ref}", f"- URL: {url or 'n/a'}",
            f"- Filed: {when}", "- Filed by: operator", "- Status: open", ""]
    if os.path.isfile(p):
        text = open(p, encoding="utf-8").read().rstrip()
        text += "\n\n## Filed again\n\n" + "\n".join(body) + "\n"
        open(p, "w", encoding="utf-8").write(text)
    else:
        open(p, "w", encoding="utf-8").write("# Submission record\n\n" + "\n".join(body))


def write_decision(bundle, verdict, reward, note):
    p = os.path.join(bundle, "SUBMISSION_RECORD.md")
    text = open(p, encoding="utf-8").read() if os.path.isfile(p) else "# Submission record\n"
    text = text.replace("- Status: open", f"- Status: decided ({verdict})")
    text += (f"\n## Decision\n\n- Verdict: {verdict}\n- Reward: {reward or 'n/a'}\n"
             f"- Decided: {now()}\n- Note: {note or 'n/a'}\n")
    open(p, "w", encoding="utf-8").write(text)


def index(root):
    rows, states = [], []
    for state in ("draft", "ready", "open", "decided", "parked"):
        base = os.path.join(root, STATES[state]) if STATES[state] else root
        if not os.path.isdir(base):
            continue
        for d in sorted(os.listdir(base)):
            b = os.path.join(base, d)
            if not os.path.isdir(b) or not FOLDER.match(d):
                continue
            lc = lifecycle(b)
            m = FOLDER.match(d)
            rows.append(f"| {state} | {d} | {m.group(2).replace('-', ' ')} | p{m.group(3)} | "
                        f"{(lc.get('platform') or '')} | {(lc.get('ref') or '')} | "
                        f"{(lc.get('verdict') or '')} | {(lc.get('updated') or '')} |")
            states.append(state)
    body = ["# Report index", "",
            "Generated by `report_lifecycle.py`. Do not hand-edit.", "",
            "| State | Bundle | Title | Sev | Platform | Ref | Verdict | Updated |",
            "|---|---|---|---|---|---|---|---|"] + rows
    open(os.path.join(root, "INDEX.md"), "w", encoding="utf-8").write("\n".join(body) + "\n")


def note(root, text, target=""):
    project = os.path.dirname(root)
    vaults = list(open_vaults(project))
    for v in vaults[:1]:
        targets = os.path.join(v, "Targets")
        if not os.path.isdir(targets):
            continue
        names = [target] if target else sorted(os.listdir(targets))
        for t in names:
            sdir = os.path.join(targets, t, "Sessions")
            if not os.path.isdir(sdir):
                continue
            p = os.path.join(sdir, date.today().isoformat() + ".md")
            line = f"- {text}\n"
            existing = open(p, encoding="utf-8").read() if os.path.isfile(p) else \
                f"---\ntype: session\ntarget: {t}\n---\n\n# {t} session {date.today().isoformat()}\n\n"
            if line not in existing:
                open(p, "w", encoding="utf-8").write(existing.rstrip() + "\n" + line)
            return p
    return None


def open_vaults(project):
    import glob
    for pat in ("03_vaults/*_obsidian_vault", "*_obsidian_vault"):
        for p in glob.glob(os.path.join(project, pat)):
            if os.path.isdir(os.path.join(p, ".obsidian")):
                yield p


def finish(root, bundle, state, event, text, target=""):
    lc = lifecycle(bundle)
    lc.update({"state": state, "updated": now(), **event})
    lc.setdefault("transitions", []).append({"ts": now(), "state": state, **event})
    open(os.path.join(bundle, "LIFECYCLE.json"), "w", encoding="utf-8").write(
        json.dumps(lc, indent=2, sort_keys=True) + "\n")
    slug = os.path.basename(bundle.rstrip("/")).split("_", 1)[-1].rsplit("_p", 1)[0]
    sdir = os.path.join(os.path.dirname(root), "state", "reports")
    os.makedirs(sdir, exist_ok=True)
    open(os.path.join(sdir, slug + ".json"), "w", encoding="utf-8").write(json.dumps(
        {"state": state, "slug": slug, "platform": lc.get("platform", ""),
         "ref": lc.get("ref", ""), "verdict": lc.get("verdict", ""),
         "updated": lc["updated"], "next_skill": "report-lifecycle"}, indent=2) + "\n")
    index(root)
    np = note(root, text, target)
    print(f"{state}: {os.path.relpath(bundle, root)}")
    if np:
        print(f"note: {np}")
    return 0


def cmd_status(a):
    index(a.root)
    print(open(os.path.join(a.root, "INDEX.md"), encoding="utf-8").read())
    return 0


def cmd_promote(a):
    b = find_bundle(a.root, a.bundle)
    if not b:
        print(f"bundle not found: {a.bundle}", file=sys.stderr); return 2
    if state_of(b, a.root) in ("ready", "open", "decided"):
        print(f"already {state_of(b, a.root)}: {b}"); return 0
    if not a.dry_run:
        tgt = getattr(a, "target", "") or os.environ.get("AIYZEN_TARGET", "")
        if not tgt:
            print("refusing promotion: pass --target <t> (or set AIYZEN_TARGET) so the doctrine gate runs", file=sys.stderr)
            return 2
        if tgt:
            rg = subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "report_gate.py"),
                                 "--target", tgt, "--base", getattr(a, "base", None) or os.path.join(os.path.expanduser("~"), "recon")]
                                + (["--allow-medium"] if getattr(a, "allow_medium", False) else []),
                                capture_output=True, text=True)
            if rg.returncode != 0:
                print(rg.stdout or rg.stderr, file=sys.stderr)
                print("refusing promotion; doctrine gate unmet (use --allow-medium to override)", file=sys.stderr)
                return 2
    problems = gate_problems(b)
    if problems:
        print("refusing promotion; gates are not all pass:", file=sys.stderr)
        for p in problems:
            print(" -", p, file=sys.stderr)
        return 2
    if a.dry_run:
        print(f"would promote {os.path.basename(b)} to ready_for_operator_review")
        return 0
    dest = move(b, a.root, "ready")
    return finish(a.root, dest, "ready", {}, f"Report {os.path.basename(dest)} is ready for operator review", getattr(a, "target", ""))


def cmd_filed(a):
    b = find_bundle(a.root, a.bundle, prefer="ready")
    if not b:
        print(f"bundle not found: {a.bundle}", file=sys.stderr); return 2
    st = state_of(b, a.root)
    if st in ("open", "decided"):
        print(f"already {st}: {b}"); return 0
    if st != "ready":
        print(f"refusing: {b} is {st}, expected ready", file=sys.stderr); return 2
    if not a.ref:
        print("refusing: --ref is required (submission id or URL)", file=sys.stderr); return 2
    when = a.date or date.today().isoformat()
    dest = move(b, a.root, "open")
    write_record(dest, a.platform, a.ref, a.url, when)
    return finish(a.root, dest, "open",
                  {"platform": a.platform, "ref": a.ref, "url": a.url or "", "filed": when},
                  f"Report {os.path.basename(dest)} filed on {a.platform} ({a.ref}), decision pending",
                  getattr(a, "target", ""))


def cmd_decided(a):
    b = find_bundle(a.root, a.bundle, prefer="open")
    if not b:
        print(f"bundle not found: {a.bundle}", file=sys.stderr); return 2
    st = state_of(b, a.root)
    if st == "decided":
        print(f"already decided: {b}"); return 0
    if st != "open":
        print(f"refusing: {b} is {st}, expected open", file=sys.stderr); return 2
    dest = move(b, a.root, "decided")
    write_decision(dest, a.verdict, a.reward, a.note)
    return finish(a.root, dest, "decided",
                  {"verdict": a.verdict, "reward": a.reward or "", "note": a.note or ""},
                  f"Report {os.path.basename(dest)} decided: {a.verdict}" +
                  (f" ({a.reward})" if a.reward else ""), getattr(a, "target", ""))



def cmd_park(a):
    b = find_bundle(a.root, a.bundle)
    if not b:
        print(f"bundle not found: {a.bundle}", file=sys.stderr); return 2
    st = state_of(b, a.root)
    if st == "decided":
        print(f"refusing: {b} is decided; a decided report is not parked", file=sys.stderr); return 2
    if st == "parked":
        print(f"already parked: {b}"); return 0
    dest = move(b, a.root, "parked")
    return finish(a.root, dest, "parked", {"reason": a.reason or ""},
                  f"Report {os.path.basename(dest)} parked: {a.reason or 'no reason given'}",
                  getattr(a, "target", ""))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reports-root", default="")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("status"); p.set_defaults(fn=cmd_status)

    p = sub.add_parser("promote")
    p.add_argument("--bundle", required=True); p.add_argument("--dry-run", action="store_true")
    p.add_argument("--target", default="")
    p.add_argument("--allow-medium", action="store_true")
    p.add_argument("--base", default="")
    p.set_defaults(fn=cmd_promote)

    p = sub.add_parser("filed")
    p.add_argument("--bundle", required=True); p.add_argument("--platform", required=True)
    p.add_argument("--ref", required=True); p.add_argument("--url", default="")
    p.add_argument("--date", default=""); p.add_argument("--target", default="")
    p.set_defaults(fn=cmd_filed)

    p = sub.add_parser("decided")
    p.add_argument("--bundle", required=True)
    p.add_argument("--verdict", required=True,
                   choices=["accepted", "duplicate", "na", "paid", "closed"])
    p.add_argument("--reward", default=""); p.add_argument("--note", default="")
    p.add_argument("--target", default="")
    p.set_defaults(fn=cmd_decided)

    p = sub.add_parser("park")
    p.add_argument("--bundle", required=True); p.add_argument("--reason", default="")
    p.add_argument("--target", default="")
    p.set_defaults(fn=cmd_park)

    a = ap.parse_args()
    root = os.path.abspath(os.path.expanduser(a.reports_root)) if a.reports_root else \
        reports_root(getattr(a, "bundle", "") or os.getcwd())
    a.root = root
    if not os.path.isdir(root):
        print(f"reports root not found: {root}", file=sys.stderr); return 2
    if os.path.basename(root.rstrip(os.sep)) != "10_reports":
        print(f"refusing: reports root is {root}; it must be <project>/10_reports "
              "(root level, never nested). Rename it with directory-organizer.py.", file=sys.stderr)
        return 2
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())

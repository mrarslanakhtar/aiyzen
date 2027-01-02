"""AI-work signal gate: semantic scan (hard), platform linters (error), bundle scan, lifecycle auto-run."""
import importlib.util
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _load(rel):
    spec = importlib.util.spec_from_file_location(pathlib.Path(rel).stem.replace("-", "_"), ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


semantic = _load("skills/report-director/scripts/report_semantic_scan.py")
bugcrowd = _load("skills/bugcrowd-report/scripts/check_report.py")
hackerone = _load("skills/hackerone-report/scripts/check_report.py")
lifecycle = _load("scripts/report_lifecycle.py")

AI_LEAD = "# Title\n\n**The embargo breach is measured.** We read the value early.\n"
CLEAN = "# Title\n\nWe read the public value anonymously. The endpoint returned HTTP 200.\n"


def test_semantic_scan_ai_work_is_hard(tmp_path):
    p = tmp_path / "r.md"
    p.write_text(AI_LEAD)
    r = semantic.audit(p)
    assert r["ai_work_signals"].get("bold-lead opener") == 1
    assert r["hard"] == 1


def test_bugcrowd_linter_errors_on_ai_work(tmp_path):
    p = tmp_path / "r.md"
    p.write_text(AI_LEAD)
    report = bugcrowd.Report(AI_LEAD, p)
    linter = bugcrowd.Linter(report, tmp_path, "full", False, True, kind="base")
    linter.check_semantic_hints()
    assert any(e.startswith("ai-work:") for e in linter.errors), linter.errors


HARNESS_TEXT = ("# Title\n\nWe ran the local proof. The appendix is a reproducible local harness "
                 "and every command carries its expected observation.\n")


def test_platform_linters_error_on_harness_and_expected_observation(tmp_path):
    p = tmp_path / "r.md"
    p.write_text(HARNESS_TEXT)
    for mod in (bugcrowd, hackerone):
        report = mod.Report(HARNESS_TEXT, p)
        linter = mod.Linter(report, tmp_path, "full", False, True, kind="base")
        if hasattr(linter, "check_ai_work_signals"):
            linter.check_ai_work_signals()
        else:
            linter.check_semantic_hints()
        ai = [e for e in linter.errors if e.startswith("ai-work:")]
        assert any("harness label" in e for e in ai), ai
        assert any("expected observation" in e for e in ai), ai


def test_bugcrowd_linter_clean_report(tmp_path):
    p = tmp_path / "r.md"
    p.write_text(CLEAN)
    report = bugcrowd.Report(CLEAN, p)
    linter = bugcrowd.Linter(report, tmp_path, "full", False, True, kind="base")
    linter.check_semantic_hints()
    assert not any("ai-work" in e for e in linter.errors + linter.warnings)


def test_hackerone_linter_errors_on_ai_work(tmp_path):
    p = tmp_path / "r.md"
    p.write_text(AI_LEAD)
    report = hackerone.Report(AI_LEAD, p)
    linter = hackerone.Linter(report, tmp_path, "full", False, True, kind="base")
    linter.check_ai_work_signals()
    assert any(e.startswith("ai-work:") for e in linter.errors), linter.errors


def test_bundle_scan_detects_internal_word_and_secret(tmp_path):
    b = tmp_path / "10_reports" / "03-x_p2"
    (b / "evidence").mkdir(parents=True)
    (b / "x_p2.md").write_text("# Title\n\nWe read the value.\n")
    (b / "evidence/leak.txt").write_text("captured inside ARTEX task 9, SESSID=" + "A" * 40 + "\n")
    script = ROOT / "scripts" / "report_bundle_scan.py"
    r = subprocess.run([sys.executable, str(script), "--bundle", str(b), "--json"],
                        capture_output=True, text=True)
    assert r.returncode == 1
    d = json.loads(r.stdout)
    labels = {x["label"] for x in d["findings"]}
    assert "ARTEX" in labels
    assert "plaintext SESSID" in labels
    assert d["status"] == "fail"


def test_bundle_scan_clean(tmp_path):
    b = tmp_path / "10_reports" / "03-x_p2"
    (b / "evidence").mkdir(parents=True)
    (b / "x_p2.md").write_text("# Title\n\nWe read the value. The endpoint returned HTTP 200.\n")
    (b / "evidence/ok.txt").write_text("GET /api/cfb/summary?id=BRTI -> HTTP 200\n")
    script = ROOT / "scripts" / "report_bundle_scan.py"
    r = subprocess.run([sys.executable, str(script), "--bundle", str(b), "--json"],
                        capture_output=True, text=True)
    assert r.returncode == 0, r.stdout
    assert json.loads(r.stdout)["status"] == "pass"


def _lifecycle_bundle(tmp_path, report_text):
    root = tmp_path / "10_reports"
    b = root / "03_tenant-idor-invoices_p2"
    (b / "audit").mkdir(parents=True)
    (b / "tenant-idor-invoices_p2.md").write_text(report_text)
    (b / "audit/report_gate.tsv").write_text("summary\tpass\nimpact\tpass\n")
    (b / "audit/hostile.json").write_text(json.dumps({"status": "pass", "counts": {"P0": 0}}))
    (b / "audit/hostile-57.json").write_text(json.dumps(
        {"accept_valid": True, "reproduce": "yes", "defects": []}))
    (b / "audit/sandbox-run-57.json").write_text(json.dumps({"cycles": [{}, {}]}))
    return root, b


def test_lifecycle_gate_problems_runs_semantic_scan(tmp_path):
    root, b = _lifecycle_bundle(tmp_path, AI_LEAD)
    probs = lifecycle.gate_problems(str(b))
    assert any("semantic scan hard violations" in x for x in probs), probs


def test_lifecycle_gate_problems_runs_bundle_scan(tmp_path):
    root, b = _lifecycle_bundle(tmp_path, CLEAN)
    (b / "evidence").mkdir()
    (b / "evidence/note.txt").write_text("see F123 and ARTEX\n")
    probs = lifecycle.gate_problems(str(b))
    assert any("bundle scan found internal words" in x for x in probs), probs


def test_lifecycle_gate_problems_clean_bundle(tmp_path):
    root, b = _lifecycle_bundle(tmp_path, CLEAN)
    probs = [x for x in lifecycle.gate_problems(str(b)) if "semantic scan" in x or "bundle scan" in x]
    assert probs == []


def test_bundle_scan_allows_lab_marker_literal(tmp_path):
    b = tmp_path / "10_reports" / "03-x_p2"
    (b / "evidence").mkdir(parents=True)
    (b / "x_p2.md").write_text("# Title\n\nWe read the value.\n")
    (b / "evidence/marker.txt").write_text("ARTEX-UPDATER-PROOF executed 2026-12-30T23:06:52Z\n")
    script = ROOT / "scripts" / "report_bundle_scan.py"
    r = subprocess.run([sys.executable, str(script), "--bundle", str(b), "--json"],
                        capture_output=True, text=True)
    assert r.returncode == 0, r.stdout
    assert json.loads(r.stdout)["status"] == "pass"


def test_bundle_scan_still_flags_other_artex(tmp_path):
    b = tmp_path / "10_reports" / "03-x_p2"
    (b / "evidence").mkdir(parents=True)
    (b / "x_p2.md").write_text("# Title\n\nWe read the value.\n")
    (b / "evidence/leak.txt").write_text("ARTEX task 9 internal report\n")
    script = ROOT / "scripts" / "report_bundle_scan.py"
    r = subprocess.run([sys.executable, str(script), "--bundle", str(b), "--json"],
                        capture_output=True, text=True)
    assert r.returncode == 1
    d = json.loads(r.stdout)
    assert any(x["label"] == "ARTEX" for x in d["findings"])

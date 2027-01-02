"""hostile_gate.py mechanical strict checks: CVSS recompute, control reference, suspect hedges."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "hostile_gate.py"

BASE = """# Summary
{summary}

# Impact
{impact}

# Root cause
The control is missing.

# Reproduction
GET /api/example HTTP/1.1
Host: example.com

# Severity
CVSS 3.1: {score} base, `{vector}`
"""
SUMMARY = "A long enough summary " * 20
IMPACT = ("An attacker read the returned records and the response carried the data. " * 12)
VEC = "AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N"  # 7.5 High


def _run(tmp_path, text):
    (tmp_path / "pkg").mkdir(parents=True, exist_ok=True)
    rep = tmp_path / "report.md"
    rep.write_text(text)
    r = subprocess.run([sys.executable, str(SCRIPT), "--report", str(rep), "--package", str(tmp_path / "pkg")],
                        capture_output=True, text=True)
    return r.returncode, json.loads(r.stdout)


def test_cvss_matches(tmp_path):
    rc, d = _run(tmp_path, BASE.format(summary=SUMMARY, impact=IMPACT, score="7.5", vector=VEC))
    assert rc == 0, d
    assert not [x for x in d["defects"] if x["code"] == "cvss-mismatch"]


def test_cvss_mismatch_is_p3_note(tmp_path):
    rc, d = _run(tmp_path, BASE.format(summary=SUMMARY, impact=IMPACT, score="9.0", vector=VEC))
    assert rc == 0
    codes = {x["code"]: x["level"] for x in d["defects"]}
    assert codes.get("cvss-mismatch") == "P3"


def test_no_control_reference_is_p1(tmp_path):
    text = BASE.format(summary=SUMMARY, impact=IMPACT, score="7.5", vector=VEC).replace("The control is missing.",
                                                                                    "Nothing else was checked.")
    rc, d = _run(tmp_path, text)
    codes = {x["code"]: x["level"] for x in d["defects"]}
    assert codes.get("no-control") == "P1"


def test_critical_label_with_low_cvss_is_p3_note(tmp_path):
    text = BASE.format(summary=SUMMARY, impact=IMPACT, score="7.5", vector=VEC) + "\nThis is a Critical P1 issue.\n"
    rc, d = _run(tmp_path, text)
    assert rc == 0
    codes = {x["code"]: x["level"] for x in d["defects"]}
    assert codes.get("severity-label-above-cvss-band") == "P3"


def test_first_person_singular_is_p2(tmp_path):
    text = BASE.format(summary=SUMMARY, impact=IMPACT, score="7.5", vector=VEC).replace(
        "The control is missing.", "I checked and my control is missing.")
    rc, d = _run(tmp_path, text)
    codes = {x["code"]: x["level"] for x in d["defects"]}
    assert codes.get("voice-first-person-singular") == "P2"


def test_we_our_is_clean_and_missing_we_is_note(tmp_path):
    with_we = BASE.format(summary=SUMMARY, impact=IMPACT, score="7.5", vector=VEC).replace(
        "The control is missing.", "We ran the request and the control is missing.")
    rc, d = _run(tmp_path, with_we)
    codes = {x["code"]: x["level"] for x in d["defects"]}
    assert "voice-first-person-singular" not in codes
    assert "voice-no-we" not in codes
    rc2, d2 = _run(tmp_path, BASE.format(summary=SUMMARY, impact=IMPACT, score="7.5", vector=VEC))
    codes2 = {x["code"]: x["level"] for x in d2["defects"]}
    assert codes2.get("voice-no-we") == "P3"


def test_internal_references_are_p2(tmp_path):
    text = BASE.format(summary=SUMMARY, impact=IMPACT, score="7.5", vector=VEC) + (
        "\nSee state/tests/run and F123, finding #123, PoE level, binding 1234, ARTEX.\n")
    rc, d = _run(tmp_path, text)
    codes = {x["code"]: x["level"] for x in d["defects"]}
    assert codes.get("internal-reference") == "P2"


def test_critical_in_fenced_policy_quote_is_not_a_severity_claim(tmp_path):
    text = BASE.format(summary=SUMMARY, impact=IMPACT, score="8.1",
                        vector="AV:N/AC:L/PR:N/UI:R/S:U/C:H/I:H/A:N")
    text += "\n```text\nPayout Scale           Severity                                Range\n"
    text += "                         Critical Severity                       $100,000-$1,500,000\n```\n"
    rc, d = _run(tmp_path, text)
    codes = {x["code"]: x["level"] for x in d["defects"]}
    assert codes.get("severity-label-above-cvss-band") is None, d


def test_ai_work_signal_wording_is_p1(tmp_path):
    text = BASE.format(summary=SUMMARY, impact=IMPACT, score="7.5", vector=VEC)
    text += "\n**The embargo breach is measured.** We read the value early.\n"
    rc, d = _run(tmp_path, text)
    codes = {x["code"]: x["level"] for x in d["defects"]}
    assert codes.get("ai-work-signal") == "P1", d
    assert d["status"] == "fail", d


def test_clean_report_has_no_ai_work_signal(tmp_path):
    text = BASE.format(summary=SUMMARY, impact=IMPACT, score="7.5", vector=VEC)
    rc, d = _run(tmp_path, text)
    assert not [x for x in d["defects"] if x["code"] == "ai-work-signal"], d

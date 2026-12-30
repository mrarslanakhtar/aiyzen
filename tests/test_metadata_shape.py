"""Base-report metadata must be one Markdown list item per field, one field per line,
with at most 6 bullets."""
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "bugcrowd_check_report", ROOT / "skills/bugcrowd-report/scripts/check_report.py")
cr = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cr)

BODY = "\n## TLDR\n\nShort summary.\n"

FIELDS = [
    "**Finding:** Example finding",
    "**Affected asset:** `pro.example.com`",
    "**Severity:** High (broken access control)",
    "**CVSS 3.1:** 7.5 base, `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N`",
    "**Verification:** Reproduced twice with controls.",
    "**Report date:** 2026-12-28; prepared for Example program",
]


def meta_lines(bullets=True, fields=None):
    fields = list(fields or FIELDS)
    if bullets:
        fields = ["- " + f for f in fields]
    return "\n".join(fields)


def metadata_errors(text):
    r = cr.Report(text, pathlib.Path("report.md"))
    linter = cr.Linter(r, pathlib.Path("."), "full", False, True, kind="base")
    linter.check_metadata()
    return [e for e in linter.errors if e.startswith("metadata:")]


def test_six_bulleted_fields_pass():
    text = "# Title\n\n" + meta_lines(True) + "\n" + BODY
    assert metadata_errors(text) == []


def test_plain_consecutive_metadata_lines_fail():
    text = "# Title\n\n" + meta_lines(False) + "\n" + BODY
    errors = metadata_errors(text)
    assert errors and all("must be a Markdown list item on its own line" in e for e in errors), errors


def test_two_fields_on_one_line_fail():
    lines = meta_lines(True).splitlines()
    lines[0] = lines[0] + " " + lines[1].lstrip("- ")
    del lines[1]
    text = "# Title\n\n" + "\n".join(lines) + "\n" + BODY
    errors = metadata_errors(text)
    assert any("share one line" in e for e in errors), errors


def test_more_than_six_metadata_bullets_fail():
    fields = FIELDS[:5] + ["**Class:** broken access control", FIELDS[5]]
    text = "# Title\n\n" + meta_lines(True, fields) + "\n" + BODY
    errors = metadata_errors(text)
    assert any("at most 6 bullets" in e for e in errors), errors


# ---- report-director base_template_check metadata shape ----
BTC_SPEC = importlib.util.spec_from_file_location(
    "base_template_check", ROOT / "skills/report-director/scripts/base_template_check.py")
btc = importlib.util.module_from_spec(BTC_SPEC)
BTC_SPEC.loader.exec_module(btc)

_CORE = [
    ("TLDR", "What is lost, who reaches it, what to fix. " * 4),
    ("Affected scope", "Product, endpoint, caller, data class. " * 4),
    ("Attack path", "1. GET /api/x -> 200. " * 4),
    ("Root cause", "The control is missing at the gateway. " * 4),
    ("Impact", "We read the returned records and confirmed the loss. " * 4),
    ("Severity", "CVSS 3.1 base score 7.5."),
    ("Requirements", "The attacker holds one live session cookie. " * 4),
    ("Evidence", "GET /api/x -> 200. " * 4),
    ("Remediation plan", "Require the missing check. " * 4),
]
_BASE_META = [
    "- **Finding:** Example finding",
    "- **Affected asset:** `pro.example.com`",
    "- **Severity:** High (broken access control)",
    "- **CVSS 3.1:** 7.5 base, `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N`",
    "- **Verification:** Reproduced twice with controls.",
    "- **Report date:** 2026-12-28; prepared for Example program",
]


def base_report(meta=None, extra=None):
    out = ["# Title", ""] + list(meta if meta is not None else _BASE_META) + [""]
    for name, body in _CORE:
        out += ["---", "", "## " + name, "", body, ""]
    if extra:
        out += ["---", "", "## Bounty Request and Reward Analysis", "", extra, ""]
    return "\n".join(out)


def base_check(tmp_path, text):
    p = tmp_path / "base.md"
    p.write_text(text)
    return btc.check(p)


def test_base_template_metadata_shape_passes(tmp_path):
    d = base_check(tmp_path, base_report())
    assert d["pass"], d["errors"]


def test_base_template_plain_metadata_fails(tmp_path):
    meta = ["**Finding:** x", "- **Affected asset:** y", "- **Severity:** High",
            "- **CVSS 3.1:** 7.5 base, `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N`"]
    d = base_check(tmp_path, base_report(meta))
    assert not d["pass"]
    assert any("must be a Markdown list item" in e for e in d["errors"]), d["errors"]


def test_base_template_seven_metadata_bullets_fail(tmp_path):
    meta = _BASE_META + ["- **Prepared for:** Example"]
    d = base_check(tmp_path, base_report(meta))
    assert not d["pass"]
    assert any("at most 6 bullets" in e for e in d["errors"]), d["errors"]


def test_base_template_missing_required_metadata_fails(tmp_path):
    meta = [m for m in _BASE_META if not m.startswith("- **Severity:**")]
    d = base_check(tmp_path, base_report(meta))
    assert not d["pass"]
    assert any("missing metadata field **Severity:**" in e for e in d["errors"]), d["errors"]


def test_base_template_bounty_section_allowed(tmp_path):
    d = base_check(tmp_path, base_report(extra="We request a bounty of USD 1 for this finding."))
    assert d["pass"], d["errors"]
    assert d["sections_found_optional"] == 1, d

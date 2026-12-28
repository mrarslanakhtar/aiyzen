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

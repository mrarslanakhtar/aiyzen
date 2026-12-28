"""Base-report metadata must be one Markdown list item per field, one field per line."""
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "bugcrowd_check_report", ROOT / "skills/bugcrowd-report/scripts/check_report.py")
cr = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cr)

BODY = "\n## TLDR\n\nShort summary.\n"


def meta_lines(bullets=True):
    fields = [
        "**Finding:** Example finding",
        "**Affected asset:** `pro.example.com`",
        "**Class:** broken access control",
        "**Severity:** High",
        "**CVSS 3.1:** 7.5 base, `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N`",
        "**Verification:** Reproduced twice with controls.",
        "**Report date:** 2026-12-28",
        "**Prepared for:** Example program",
    ]
    if bullets:
        fields = ["- " + f for f in fields]
    return "\n".join(fields)


def metadata_errors(text):
    r = cr.Report(text, pathlib.Path("report.md"))
    linter = cr.Linter(r, pathlib.Path("."), "full", False, True, kind="base")
    linter.check_metadata()
    return [e for e in linter.errors if e.startswith("metadata:")]


def test_bulleted_one_per_line_metadata_passes():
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

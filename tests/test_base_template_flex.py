"""base_template_check: core spine required, optional modules optional, no hard length gates."""
import importlib.util
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "base_template_check", ROOT / "skills/report-director/scripts/base_template_check.py")
btc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(btc)

CORE_TEXT = {
    "TLDR": "What is lost, who reaches it, what to fix. " * 4,
    "Affected scope": "Product, endpoint, caller, data class. " * 4,
    "Attack path": "1. GET /api/x -> 200.\n" * 4,
    "Root cause": "The control is missing at the gateway. " * 4,
    "Impact": "We read the returned records and confirmed the loss. " * 4,
    "Severity": "CVSS 3.1 base score 7.5.",
    "Requirements": "The attacker holds one live session cookie. " * 4,
    "Evidence": "GET /api/x -> 200 {\"ok\":true} control = 403 without cookie. " * 4,
    "Remediation plan": "Require the missing check. " * 4,
}


def build(sections, vector="AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N", score="7.5"):
    out = ["# Title", "",
           "- **Finding:** Example finding",
           "- **Affected asset:** `pro.example.com`",
           "- **Severity:** High (broken access control)",
           f"- **CVSS 3.1:** {score} base, `{vector}`",
           "- **Verification:** Reproduced twice with controls.",
           "- **Report date:** 2026-12-28; prepared for Example program",
           ""]
    for name, body in sections.items():
        out += ["---", "", f"## {name}", "", body, ""]
    return "\n".join(out)


def run(tmp_path, text):
    p = tmp_path / "r.md"
    p.write_text(text)
    return btc.check(p)


def test_core_only_passes_without_optional_and_with_short_warning(tmp_path):
    d = run(tmp_path, build(CORE_TEXT))
    assert d["pass"], d["errors"]
    # short report is a warning, never an error
    assert any("characters" in w for w in d["warnings"]), d["warnings"]


def test_missing_core_section_is_error(tmp_path):
    sections = dict(CORE_TEXT)
    sections.pop("Evidence")
    d = run(tmp_path, build(sections))
    assert not d["pass"]
    assert any("evidence" in e for e in d["errors"]), d["errors"]


def test_optional_sections_anywhere_are_fine(tmp_path):
    sections = {"TLDR": CORE_TEXT["TLDR"], "Timeline": "Dec 20: session. Dec 28: drain. " * 5,
                "Technical summary": "Technical record. " * 10}
    sections.update({k: v for k, v in CORE_TEXT.items() if k != "TLDR"})
    sections["Glossary"] = "SESSID: session cookie. " * 3
    d = run(tmp_path, build(sections))
    assert d["pass"], d["errors"]
    assert d["sections_found_optional"] == 3


def test_core_out_of_order_fails(tmp_path):
    sections = dict(CORE_TEXT)
    items = list(sections.items())
    # swap Evidence before Affected scope
    names = [k for k, _ in items]
    i, j = names.index("Evidence"), names.index("Affected scope")
    names[i], names[j] = names[j], names[i]
    d = run(tmp_path, build({k: sections[k] for k in names}))
    assert not d["pass"]
    assert any("order" in e for e in d["errors"]), d["errors"]


def test_cvss_mismatch_fails(tmp_path):
    d = run(tmp_path, build(CORE_TEXT, score="9.0"))
    assert not d["pass"]
    assert any("CVSS mismatch" in e for e in d["errors"]), d["errors"]


def test_no_hard_length_error(tmp_path):
    # tiny report: still passes, only warnings
    tiny = {k: "x" for k in CORE_TEXT}
    d = run(tmp_path, build(tiny))
    assert d["pass"], d["errors"]
    assert d["warnings"]

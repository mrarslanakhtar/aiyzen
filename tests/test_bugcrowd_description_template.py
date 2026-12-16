"""The operator's template is canonical, and the reference copy cannot drift."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "bugcrowd-report"
CANONICAL = SKILL / "templates" / "bugcrowd-description.md"
REFERENCE = SKILL / "references" / "bugcrowd-description-template-original.md"
PROVENANCE = SKILL / "references" / "bugcrowd-description-template-source.md"


def test_template_is_present_with_required_spine():
    text = CANONICAL.read_text(encoding="utf-8")
    for heading in ("# Summary", "# The Target", "# Steps to Reproduce", "# Impact", "# Remediation"):
        assert heading in text, heading
    assert "24,500" in text
    assert "What Is Not Claimed" in text


def test_reference_copy_matches_canonical():
    assert CANONICAL.read_bytes() == REFERENCE.read_bytes()


def test_provenance_names_the_original_path_and_hash():
    text = PROVENANCE.read_text(encoding="utf-8")
    assert "/home/arslan/planethoster/01_reports/bugcrowd-description-template.md" in text
    assert "SHA256" in text


def _valid_body(pad=0):
    return (
        "# Summary\n\n"
        "The store is anonymously readable. " + ("A" * pad) + "\n\n"
        "# The Target\n\nTarget in scope.\n\n"
        "# Steps to Reproduce\n\nStep 1 returns 200.\n\n"
        "# Impact\n\nData exposed.\n\n"
        "# Remediation\n\nFix it.\n"
    )


def _lint(tmp_path, text):
    import subprocess, sys
    p = tmp_path / "bugcrowd_description_x_p2.md"
    p.write_text(text, encoding="utf-8")
    return subprocess.run([sys.executable, str(SKILL / "scripts" / "check_description.py"), str(p)],
                          capture_output=True, text=True)


def test_linter_caps_the_description(tmp_path):
    # 25000 is the Bugcrowd form hard limit; 24100-24500 is a cautionary band.
    r = _lint(tmp_path, _valid_body(25200))
    assert r.returncode == 1
    assert "25000" in (r.stdout + r.stderr)


def test_linter_flags_band_misses_without_failing(tmp_path):
    # Below the cautionary band the linter raises an operator FLAG, not an error.
    r = _lint(tmp_path, _valid_body(6000))
    assert r.returncode == 0
    assert "FLAG" in r.stdout
    assert "operator flags" in r.stdout


def test_linter_forbids_self_killer_section(tmp_path):
    text = _valid_body() + "\n## What is not claimed\n\nNone.\n"
    r = _lint(tmp_path, text)
    assert r.returncode == 1
    assert "not claimed" in (r.stdout + r.stderr).lower()


def test_skill_names_the_canonical_template_and_allows_adjustment():
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    assert "skills/bugcrowd-report/templates/bugcrowd-description.md" in text
    assert "canonical" in text.lower()
    assert "gunjaish" in text or "situational" in text.lower()

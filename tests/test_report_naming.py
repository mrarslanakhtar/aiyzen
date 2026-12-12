"""Bundle names: <NN>_<slug 4 words>_p<sev>, never report.md or submission.md."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "report_naming.py"


def gen(title, sev, idx):
    r = subprocess.run([sys.executable, str(SCRIPT), "--title", title, "--severity", str(sev),
                        "--index", str(idx), "--json"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_slug_is_four_words_without_filler():
    n = gen("Cross-tenant IDOR on invoices", 2, 3)
    assert n["slug"] == "cross-tenant-idor-invoices"
    assert n["folder"] == "03_cross-tenant-idor-invoices_p2"
    assert n["main_report"] == "cross-tenant-idor-invoices_p2.md"
    assert n["bugcrowd_description"] == "bugcrowd_description_cross-tenant-idor-invoices_p2.md"


def test_long_title_truncated_to_four():
    n = gen("Authenticated blind server side request forgery through the crawler", 1, 1)
    assert n["slug"].count("-") == 3
    assert n["folder"].startswith("01_")


def test_clean_bundle_passes(tmp_path):
    n = gen("Cross-tenant IDOR on invoices", 2, 3)
    d = tmp_path / n["folder"]
    d.mkdir()
    (d / n["main_report"]).write_text("body\n")
    (d / n["bugcrowd_description"]).write_text("body\n")
    r = subprocess.run([sys.executable, str(SCRIPT), "--check", str(d), "--platform", "bugcrowd"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_forbidden_report_md_fails(tmp_path):
    n = gen("Cross-tenant IDOR on invoices", 2, 3)
    d = tmp_path / n["folder"]
    d.mkdir()
    (d / n["main_report"]).write_text("body\n")
    (d / "report.md").write_text("body\n")
    r = subprocess.run([sys.executable, str(SCRIPT), "--check", str(d)],
                       capture_output=True, text=True)
    assert r.returncode == 1
    assert "forbidden" in r.stdout

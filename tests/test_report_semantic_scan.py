"""report_semantic_scan: voice (we/our only) and internal-reference metrics."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("report_semantic_scan", ROOT / "skills/report-director/scripts/report_semantic_scan.py")
scan = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(scan)


def test_first_person_singular_counted(tmp_path):
    p = tmp_path / "r.md"
    p.write_text("I ran the request and my response returned the data. We ran the control.")
    r = scan.audit(p)
    assert r["voice"]["first_person_singular"] == 2
    assert r["voice"]["first_person_plural"] == 1
    assert r["hard"] == 2


def test_internal_refs_flagged(tmp_path):
    p = tmp_path / "r.md"
    p.write_text("See state/tests/x and F123 and PoA. The report references ARTEX.")
    r = scan.audit(p)
    assert r["internal_refs"].get("state/tests/") == 1
    assert r["internal_refs"].get("finding_Fnnn") == 1
    assert r["internal_refs"].get("ARTEX") == 1


def test_cvss_vector_not_flagged_as_first_person(tmp_path):
    p = tmp_path / "r.md"
    p.write_text("| I, Integrity | Low |\n\nCVSS 3.1: 7.5 base, `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N`\nWe ran the test.")
    r = scan.audit(p)
    assert r["voice"]["first_person_singular"] == 0
    assert r["voice"]["first_person_plural"] == 1


def test_hedge_words_inside_fenced_code_are_ignored(tmp_path):
    p = tmp_path / "r.md"
    p.write_text("We ran the check.\n\n```text\nThey are generally more narrow in scope, though they may still grant access.\n```\n")
    r = scan.audit(p)
    assert r["hedges"] == {}
    assert r["hard"] == 0


def test_hedge_words_in_prose_are_flagged(tmp_path):
    p = tmp_path / "r.md"
    p.write_text("We ran the check and the token may grant access.\n")
    r = scan.audit(p)
    assert r["hedges"].get("may") == 1
    assert r["hard"] == 1


def test_ai_work_signals_flagged_as_hard(tmp_path):
    p = tmp_path / "r.md"
    p.write_text("**The embargo breach is measured.** The value arrived early.\n\n"
                 "We sent the request and the output was verbatim.\n\n"
                 "This is not a condition for disclosure: everything is included here.\n")
    r = scan.audit(p)
    assert r["ai_work_signals"].get("bold-lead opener") == 1
    assert r["ai_work_signals"].get("verbatim label") == 1
    assert r["ai_work_signals"].get("meta disclaimer") == 2
    assert r["hard"] >= 4


def test_harness_and_expected_observation_are_ai_work_signals(tmp_path):
    p = tmp_path / "r.md"
    p.write_text('See the local reproduction in "Appendix: reproducible local harness". '
                 "The report embeds all harness files; every command carries its expected observation.\n")
    r = scan.audit(p)
    assert r["ai_work_signals"].get("harness label", 0) >= 1
    assert r["ai_work_signals"].get("expected observation", 0) >= 1
    assert r["hard"] >= 2


def test_clean_human_report_has_no_ai_work_signals(tmp_path):
    p = tmp_path / "r.md"
    p.write_text("We sent the anonymous GET and read the published value. "
                 "The endpoint returned HTTP 200.\n")
    r = scan.audit(p)
    assert r["ai_work_signals"] == {}
    assert r["hard"] == 0
    assert r["soft"] == 0


def test_low_burstiness_flagged(tmp_path):
    p = tmp_path / "r.md"
    lines = [f"We sent request number {i} to the host and it returned data." for i in range(1, 13)]
    p.write_text(" ".join(lines))
    r = scan.audit(p)
    assert r["low_burstiness"] is True
    assert r["sentence_length_stdev"] < 3.0


def test_varied_sentence_length_not_low_burstiness(tmp_path):
    p = tmp_path / "r.md"
    text = ("We sent the request. The gateway returned HTTP 200 with a 1014-byte JSON body "
            "containing an access_token. We stopped there. "
            "Controls held on every unaccepted origin: anonymous requests returned HTTP 401 "
            "No session, and Origin attacker.example returned HTTP 403 Forbidden with no ACAO "
            "header in the response, while the public BRTI id returned a live value. "
            "Done.")
    p.write_text(text)
    r = scan.audit(p)
    assert r["low_burstiness"] is False

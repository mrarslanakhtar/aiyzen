"""CVSS 3.1 calculator regression tests.

The scope multiplier bug shipped once: the 1.08 factor was applied to Scope
Unchanged and inflated every S:U score by a band. These tests pin the reference
vectors and the two reports that exposed it.
"""
import importlib.util
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("cvss31", ROOT / "scripts" / "cvss31.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cvss31 = _load()


def test_reference_vectors():
    assert cvss31.self_test() == 0


def test_scope_unchanged_has_no_multiplier():
    vector = "AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N"
    iss = 1 - (1 - 0.56) * 1 * 1
    impact = 6.42 * iss
    exploitability = 8.22 * 0.85 * 0.77 * 0.62 * 0.85
    expected = math.ceil(round((impact + exploitability) * 10, 6)) / 10
    assert cvss31.score(vector) == expected
    assert cvss31.score(vector) == 6.5


def test_scope_changed_has_multiplier():
    vector = "AV:N/AC:L/PR:L/UI:N/S:C/C:H/I:N/A:N"
    assert cvss31.score(vector) == 7.7


def test_reports_that_exposed_the_bug():
    assert cvss31.score("AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N") == 6.5   # F57, was 7.0
    assert cvss31.score("AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N") == 7.5   # F71, was 8.1


def test_severity_bands():
    assert cvss31.severity(0.0) == "None"
    assert cvss31.severity(3.9) == "Low"
    assert cvss31.severity(4.0) == "Medium"
    assert cvss31.severity(6.9) == "Medium"
    assert cvss31.severity(7.0) == "High"
    assert cvss31.severity(8.9) == "High"
    assert cvss31.severity(9.0) == "Critical"
    assert cvss31.severity(10.0) == "Critical"


def test_cross_check_reference_library_when_available():
    try:
        from cvss import CVSS3
    except ImportError:
        return
    for vector, expected, _band in cvss31.REFERENCE:
        got = CVSS3("CVSS:3.1/" + vector).scores()[0]
        assert abs(got - expected) < 0.05, vector
        assert abs(cvss31.score(vector) - expected) < 0.05, vector

"""Unit tests for the scope enforcement core.

scope_check.evaluate is the deterministic gate that decides whether a URL is
in scope. These tests lock down the behaviour the engine relies on: exact
matches, wildcards, CIDR, path rules, deny-wins and default-deny. If any of
these regress, an out-of-scope request could slip through.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import scope_check  # noqa: E402


def _scope(in_scope=None, out_of_scope=None):
    return {"in_scope": in_scope or [], "out_of_scope": out_of_scope or []}


# --- exact host -----------------------------------------------------------

def test_exact_host_allowed():
    ok, _ = scope_check.evaluate(_scope(["example.com"]), "https://example.com/x")
    assert ok is True


def test_exact_host_denied_for_other():
    ok, _ = scope_check.evaluate(_scope(["example.com"]), "https://other.com/")
    assert ok is False


# --- wildcards ------------------------------------------------------------

def test_single_wildcard_matches_subdomain_not_base():
    scope = _scope(["*.example.com"])
    assert scope_check.evaluate(scope, "https://sub.example.com")[0] is True
    assert scope_check.evaluate(scope, "https://example.com")[0] is False


def test_double_wildcard_matches_base_and_subdomain():
    scope = _scope(["**.example.com"])
    assert scope_check.evaluate(scope, "https://example.com")[0] is True
    assert scope_check.evaluate(scope, "https://sub.example.com")[0] is True


def test_fnmatch_wildcard():
    scope = _scope(["*.example.com"])
    assert scope_check.evaluate(scope, "https://api.example.com")[0] is True


# --- CIDR -----------------------------------------------------------------

def test_cidr_in_range():
    assert scope_check.evaluate(_scope(["10.0.0.0/8"]), "http://10.1.2.3/")[0] is True


def test_cidr_out_of_range():
    assert scope_check.evaluate(_scope(["10.0.0.0/8"]), "http://11.1.2.3/")[0] is False


# --- path rules -----------------------------------------------------------

def test_path_rule_denies_matching_path():
    scope = _scope(["example.com"], ["example.com/portal/*"])
    assert scope_check.evaluate(scope, "https://example.com/portal/x")[0] is False


def test_path_rule_allows_other_path():
    scope = _scope(["example.com"], ["example.com/portal/*"])
    assert scope_check.evaluate(scope, "https://example.com/other")[0] is True


# --- deny wins ------------------------------------------------------------

def test_deny_wins_over_in_scope():
    scope = _scope(["*.example.com"], ["api.example.com"])
    assert scope_check.evaluate(scope, "https://api.example.com")[0] is False


def test_deny_wins_even_when_in_scope_exact():
    scope = _scope(["example.com"], ["example.com"])
    assert scope_check.evaluate(scope, "https://example.com/")[0] is False


# --- default deny ---------------------------------------------------------

def test_default_deny_when_no_rule_matches():
    ok, reason = scope_check.evaluate(_scope(["example.com"]), "https://nope.org/")
    assert ok is False
    assert "default deny" in reason


def test_empty_scope_denies_everything():
    assert scope_check.evaluate(_scope(), "https://example.com")[0] is False


# --- scheme in rule -------------------------------------------------------

def test_rule_with_scheme_matches():
    scope = _scope(["https://example.com"])
    assert scope_check.evaluate(scope, "https://example.com/x")[0] is True


# --- match_rule edge cases ------------------------------------------------

def test_invalid_regex_is_false_not_crash():
    assert scope_check.match_rule("/[unclosed/", "https://example.com") is False


def test_clean_rule_strips_whitespace():
    assert scope_check.match_rule("  example.com  ", "https://example.com/") is True

def test_deny_cidr_wins_over_in_scope_cidr():
    # An in-scope /8 must not re-allow a denied /16 inside it.
    scope = _scope(["10.0.0.0/8"], ["10.1.0.0/16"])
    assert scope_check.evaluate(scope, "http://10.2.3.4/")[0] is True
    assert scope_check.evaluate(scope, "http://10.1.2.3/")[0] is False

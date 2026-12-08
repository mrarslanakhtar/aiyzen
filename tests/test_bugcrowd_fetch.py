"""Unit tests for bugcrowd_fetch.py parsing logic.

The network fetch is not tested (it needs a live token); the deterministic
parsing that turns a Hacker API scope/brief into scope.json + scope.md is.
If these regress, a fetched scope could silently mis-enforce or lose targets.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

import bugcrowd_fetch as bf  # noqa: E402


# --- clean ---------------------------------------------------------------

def test_clean_collapses_whitespace():
    assert bf.clean("  a   b\tc\n ") == "a b c"


def test_clean_none():
    assert bf.clean(None) == ""


# --- is_http_target ------------------------------------------------------

def test_http_targets():
    assert bf.is_http_target("https://x.com/") is True
    assert bf.is_http_target("http://x.com") is True
    assert bf.is_http_target("*.optus.com.au") is True
    assert bf.is_http_target("1.2.3.4") is True
    assert bf.is_http_target("1.2.3.0/24") is True
    assert bf.is_http_target("host.example.com") is True


def test_non_http_targets():
    assert bf.is_http_target("Optus Android Application") is False
    assert bf.is_http_target("FM - EFRAMS") is False
    assert bf.is_http_target("Prepaid Activation") is False
    assert bf.is_http_target("") is False
    assert bf.is_http_target(None) is False


def test_is_http_target_strips_whitespace():
    assert bf.is_http_target("  203.13.125.32/27 ") is True


# --- reward_str ----------------------------------------------------------

def test_reward_str():
    rr = {"p1": {"min_cents": 420000, "max_cents": 500000}}
    assert bf.reward_str(rr) == "P1 $4,200-$5,000"


def test_reward_str_empty():
    assert bf.reward_str(None) == ""
    assert bf.reward_str({}) == ""


# --- build_scope_json ----------------------------------------------------

def _sample_scope():
    return {
        "engagement_id": "abc",
        "vrt_version": "1.19.1",
        "last_updated_at": "2026-11-12T03:47:12Z",
        "in_scope": [
            {"type": "website", "value": " *.optus.com.au "},
            {"type": "website", "value": "*.optus.com.au"},  # dup after strip
            {"type": "network", "value": "203.13.127.0/24"},
            {"type": "android", "value": "Optus Android Application"},
        ],
        "out_of_scope": [{"type": "website", "value": "brand.optus.com.au"}],
        "vrt_exclusions": ["dos"],
    }


def test_build_scope_json_dedupes_and_cleans():
    sj = bf.build_scope_json(_sample_scope(), {}, "optus")
    assert sj["name"] == "optus"
    # duplicate "*.optus.com.au" (with/without spaces) collapses to one
    assert sj["in_scope"].count("*.optus.com.au") == 1
    assert "203.13.127.0/24" in sj["in_scope"]
    assert sj["out_of_scope"] == ["brand.optus.com.au"]
    assert sj["excluded_classes"] == ["dos"]


def test_build_scope_json_seeds_are_plain_https():
    sj = bf.build_scope_json(_sample_scope(), {}, "optus")
    # no https URL in the sample, so seeds empty; wildcard excluded
    assert sj["seeds"] == []


def test_build_scope_json_seeds_exclude_wildcards():
    scope = _sample_scope()
    scope["in_scope"].append({"type": "website", "value": "https://www.optus.com.au/"})
    scope["in_scope"].append({"type": "website", "value": "*.wild.com"})
    sj = bf.build_scope_json(scope, {}, "optus")
    assert "https://www.optus.com.au/" in sj["seeds"]
    assert "*.wild.com" not in sj["seeds"]


def test_build_scope_json_source_metadata():
    sj = bf.build_scope_json(_sample_scope(), {"published_at": "2026-11-12T03:47:12Z"}, "optus")
    assert sj["_source"]["api"] == "bugcrowd-hacker-api"
    assert sj["_source"]["engagement_id"] == "abc"
    assert sj["_source"]["vrt_version"] == "1.19.1"
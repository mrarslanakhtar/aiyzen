#!/usr/bin/env bash
# Fast local gate before a push: catches the failures that would email from CI.
# Escape hatch: AIYZEN_SKIP_TESTS=1 git push ...
set -u
[ "${AIYZEN_SKIP_TESTS:-0}" = "1" ] && { echo "pre-push: skipped (AIYZEN_SKIP_TESTS=1)"; exit 0; }
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 0
fail=0
run() { if ! out=$("$@" 2>&1); then echo "pre-push FAIL: $*"; echo "$out" | tail -8; fail=1; fi; }
run python3 scripts/check_naming_drift.py
run python3 scripts/harmonize_skills.py --check
run bash -c 'python3 -m py_compile aiyzen/*.py scripts/*.py'
run python3 -m pytest tests/ -q -x
[ "$fail" = 0 ] && echo "pre-push: ok"
exit "$fail"

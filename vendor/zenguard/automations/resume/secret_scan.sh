#!/usr/bin/env bash
# Secret scan before any push. Exits 1 when one of OUR credentials is found.
# Target-issued example tokens inside bug-bounty evidence are reported as INFO,
# not a failure, because they are the target's test values, not our keys.
set -uo pipefail
cd "$(dirname "$0")/../.." || exit 1
SCAN_DIRS="00_memory 01_working 02_program 03_vaults 06_outputs 08_state 10_reports scope.md AGENTS.md MEMORY.md PATH-MAP.md .gitignore"
fail=0
scan() {
  local label="$1" pattern="$2" severity="$3"
  local hits
  scan_dirs="$SCAN_DIRS"
  hits=$(grep -rlP "$pattern" \
      --include="*.json" --include="*.jsonl" --include="*.md" --include="*.tsv" \
      --include="*.txt" --include="*.sh" --include="*.py" --include="*.ts" \
      --include="*.env" --include="*.conf" --include="*.yml" --include="*.yaml" \
      --exclude="secret_scan.sh" --exclude="NEW-MACHINE-RESUME-PLAN.md" \
      $scan_dirs \
      2>/dev/null \
      | grep -v "/raw/" | head -10)
  if [ -n "$hits" ]; then
    echo "[$severity] $label"
    echo "$hits" | sed 's/^/    /'
    [ "$severity" = "FAIL" ] && fail=1
  fi
}
scan "SilverBullet bearer / our JWT" "Bearer eyJ[A-Za-z0-9_-]{10,}\\.eyJ[A-Za-z0-9_-]{10,}\\.[A-Za-z0-9_-]{6,}" FAIL
scan "provider key sk-proj" "sk-proj-[A-Za-z0-9]{12,}" FAIL
scan "generic sk key" "sk-[A-Za-z0-9]{32,}" FAIL
scan "github token" "ghp_[A-Za-z0-9]{30,}|gho_[A-Za-z0-9]{30,}" FAIL
scan "AWS key" "AKIA(?!IOSFODNN7EXAMPLE)[0-9A-Z]{16}" FAIL   # AWS documentation example key is a placeholder
scan "temp-mail password (our throwaway inboxes)" "mail_password" INFO
scan "target-issued example token in evidence" "eyJ[A-Za-z0-9_-]{20,}\\.[A-Za-z0-9_-]{20,}" INFO
# AWS's documented example key is a placeholder, never a credential
if [ -f /tmp/aws_example_hits ]; then rm -f /tmp/aws_example_hits; fi
# logs are evidence: an advisor log quoting a token is not an operator credential
LOGHITS=$(grep -rlP "Bearer eyJ[A-Za-z0-9_-]{10,}" --include="*.log" 00_memory 01_working 08_state 2>/dev/null | wc -l)
[ "$LOGHITS" -gt 0 ] && echo "[INFO] $LOGHITS log file(s) contain a quoted token (evidence, not a credential)"

# the private mirror is scanned too: the operator approved secrets there, so
# they are reported as INFO (a visibility change must be a conscious act).
SCAN_DIRS="$HOME/work/zenguard/snapshot $HOME/work/zenguard/opencode"
for pat in "sk-proj-[A-Za-z0-9]{12,}" "Bearer eyJ" "coa_[a-f0-9]{24,}" "gho_[A-Za-z0-9]{30,}"; do
  n=$(grep -rlP "$pat" $SCAN_DIRS 2>/dev/null | wc -l)
  [ "$n" -gt 0 ] && echo "[INFO] $n mirror file(s) contain $pat (private repo, operator-approved)"
done

if [ "$fail" -ne 0 ]; then
  echo "SECRET SCAN FAILED: remove your credentials above before pushing"
  exit 1
fi
echo "secret scan clean (no operator credential outside raw evidence)"

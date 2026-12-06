#!/usr/bin/env bash
# campaign-shard.sh — drive 10 skills over thousands of hosts without
# stuffing them into one model context.
#
# The rule: shell does volume, the model does judgment.
#   probe  : deterministic, no LLM. Every host gets liveness + tech + title.
#   triage : rank hosts by signals (login/api/swagger/dev), pick deep targets.
#   agent  : one fresh OpenCode session per shard of deep hosts (triaged subset).
#   agent-all : same, but EVERY host in hosts.txt — no triage shortcut.
#   status : campaign coverage from state files.
#
# Usage: campaign-shard.sh <probe|triage|agent|status> <target.tld> [shard=25] [dry]
set -u
MODE=${1:-status}
T=${2:-}
SHARD=${3:-25}
DRY=${4:-}
O="$HOME/recon/$T"

die(){ echo "usage: $0 <probe|triage|agent|agent-all|status> <target.tld> [shard=25] [dry]" >&2; exit 1; }
[ -n "$T" ] || die
mkdir -p "$O/shards" "$O/state"

case "$MODE" in
probe)
  # T0/T1: all hosts, cheap, parallel-safe. No model.
  [ -s "$O/hosts.txt" ] || { echo "missing $O/hosts.txt (run asset-harvest first)" >&2; exit 1; }
  sort -u "$O/hosts.txt" -o "$O/hosts.txt"
  split -l "$SHARD" -d --additional-suffix=.txt "$O/hosts.txt" "$O/shards/batch_"
  for f in "$O"/shards/batch_*.txt; do
    out="${f%.txt}.httpx"
    [ -s "$out" ] && continue            # resumable
    if [ -n "$DRY" ]; then echo "would: httpx -l $f -sc -title -td -silent -o $out"; continue; fi
    httpx -l "$f" -sc -title -td -silent -o "$out"
    echo "$(date -Is) probe $(basename "$f") $(wc -l < "$out")" >> "$O/state/campaign.log"
  done
  ;;
triage)
  # Rank deep candidates: 200 + interesting title/path. Everything else is noise.
  : > "$O/deep.txt"
  cat "$O"/shards/batch_*.httpx 2>/dev/null \
    | grep -E '\[200\]' \
    | grep -iE 'login|admin|api|swagger|graphql|dashboard|portal|dev|stage|test|jenkins|gitlab|jira|confluence|upload|internal' \
    | awk '{print $1}' | sed -E 's#^https?://##; s#[:/].*##' | sort -u > "$O/deep.txt"
  echo "deep candidates: $(wc -l < "$O/deep.txt") of $(wc -l < "$O/hosts.txt")"
  echo "every host is still covered by probe; only this subset gets model time."
  ;;
agent|agent-all)
  # T2: skill-driven deep pass, one session per shard, resumable via marker files.
  if [ "$MODE" = agent-all ]; then SRC="$O/hosts.txt"; PRE=all; else SRC="$O/deep.txt"; PRE=deep; fi
  [ -s "$SRC" ] || { echo "missing $SRC (run $([ "$PRE" = deep ] && echo triage || echo asset-harvest) first)" >&2; exit 1; }
  split -l "$SHARD" -d --additional-suffix=.txt "$SRC" "$O/shards/${PRE}_"
  for f in "$O"/shards/${PRE}_*.txt; do
    mark="${f%.txt}.done"
    [ -e "$mark" ] && continue
    prompt="Use the expansion-loop skill, then url-js-harvest, js-endpoint-mining, js-deobfuscation and info-disclosure.
Target: $T. Host list for THIS session: $f (read the file; never paste it into chat).
Requirements: loop over every host in the file; per host run the 12-cell matrix where credentials exist, otherwise mark n/a with a reason.
Write: $O/urls/, $O/mine/, $O/disclosure/, and append to $O/state/loop.jsonl and $O/state/gaps.tsv.
Do not stop at the apex. Do not report without a request/response pair."
    if [ -n "$DRY" ]; then echo "would: opencode run --agent build \"${prompt:0:120}...\""; continue; fi
    opencode run --agent build "$prompt" && touch "$mark"
  done
  ;;
status)
  printf 'hosts=%s probed=%s deep=%s deep_done=%s\n' \
    "$(wc -l < "$O/hosts.txt" 2>/dev/null || echo 0)" \
    "$(cat "$O"/shards/*.httpx 2>/dev/null | wc -l)" \
    "$(wc -l < "$O/deep.txt" 2>/dev/null || echo 0)" \
    "$(ls "$O"/shards/*.done 2>/dev/null | wc -l)"
  awk -F'\t' '$2=="pending"' "$O/state/gaps.tsv" 2>/dev/null | wc -l | xargs printf 'gaps_pending=%s\n'
  ;;
*) die ;;
esac

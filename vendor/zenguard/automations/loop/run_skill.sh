#!/usr/bin/env bash
# Run ONE recon skill headless for the taps_im campaign, on the next working
# model from the rotation pool, with a bounded fallback on launch failure.
# usage: run_skill.sh <skill> [model|auto] [round]
set -uo pipefail
. "$(dirname "$0")/../lib/lib.sh" 2>/dev/null || true

CAMP="${AIYZEN_CAMPAIGN:-/path/to/campaign}"
TARGET="${AIYZEN_TARGET:-$(basename "$CAMP")}"
# respect the operator pause and the disk guard (CAMP is resolved above)
[ -f "$CAMP/state/PAUSE_TESTING" ] || [ -f "$CAMP/state/PAUSE_MATRIX" ] && { echo "paused: PAUSE_TESTING/PAUSE_MATRIX present" >&2; exit 75; }
FREE_GB=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc '0-9'); [ "${FREE_GB:-99}" -lt 5 ] && { echo "disk guard: ${FREE_GB}G free" >&2; exit 75; }
AIYZEN=$HOME/.aiyzen
ROT="$CAMP/01_working/loop/model_rotation.py"
SKILL="${1:?skill}"
MODEL="${2:-auto}"
ROUND="${3:-1}"
mkdir -p "$CAMP/00_memory/loop"


next_model() {
  python3 "$ROT" next --lane general --batch "round$ROUND"
}

attempt=0
while [ "$attempt" -lt 3 ]; do
  attempt=$((attempt + 1))
  if [ "$MODEL" = "auto" ] || [ -z "$MODEL" ]; then
    MODEL=$(next_model) || {
      echo "no fresh working model; probing the pool once" >&2
      flock -w 300 "$CAMP/00_memory/loop/probe.lock" python3 "$ROT" probe --workers 2 --timeout 150 >/dev/null 2>&1 || true
      MODEL=$(next_model) || { echo "no working model left in the pool" >&2; exit 2; }
    }
  fi
  if ! python3 "$ROT" allowed --model "$MODEL" >/dev/null 2>&1; then
    echo "refused non-free model: $MODEL (the rule is free only: the ranked allowlist in model_rotation.py)" >&2
    MODEL=auto
    continue
  fi
  OUT="$CAMP/state/tests/matrix/$(echo "$MODEL" | tr "/: " "___")/$SKILL"
  mkdir -p "$OUT/raw"
PROMPT=$(cat <<EOF
You are a recon worker on the AIYZEN campaign at $CAMP (round $ROUND).
1. Read $CAMP/AGENTS.md and $CAMP/01_working/recon-brief.md and obey them: RECON ONLY, 1 request/second per host, scope state/scope.json, disk-first.
POLICY FIRST: read the program's verbatim policy copy - the exact PDF/text the operator was given, never a summary ($CAMP/02_scope/ plus $CAMP/state/scope.json). List the program's reward anchors / paid categories and test those anchors and their assets FIRST. In ARTEX tasks the reward-anchor goals carry the marker [URGENT] - find them (GET /api/tasks/<ID>/goals) and pursue them urgently before everything else.
2. Load and execute the skill $AIYZEN/skills/$SKILL/SKILL.md for target $TARGET. Use the seed data already on disk (state/live.txt, state/httpx.jsonl, urls/subs_all.txt, recon/ledger.tsv).
3. Write $OUT/report.md, $OUT/report.json and every raw response/download under $OUT/raw/ BEFORE finishing, then append leads to $OUT/leads.jsonl.
4. Finish with: aiyzen-hub feed $TARGET ; python3 $AIYZEN/scripts/skill_sync.py --target $TARGET
5. Do not exploit, do not brute force, do not run intrusive scanners, never file or send anything.
Return a terse summary of what you found and the top leads with next_skill.
EOF
)

  LOG="$CAMP/00_memory/loop/${ROUND}-${SKILL}.log"
  OFFSET=$(wc -l < "$LOG" 2>/dev/null || echo 0)
  ATTEMPT_STARTED=$(date +%s)
  MAT="$CAMP/01_working/loop/recon_matrix.py"
  MARKED=0
  trap '[ "$MARKED" = 1 ] || python3 "$MAT" mark --skill "'"$SKILL"'" --model "'"$MODEL"'" --status failed --reason "run_skill exited without a landing" >/dev/null 2>&1; MARKED=1' EXIT
  python3 "$MAT" mark --skill "$SKILL" --model "$MODEL" --status running --owner run_skill >/dev/null 2>&1 || true
  {
    echo "=== $(date -Is) skill=$SKILL model=$MODEL round=$ROUND attempt=$attempt ==="
    AIYZEN_NO_FALLBACK=1 timeout 2700 "${OPENCODE_BIN:-$HOME/.opencode/bin/opencode}" run --standalone --agent build --model "$MODEL" --auto \
        --title "$TARGET recon r$ROUND $SKILL" "$PROMPT" 2>&1
    rc=$?
    echo "=== exit=$rc $(date -Is) ==="
  } >>"$LOG"
  ART=0
  STARTED=$ATTEMPT_STARTED
  if [ -f "$OUT/report.md" ] && [ "$(stat -c %s "$OUT/report.md")" -ge 200 ] && [ "$(stat -c %Y "$OUT/report.md")" -ge "$STARTED" ] \
     && python3 -c "import json,sys,os;d=json.load(open(sys.argv[1]));sys.exit(0 if d and os.path.getmtime(sys.argv[1])>=int(sys.argv[2]) else 1)" "$OUT/report.json" "$STARTED" 2>/dev/null; then
    ART=1
  fi
  if [ "$rc" -eq 0 ] && [ "$ART" -eq 1 ] && ! grep -qiE "free usage limit|rate.?limit|maintenance_mode|go is active|switch to an opencode go model|provider blocked|Error: " <(tail -n +$((OFFSET+1)) "$LOG"); then
    python3 "$MAT" mark --skill "$SKILL" --model "$MODEL" --status done --rc "$rc" >/dev/null 2>&1 || true
    MARKED=1
    break
  fi
  python3 "$MAT" mark --skill "$SKILL" --model "$MODEL" --status failed --rc "$rc" --reason "launch rc=$rc (limit or error)" >/dev/null 2>&1 || true
  MARKED=1
  echo "launch on $MODEL failed (rc=$rc); rotating to the next working model" >&2
  python3 "$ROT" penalize --model "$MODEL" --seconds 1800 --reason "launch failed rc=$rc" >/dev/null 2>&1 || true
  MODEL=auto
done

if [ "${rc:-1}" -ne 0 ] || [ "${ART:-0}" -ne 1 ]; then
  echo "run_skill: $SKILL did not complete after $attempt attempts (rc=${rc:-?}, artifact=$ART)" >&2
  exit 1
fi

# landing gates (never fatal for the next skill)
python3 "$AIYZEN/scripts/skill_sync.py" --target "$TARGET" >>"$LOG" 2>&1 || true
python3 "$AIYZEN/scripts/vault_guard.py" --cwd "$CAMP" >>"$LOG" 2>&1 || true

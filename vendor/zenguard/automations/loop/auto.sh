#!/usr/bin/env bash
# Human-less recon loop for taps_im: 3 rounds, free-first model rotation.
# Every skill runs disk-first; each round closes with hub feed, lead categorisation,
# the loop monitor and the deterministic round audit.
#
# usage: auto.sh [start_round] [end_round]
set -uo pipefail
. "$(dirname "$0")/../lib/lib.sh" 2>/dev/null || true

# respect the operator pause and the disk guard

CAMP="${AIYZEN_CAMPAIGN:-/path/to/campaign}"
# respect the operator pause and the disk guard
[ -f "$CAMP/state/PAUSE_TESTING" ] || [ -f "$CAMP/state/PAUSE_MATRIX" ] && { echo "paused: PAUSE_TESTING/PAUSE_MATRIX present" >&2; exit 0; }
FREE_GB=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc '0-9'); [ "${FREE_GB:-99}" -lt 5 ] && { echo "disk guard: ${FREE_GB}G free" >&2; exit 0; }
AIYZEN=$HOME/.aiyzen
T="${AIYZEN_TARGET:-$(basename "$CAMP")}"
BASE="${AIYZEN_BASE:-$HOME/work}"
LOGDIR="$CAMP/00_memory/loop"
MAT="$CAMP/01_working/loop/recon_matrix.py"
mkdir -p "$LOGDIR"

START="${1:-1}"
END="${2:-3}"

# Rotation is owned by model_rotation.py: it only hands out models that were
# probed and answered, round-robin, max 2 workers per model, max 5 in parallel.
ROT="$CAMP/01_working/loop/model_rotation.py"

cd "$CAMP" || exit 1

log() { echo "[$(date -Is)] $*" | tee -a "$LOGDIR/auto.log"; }


# One runner per campaign: do not double-dispatch with recon_matrix.py
if [ "${FORCE_MATRIX:-0}" != "1" ] && [ -f state/recon_matrix.json ] && \
   python3 -c "import json,sys; d=json.load(open('state/recon_matrix.json')); sys.exit(0 if any(r.get('status') in ('pending','running') for s in d.get('skills',[]) for r in d['matrix'].get(s,{}).values()) else 1)" 2>/dev/null; then
  if ! pgrep -f "recon_matrix.py run --foreground" >/dev/null; then
    log "matrix has pending cells and no runner: starting recon_matrix.py"
    python3 "$MAT" run >>"$LOGDIR/auto.log" 2>&1 || true
  fi
  log "recon_matrix.py is the active runner for this campaign; auto.sh will not double-dispatch."
  log "Use: recon_matrix.py run (detached) or launch matrix cells as TUI subagents. FORCE_MATRIX=1 overrides."
  exit 0
fi


# 0. preflight: scope contract, vault freshness, brain DB
SEED=$(python3 -c "import json;d=json.load(open('state/scope.json'));print((d.get('seeds') or d.get('in_scope') or ['https://example.com'])[0])" 2>/dev/null || echo https://example.com)
python3 "$AIYZEN/scripts/scope_check.py" check "$SEED" --scope state/scope.json >>"$LOGDIR/auto.log" 2>&1 \
  || { log "SCOPE CHECK FAILED - stop"; exit 1; }
python3 "$AIYZEN/scripts/hub_feeder.py" --target "$T" --base "$BASE" --ensure >>"$LOGDIR/auto.log" 2>&1 || true
python3 "$AIYZEN/scripts/vault_guard.py" --cwd "$CAMP" >>"$LOGDIR/auto.log" 2>&1 || true

for ROUND in $(seq "$START" "$END"); do
  MODEL="auto"
  log "ROUND $ROUND model=$MODEL"

  # 1. what does the engine want in this round
  NEXT=$(python3 "$AIYZEN/scripts/category_loop.py" next --target "$T" --base "$BASE" 2>>"$LOGDIR/auto.log")
  echo "$NEXT" > "$LOGDIR/next-r${ROUND}.json"
  ACTION=$(python3 -c 'import json,sys;print(json.load(sys.stdin).get("action",""))' <<<"$NEXT" 2>/dev/null)

  if [[ "$ACTION" == "next_round" ]]; then
    log "engine advanced the round itself: $NEXT"
    NEXT=$(python3 "$AIYZEN/scripts/category_loop.py" next --target "$T" --base "$BASE" 2>>"$LOGDIR/auto.log")
    echo "$NEXT" > "$LOGDIR/next-r${ROUND}.json"
    ACTION=$(python3 -c 'import json,sys;print(json.load(sys.stdin).get("action",""))' <<<"$NEXT" 2>/dev/null)
  fi

  if [[ "$ACTION" != "launch_parallel" ]]; then
    log "round $ROUND produced no launch batch ($ACTION) - honouring the engine: $(head -c 400 <<<"$NEXT")"
    break
  fi

  # 2. expand batches into skill|model lines, keep 2 skills per worker, 5 pairs in parallel
  JOBS="$LOGDIR/jobs-r${ROUND}.tsv"
  : >"$JOBS"
  python3 - "$NEXT" "$MODEL" >>"$JOBS" <<'PY'
import json,sys
d=json.loads(sys.argv[1]); fallback=sys.argv[2]
for b in d.get("batches",[]):
    model=b.get("model") or fallback
    # only launch models this machine actually serves
    if not model.startswith(("tokenrouter/","coarena/","opencode-go/","opencode/","subq/")):
        model=fallback
    for s in b.get("skills",[]):
        print(f"{s}\t{model}")
PY
  [[ -s "$JOBS" ]] || { log "no jobs for round $ROUND - breaking"; break; }
  log "dispatching $(wc -l <"$JOBS") skills for round $ROUND"

  # 3. run skills in bounded parallel (5 at a time, matching the subagent cap)
  while IFS=$'\t' read -r skill model; do
    echo "$skill $model"
  done <"$JOBS" | xargs -r -P5 -n2 bash -c 'bash "$0" "$1" "$2" "'"$ROUND"'"' "$CAMP/01_working/loop/run_skill.sh"
  BATCH_RC=$?
  if [ "$BATCH_RC" -ne 0 ]; then
    log "batch failed rc=$BATCH_RC: NOT advancing the engine (re-dispatch next round)"
    python3 "$MAT" recover >>"$LOGDIR/auto.log" 2>&1 || true
    continue
  fi

  # 4. landing gates
  python3 "$AIYZEN/scripts/recon_ledger.py" --target "$T" --base "$BASE" >>"$LOGDIR/auto.log" 2>&1 || true
  python3 "$AIYZEN/scripts/asset_graph.py" --target "$T" --base "$BASE" >>"$LOGDIR/auto.log" 2>&1 || true
  aiyzen-hub feed "$T" >>"$LOGDIR/auto.log" 2>&1 || python3 "$AIYZEN/scripts/hub_all.py" --target "$T" --base "$BASE" >>"$LOGDIR/auto.log" 2>&1 || true
  python3 "$AIYZEN/scripts/lead_categorizer.py" --target "$T" --base "$BASE" >>"$LOGDIR/auto.log" 2>&1 || true
  python3 "$AIYZEN/scripts/hub_store.py" --target "$T" --base "$BASE" >>"$LOGDIR/auto.log" 2>&1 || true
  python3 "$AIYZEN/scripts/round_audit.py" --target "$T" --round "$ROUND" --base "$BASE" >>"$LOGDIR/auto.log" 2>&1 || true
  python3 "$AIYZEN/scripts/direction_note.py" --target "$T" --base "$BASE" "round $ROUND recon closed; models rotated; audit written" >>"$LOGDIR/auto.log" 2>&1 || true

  if ! python3 "$AIYZEN/scripts/loop_monitor.py" --target "$T" --base "$BASE" >>"$LOGDIR/auto.log" 2>&1; then
    log "LOOP MONITOR ANOMALY at round $ROUND - see $LOGDIR/auto.log and fix the hint before continuing"
    log "the loop pauses here on purpose: a broken heart must not feed the brain"
    exit 1
  fi

  # 5. tell the engine the batch landed (record the skill that actually ran)
  FIRST_SKILL=$(head -1 "$JOBS" | cut -f1)
  python3 "$AIYZEN/scripts/category_loop.py" advance --target "$T" --base "$BASE" \
      --skill "$FIRST_SKILL" --result recon_done >>"$LOGDIR/auto.log" 2>&1 || true
  log "round $ROUND landed"
done

# 6. close recon: brief + coverage audit, then stop for the operator/ARTEX handover
python3 "$AIYZEN/scripts/category_loop.py" brief --target "$T" --base "$BASE" >>"$LOGDIR/auto.log" 2>&1 || true
python3 "$AIYZEN/scripts/hub_store.py" --target "$T" --base "$BASE" --top >>"$LOGDIR/auto.log" 2>&1 || true
log "recon loop finished; handover: bash 01_working/loop/handover_artex.sh"

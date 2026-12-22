#!/usr/bin/env bash
# finalize.sh - the human-less tail of the recon run.
#
# Waits until the matrix is terminal, then:
#   1. verifies the evidence (done cells really have report artifacts)
#   2. runs a final synchronous hub feed and requires it to be clean
#   3. checksum diff against the baseline taken before the run
#   4. SubQ + DeepSeek advisors in parallel on the diff (bounded, rc checked)
#   5. one merged briefing with the final numbers
#   6. writes REVIEW_READY.json (machine readable) and stops for the operator
#
# It never tests further, never contacts ARTEX and never submits anything.
# Singleton (flock); cron `ensure` keeps exactly one watcher alive.
set -uo pipefail

CAMP="${AIYZEN_CAMPAIGN:-$HOME/work/taps_im}"
TARGET="${AIYZEN_TARGET:-$(basename "$CAMP")}"
AIYZEN=$HOME/.aiyzen
OPENCODE=$HOME/.opencode/bin/opencode
HUB=$HOME/.local/bin/aiyzen-hub
cd "$CAMP" || exit 1

if [ -f state/STALLED.json ] && [ "${FORCE_FINALIZE:-0}" != "1" ]; then
  echo "STALLED verdict already present; not resuming (FORCE_FINALIZE=1 overrides)."
  exit 0
fi

case "${1:-}" in
  --ensure)
    if [ -f state/REVIEW_READY.json ]; then
      OLD_SIG=$(python3 -c "import json;print(json.load(open('state/REVIEW_READY.json')).get('matrix_sig',''))" 2>/dev/null || echo "")
      NEW_SIG=$(python3 -c "import json,hashlib;d=json.load(open('state/recon_matrix.json'));print(hashlib.sha256(json.dumps(sorted((s,m,r.get('status')) for s in d['skills'] for m,r in d['matrix'][s].items())).encode()).hexdigest()[:16])" 2>/dev/null || echo "")
      if [ -n "$OLD_SIG" ] && [ "$OLD_SIG" = "$NEW_SIG" ]; then
        exit 0
      elif [ -n "$OLD_SIG" ]; then
        mv state/REVIEW_READY.json 09_archives/REVIEW_READY-stale-$(date +%s).json
      else
        exit 0
      fi
    fi
    # a running watcher with older code must be replaced, not trusted
    if [ -f state/finalize.pid ] && kill -0 "$(cut -d' ' -f1 state/finalize.pid)" 2>/dev/null \
       && grep -q "finalize.sh" "/proc/$(cut -d' ' -f1 state/finalize.pid)/cmdline" 2>/dev/null; then
      started=$(cut -d' ' -f2 state/finalize.pid)
      if [ "$(stat -c %Y "$0")" -gt "${started:-0}" ]; then
        _fp=$(cut -d' ' -f1 state/finalize.pid)
        if grep -q "finalize.sh" "/proc/$_fp/cmdline" 2>/dev/null; then kill "$_fp" 2>/dev/null; sleep 3; fi
      else
        exit 0
      fi
    fi
    if [ -f state/REVIEW_BLOCKED.json ] && [ $(( $(date +%s) - $(stat -c %Y state/REVIEW_BLOCKED.json) )) -lt 21600 ]; then
      exit 0  # blocked recently: do not burn advisors again, retry after 6h
    fi
    if flock -n state/finalize.lock true 2>/dev/null; then
      setsid nohup bash "$0" >> 00_memory/loop/finalize.log 2>&1 &
      echo "finalize watcher started"
    else
      echo "finalize watcher already running"
    fi
    exit 0
    ;;
esac

exec 8>state/finalize.lock
flock -n 8 || { echo "another finalize run holds the lock"; exit 0; }
echo "$$ $(date +%s)" > state/finalize.pid
trap 'rm -f state/finalize.pid state/FINAL_FEED' EXIT

TS=$(date +%Y%m%d-%H%M)
OUT="$CAMP/06_outputs/final-run-$TS"
# while paused the watcher only waits: no empty run dirs every tick
if [ ! -f state/PAUSE_MATRIX ] && [ ! -f state/PAUSE_TESTING ]; then mkdir -p "$OUT"; fi
LOG="$CAMP/00_memory/loop/finalize.log"
_alert() {
  python3 - "$CAMP" "$1" "$2" <<'PYA' 2>/dev/null || true
import sys
sys.path.insert(0, __import__("os").path.expanduser("~/.aiyzen/scripts"))
from alerts import alert
alert(sys.argv[1], sys.argv[2], sys.argv[3])
PYA
}

say() { echo "$(date -Is) $*"; }  # cron redirects to $LOG; tee doubled every line

say "finalize watcher started, output $OUT"

matrix_json() { python3 01_working/loop/recon_matrix.py status --json 2>/dev/null; }
counts() {
  matrix_json | python3 -c "
import json,sys
try: d=json.load(sys.stdin)
except Exception: print('0 0 1 0'); raise SystemExit
t=d['totals']; print(t['done'], t['failed'], t['running'], t['total'])"
}

# ---- 1. wait for the matrix, with a stall verdict instead of waiting forever ----
started_at=$(date +%s)
last_progress=$(date +%s)
last_terminal=-1
while true; do
  read -r DONE FAILED RUNNING TOTAL <<<"$(counts)"
  terminal=$((DONE + FAILED))
  if [ "$terminal" != "$last_terminal" ]; then
    last_terminal=$terminal; started_at=$(date +%s)
last_progress=$(date +%s)
  fi
  [ "${RUNNING:-1}" = "0" ] && [ "$terminal" -ge "${TOTAL:-1}" ] && [ "${TOTAL:-0}" -gt 0 ] && break
  if [ -f state/PAUSE_MATRIX ] || [ -f state/PAUSE_TESTING ]; then
    last_progress=$(date +%s)  # an operator pause is not a stall
  fi
  if [ $(( $(date +%s) - last_progress )) -gt 21600 ] && \
     { ! pgrep -f "recon_matrix.py run --foreground" >/dev/null || [ $(( $(date +%s) - started_at )) -gt 28800 ]; }; then
    echo "{\"decision\":\"stalled\",\"terminal\":$terminal,\"total\":$TOTAL,\"ts\":\"$(date -Is)\"}" > "$OUT/REVIEW_READY.json"
    cp "$OUT/REVIEW_READY.json" state/STALLED.json
    _alert STALLED "finalize: no progress for 6h, runner dead"
    say "STALLED: no progress for 6h and no runner; wrote $OUT/REVIEW_READY.json"
    exit 1
  fi
  sleep 600 8>&-
done
say "matrix terminal: done=$DONE failed=$FAILED total=$TOTAL"
mkdir -p "$OUT"   # created lazily: nothing to write while paused

# ---- 2. evidence check: a done cell must have its report artifacts ----
python3 01_working/loop/recon_matrix.py verify --out "$OUT/artifact-gaps.json"
MD_GAPS=$(python3 -c "import json;print(len(json.load(open('$OUT/artifact-gaps.json'))['done_cells_without_fresh_artifact']))")

# ---- 3. final synchronous hub feed (must be clean) ----
say "final hub feed (draining the feed daemon first)"
: > state/FINAL_FEED
python3 01_working/loop/feed_daemon.py --stop >> "$OUT/final-feed.log" 2>&1 || true
# the daemon may be inside a feed step of up to 1200 s: wait for it, do not race it
for i in $(seq 1 240); do
  pgrep -f "feed_daemon.py --daemon-inner" >/dev/null || break
  sleep 15 8>&-
done
pgrep -f "feed_daemon.py --daemon-inner" >/dev/null && { echo "feed daemon did not drain" >> "$OUT/final-feed.log"; }
python3 "$AIYZEN/scripts/skill_sync.py" --target "$TARGET" >> "$OUT/final-feed.log" 2>&1
SYNC_RC=$?
"$HUB" feed "$TARGET" >> "$OUT/final-feed.log" 2>&1
FEED_RC=$?
[ "$SYNC_RC" -ne 0 ] && FEED_RC=1
grep -qiE "error|traceback|skip concurrent feed|did not drain" "$OUT/final-feed.log" && FEED_RC=1
say "final feed rc=$FEED_RC (skill_sync rc=$SYNC_RC)"

# ---- 4. checksum diff ----
python3 01_working/loop/recon_matrix.py diff --json > "$OUT/checksum-diff.json" 2>"$OUT/diff.err"
python3 01_working/loop/recon_matrix.py diff > "$OUT/checksum-diff.txt" 2>>"$OUT/diff.err"
say "checksum diff written"

# ---- 5. advisors in parallel, bounded and rc checked ----
ADVISOR_MODEL=$(CAMP="$CAMP" python3 - <<'PYM' 2>/dev/null
import sys, os
sys.path.insert(0, os.path.join(os.environ.get("AIYZEN_CAMPAIGN", os.getcwd()), "01_working", "loop"))
import model_rotation as R
pool = R.load().get("models", {})
live = set(R.working(R.load()))
pref = ["opencode-go/deepseek-v4.1-flash",
        "tokenrouter/deepseek/deepseek-v4.1-flash-1017-free",
        "opencode/deepseek-v4.1-flash-free"]
print(next((m for m in pref if m in live), ""))
PYM
)
if [ -z "$ADVISOR_MODEL" ]; then
  say "no live DeepSeek lane: advisor skipped (green gate still decides)"
fi
say "advisor lane: $ADVISOR_MODEL"
PROMPT="Final advisor input for the $TARGET recon campaign. The attached file is the checksum diff of everything recon produced. Return: (1) the 10 strongest leads with the owning skill, (2) which are chainable or escalateable and what evidence is missing for each, (3) any surface that looks skipped or untested, (4) the single next move you would pick and why. Be concrete, cite host and path."
P1=""
R1=0
if [ -n "$ADVISOR_MODEL" ]; then ( exec 8>&-; AIYZEN_NO_FALLBACK=1 timeout 3600 "$OPENCODE" run --standalone --agent subq-advisor --model "$ADVISOR_MODEL" --auto --title "final advisor $TS" -f "$OUT/checksum-diff.txt" "$PROMPT" > "$OUT/advisor-deepseek.md" 2>&1 ) &
  P1=$!
  wait "$P1"; R1=$?
else
  echo "no live advisor lane: advisor skipped (recorded)" >> "$OUT/final-feed.log"
fi
R2=0
say "advisor finished: rc=$R1"
if [ -n "$ADVISOR_MODEL" ]; then [ -s "$OUT/advisor-deepseek.md" ] || R1=1; else ADVISOR_STATE=skipped; fi

# ---- 6. merged briefing + machine-readable verdict ----
python3 - "$OUT" "$DONE" "$FAILED" "$TOTAL" "$FEED_RC" "$MD_GAPS" "$R1" "$TARGET" <<'PY'
import json, os, subprocess, sys
out, done, failed, total, feed_rc, md_gaps, r1 = sys.argv[1], *map(int, sys.argv[2:8])
target = sys.argv[8]
def run(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=900).stdout.strip()
    except Exception as e:
        return f"error: {e}"
graph = run("python3", os.path.expanduser("~/.aiyzen/scripts/vault_graph.py"), "--vault",
            "03_vaults/" + target + "_obsidian_vault", "--check")
def count(p):
    try: return sum(1 for _ in open(p))
    except OSError: return 0
diff = json.load(open(os.path.join(out, "checksum-diff.json")))
blockers = []
if done == 0: blockers.append("every cell failed or none ran")
if md_gaps: blockers.append(f"{md_gaps} done cell(s) without report.md")
if feed_rc != 0: blockers.append(f"final hub feed rc={feed_rc}")
if r1: blockers.append(f"advisor failed: rc={r1}")
# a failed cell with NO reason is a blocker: we cannot say what happened
try:
    _m2 = json.load(open("state/recon_matrix.json"))
    _bare = [f"{sk} @ {mm}" for sk in _m2["skills"] for mm, rw in _m2["matrix"][sk].items()
             if rw.get("status") == "failed" and not str(rw.get("reason") or "").strip()]
    if _bare:
        blockers.append(f"{len(_bare)} failed cell(s) without a reason")
except (OSError, ValueError):
    pass
# failed cells with a recorded reason are NOTED (operator rule: "if one fails,
# note it"); unattributed failures already block through md_gaps/artifact check
decision = "blocked" if blockers else ("review_with_failures" if failed else "review")
readiness = {"decision": decision, "blockers": blockers,
             "matrix": {"done": done, "failed": failed, "total": total},
             "diff": {k: diff.get(k) for k in ("added", "changed", "removed", "added_bytes")},
             "leads": count("state/leads.jsonl"), "findings": count("state/findings.jsonl"),
             "vault_graph": graph.splitlines()[1] if len(graph.splitlines()) > 1 else graph,
             "advisors": {"deepseek": ("skipped" if not os.path.exists(os.path.join(out, "advisor-deepseek.md"))
                                       else (r1 == 0))},
             "ts": __import__("datetime").datetime.now().isoformat(timespec="seconds")}
json.dump(readiness, open(os.path.join(out, "REVIEW_READY.json"), "w"), indent=2)
body = [f"# FINAL RECON BRIEFING - {target}", "",
        f"Generated: {readiness['ts']}", f"Output: {out}", "",
        f"## Decision: {decision.upper()}", ""]
if blockers: body += [f"- BLOCKER: {b}" for b in blockers] + [""]
body += ["## Final numbers", "", "| Metric | Value |", "|---|---|",
         f"| Matrix | {done} done / {failed} failed / {total} total |",
         f"| Checksum diff | +{diff.get('added')} added, ~{diff.get('changed')} changed, -{diff.get('removed')} removed ({diff.get('added_bytes')} bytes) |",
         f"| Leads | {readiness['leads']} |", f"| Findings | {readiness['findings']} |",
         f"| Vault graph | {readiness['vault_graph']} |", "",
         "", "## Advisor - DeepSeek V4.1 Flash", "", "```",
         (open(os.path.join(out, "advisor-deepseek.md"), errors="replace").read()[:8000]
          if os.path.exists(os.path.join(out, "advisor-deepseek.md")) else "skipped: no live advisor lane"), "```",
         "", "## Checksum diff", "", "Full machine form: checksum-diff.json", "", "```",
         open(os.path.join(out, "checksum-diff.txt"), errors="replace").read()[:20000], "```", "",
         "## Status", "", "READY FOR OPERATOR REVIEW." if decision.startswith("review") else "BLOCKED: fix the blockers above.", ""]
open(os.path.join(out, "FINAL-BRIEFING.md"), "w").write("\n".join(body) + "\n")
print("briefing written, decision:", decision)
PY

DEC=$(python3 -c "import json;print(json.load(open('$OUT/REVIEW_READY.json'))['decision'])" 2>/dev/null || echo blocked)
case "$DEC" in review|review_with_failures) ;; *) DEC=blocked ;; esac
if [ "$DEC" = "blocked" ]; then
  cp "$OUT/REVIEW_READY.json" state/REVIEW_BLOCKED.json
  _alert REVIEW_BLOCKED "finalize: blocked ($DEC)"
  say "BLOCKED: $OUT/FINAL-BRIEFING.md -> state/REVIEW_BLOCKED.json (retry in 6h)"
  exit 0
fi
python3 - "$OUT/REVIEW_READY.json" <<'PYSIG' 2>/dev/null || true
import json, hashlib, sys
p = sys.argv[1]
d = json.load(open(p))
m = json.load(open("state/recon_matrix.json"))
d["matrix_sig"] = hashlib.sha256(json.dumps(sorted((s, mm, r.get("status"))
    for s in m["skills"] for mm, r in m["matrix"][s].items())).encode()).hexdigest()[:16]
json.dump(d, open(p, "w"), indent=2)
PYSIG
cp "$OUT/REVIEW_READY.json" state/REVIEW_READY.json
say "READY ($DEC): $OUT/FINAL-BRIEFING.md -> state/REVIEW_READY.json"

#!/usr/bin/env bash
# Build the ARTEX handover bundle from the campaign evidence.
# Dry run by default: writes a self-contained folder and prints the exact
# next steps. It never contacts ARTEX unless BOTH --dispatch is passed AND
# ARTEX_DISPATCH=yes is set in the environment (operator decision).
set -uo pipefail
CAMP="${AIYZEN_CAMPAIGN:-/path/to/campaign}"
BASE="${AIYZEN_BASE:-$(dirname "$CAMP")}"
TARGET="${AIYZEN_TARGET:-$(basename "$CAMP")}"
DISPATCH=0
for a in "$@"; do [ "$a" = "--dispatch" ] && DISPATCH=1; done
cd "$CAMP" || exit 1
TS=$(date +%Y%m%d-%H%M%S)
OUT="$CAMP/06_outputs/artex-handover-$TS"
mkdir -p "$OUT"
VAULT="$CAMP/03_vaults/${TARGET}_obsidian_vault"

{
  echo "# Context - $TARGET"
  echo
  echo "## Estate"
  python3 - "$CAMP/state/scope.json" <<'PYPROSE'
import json, sys
try:
    d = json.load(open(sys.argv[1]))
except (OSError, ValueError):
    d = {}
ips = [t.split("/")[0] for t in d.get("in_scope", []) if str(t).split(".")[0].isdigit()]
print("- Origin IPs in the scope contract: " + ", ".join(ips) + ".")
PYPROSE
  echo "- Messenger home servers fed2/fed3/aya, account.example.com OIDC, web.example.com, push/relay/rendezvous, example-omas relay."
  echo
  echo "## Key observed surfaces"
  echo "- fed2/fed3/aya /api/v1/auth/server-info 200 unauth (open registration, token exchange, 1.0.0-alpha)."
  echo "- account.example.com OIDC: token-exchange, client_credentials, device_code, auth method none, broad scopes."
  echo "- web.example.com JS: full /api/v1 and /api/v2 map (admin, auth, keys, media, federation, setup)."
  echo "- uts.example.net OpenAPI 3.1 (97 paths, 113 ops), 26 object-authorized ops on undeclared cookieSession."
  echo "- land.example.net and portfolio.careandeducation.at Ignition health-check can_execute_commands true (precondition only)."
  echo "- test.example.net /server-status unauth, 203.0.113.11:8080 phpinfo, portainer/cs.example.org/op.example.edu exposures."
  echo "- Origin serves account.example.com and web.example.com directly (Cloudflare bypass proven by body hash)."
  echo
  echo "## Evidence"
  echo "- state/tests/round3: validation reports (ignition, exposures, origin-bypass, oauth, newgine, relay, federation-exchange, oidc-binding)."
  echo "- state/specs: normalized API specs. recon/ledger.tsv and recon/gaps.tsv: coverage."
  echo "- 00_memory/ROUND3-578-PLAN.md: plan. audit/P1-P2-*.md: impact investigation."
} > "$OUT/CONTEXT.md"

{
  echo "# ARTEX handover - $TARGET"
  echo
  echo "Generated: $(date -Is)"
  echo "Campaign: $CAMP"
  echo "Vault: $VAULT"
  echo
  echo "## What this is"
  echo "Recon evidence for the example-messenger estate with per-item owner skills and exact requests."
  echo "Read CONTEXT.md first, then GOALS.md, then SCOPE.md."
  echo
  echo "## Files"
  echo "- CONTEXT.md: estate, surfaces, evidence map"
  echo "- GOALS.md: prove-or-kill goals with owner skill and gate"
  echo "- SCOPE.md: the machine scope contract and its rules"
  echo "- ASSETS.txt: hosts, IPs and API roots in scope"
  echo "- MANIFEST.sha256: integrity of this bundle"
} >> "$OUT/CONTEXT.md"

{
  echo "# Goals - prove or kill"
  echo
  i=0
  goal() { i=$((i+1)); echo "## G$i - $1"; echo "- Owner: $2"; echo "- Prove: $3"; echo "- Gate: $4"; echo; }
  goal "Ignition command execution precondition" "hunt-laravel" "whether _ignition/execute-solution is reachable unauthenticated on land.example.net or portfolio.careandeducation.at with a benign marker (no destructive payload)" "needs operator approval; the operator ruling is that every associated asset is in scope (DECISIONS D5), submissions use the strict program list"
  goal "Newgine object authorization" "hunt-idor" "cross-account read of one team, group or invite object using two dedicated test accounts" "needs two accounts and written cross-account permission"
  goal "Newgine return_to redirect injection" "hunt-open-redirect" "whether /v1/auth/start accepts an external return_to and delivers a code or redirect to it" "needs a registered test client"
  goal "Relay to= routing" "hunt-ssrf" "whether newgine.example.net/relay forwards a WebSocket to an arbitrary to= host:port and returns its data" "needs a WebSocket client and a harmless listener"
  goal "Federation audience binding" "hunt-oauth" "whether fed2 taps-account/exchange accepts a token minted for another audience" "needs a second-audience test token"
  goal "OIDC resource binding" "hunt-oauth-dcr" "whether the code and token are bound to the requested resource after login" "needs a dedicated account"
} > "$OUT/GOALS.md"

cp "$CAMP/state/scope.json" "$OUT/SCOPE.md" 2>/dev/null || true
{
  echo "# Assets"
  [ -f "$CAMP/state/live.txt" ] && sed 's/^/host /' "$CAMP/state/live.txt"
  echo "# Origin IPs"
  python3 - "$CAMP/state/scope.json" <<'PYIP'
import json, sys
try:
    d = json.load(open(sys.argv[1]))
except (OSError, ValueError):
    d = {}
for t in d.get("in_scope", []):
    if str(t).split(".")[0].isdigit():
        print("ip", t.split("/")[0])
PYIP
} > "$OUT/ASSETS.txt"

# ---- raw corpus: everything, no size filter (D16) ----
mkdir -p "$OUT/raw"
{
  echo "# RAW CORPUS - everything the campaign produced (D16: no size filter)"
  echo
  echo "Generated: $(date -Is)"
  echo
  echo "| class | source | rows | copied as |"
  echo "|---|---|---:|---|"
} > "$OUT/RAW-CORPUS.md"
copy_raw() { # copy_raw <class> <path>
  [ -e "$2" ] || return 0
  local base n dst
  base=$(basename "$2")
  n=$(if [ -d "$2" ]; then find "$2" -type f | wc -l; else wc -l < "$2" 2>/dev/null || echo 1; fi)
  dst="raw/$base"
  cp -a "$2" "$OUT/$dst" 2>/dev/null || return 0
  printf '| %s | `%s` | %s | `%s` |\n' "$1" "${2#$CAMP/}" "$n" "$dst" >> "$OUT/RAW-CORPUS.md"
}
copy_raw "raw urls (all sources)"      "$CAMP/urls/all_urls.txt"
copy_raw "raw urls (clean)"            "$CAMP/urls/clean.txt"
copy_raw "raw urls (normalized)"       "$CAMP/urls/normalized.txt"
copy_raw "subdomains (union)"          "$CAMP/urls/subs_all.txt"
copy_raw "archived urls"               "$CAMP/urls/archive.txt"
copy_raw "javascript urls"             "$CAMP/urls/js_urls.txt"
copy_raw "endpoints"                  "$CAMP/state/endpoints.tsv"
copy_raw "params"                     "$CAMP/state/params.txt"
copy_raw "injection queue"            "$CAMP/state/injection_queue.tsv"
copy_raw "API surface assets"          "$CAMP/state/recon/assets.jsonl"
copy_raw "API specs"                  "$CAMP/state/specs"
copy_raw "leads"                      "$CAMP/state/leads.jsonl"
copy_raw "findings"                   "$CAMP/state/findings.jsonl"
copy_raw "escalations"                "$CAMP/state/escalations.jsonl"
copy_raw "evidence (raw responses)"    "$CAMP/08_state/state/tests"
printf '\nTotal raw files: %s\n' "$(find "$OUT/raw" -type f 2>/dev/null | wc -l)" >> "$OUT/RAW-CORPUS.md"

( cd "$OUT" && find . -type f ! -name MANIFEST.sha256 -print0 | sort -z | xargs -0 sha256sum > MANIFEST.sha256 )

echo "handover bundle: $OUT"
echo "  $(ls "$OUT" | tr '\n' ' ')"
if [ "$DISPATCH" = "1" ] && [ "${ARTEX_DISPATCH:-}" = "yes" ]; then
  echo "dispatch requested, but this script stops at the bundle on purpose: create the task with the artex-task-builder skill and the ARTEX API."
else
  echo "dry run only. Nothing was sent to ARTEX. To hand it over, run the artex-task-builder skill against this bundle."
fi

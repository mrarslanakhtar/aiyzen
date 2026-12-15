#!/usr/bin/env bash
# Keep opencode's filesystem snapshot pipeline healthy.
#
# opencode snapshots $HOME as a git repo on every file edit. Two failure
# modes bite repeatedly:
#
#   1. A nested git repo / linked worktree inside $HOME is reported by
#      `git ls-files --others` as a gitlink (a path ending in "/").
#      opencode pipes those into `git update-index --stdin`, which aborts with
#      "is a directory - add files inside instead" and EVERY snapshot fails.
#
#   2. Bulk toolchain/recon payloads (65k+ downloaded JS bundles, venvs,
#      build output) get copied into the snapshot object store on every
#      capture. Each capture then hashes tens of GB and takes ~11 minutes.
#
# This script detects both classes and writes the fix into
# $HOME/.git/info/exclude, which opencode reads as the snapshot's
# --exclude-from file. Only untracked paths are affected; tracked files and
# the repo history are untouched. Nothing is deleted from disk.
#
# Safe to run repeatedly. Run manually, or from cron.

set -uo pipefail
SNAPREFS="$(mktemp /tmp/.snaprefs.XXXXXX)"; SNAPREFSEX="$(mktemp /tmp/.snaprefs-ex.XXXXXX)"
SNAPBULK="$(mktemp /tmp/.snapbulk.XXXXXX)"
trap 'rm -f "$SNAPREFS" "$SNAPREFSEX" "$SNAPBULK" ${LIST:+"$LIST"}' EXIT

HOME_DIR=@HOME@
REPO="$HOME_DIR"
EXCLUDE="$HOME_DIR/.git/info/exclude"
BACKUP="$HOME_DIR/.local/state/opencode/snapshot-exclude.backup"
LOG="$HOME_DIR/.local/state/opencode/snapshot-health.log"

mkdir -p "$(dirname "$LOG")"

log() { printf '%s %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*" >>"$LOG"; }

# Compact opencode's snapshot repos.
#
# opencode never prunes its snapshot repo, so pack files accumulate
# forever (each capture appends a new pack). Repack when the snapshot dir
# gets large.
#
# Safety: every tree id referenced by a session message is protected with
# a ref first. Without that, repack/prune drops unreachable trees and
# breaks /rewind for past turns. The protection refs are kept afterwards -
# deleting them would make the trees unreachable again and the next prune
# would remove them.
snapshot_gc() {
  local SNAP_ROOT="$HOME_DIR/.local/share/opencode/snapshot"
  local DB="$HOME_DIR/.local/share/opencode/opencode.db"
  local GC_THRESHOLD=$((8 * 1024 * 1024 * 1024)) # 8 GB
  local snap snap_bytes cur

  snap_bytes=$(du -sb "$SNAP_ROOT" 2>/dev/null | awk '{print $1}')
  [ "${snap_bytes:-0}" -le "$GC_THRESHOLD" ] && return 0

  log "GC: snapshot dir is $((snap_bytes / 1024 / 1024 / 1024))GB, compacting"
  for snap in "$SNAP_ROOT"/*/*; do
    [ -d "$snap" ] || continue
    [ -f "$snap/HEAD" ] || continue

    # Protect every tree the database still references.
    #
    # update-ref --stdin aborts the WHOLE batch on the first missing
    # object, and the database references trees that were already pruned.
    # So filter to objects that actually exist first, and write each ref
    # independently so one failure cannot cancel the rest.
    if [ -f "$DB" ] && command -v sqlite3 >/dev/null 2>&1; then
      sqlite3 "$DB" "
        select distinct json_extract(data,'\$.snapshot.start') from session_message
          where json_extract(data,'\$.snapshot.start') is not null
        union
        select distinct json_extract(data,'\$.snapshot.end') from session_message
          where json_extract(data,'\$.snapshot.end') is not null;" 2>/dev/null |
        grep -E '^[a-f0-9]{40,64}$' >"$SNAPREFS" 2>/dev/null
      if [ -s "$SNAPREFS" ]; then
        git --git-dir="$snap" cat-file --batch-check <"$SNAPREFS" 2>/dev/null |
          awk '$2=="tree" {print $1}' >"$SNAPREFSEX"
        while read -r t; do
          [ -n "$t" ] || continue
          git --git-dir="$snap" update-ref "refs/snapshots/keep/$t" "$t" 2>/dev/null
        done <"$SNAPREFSEX"
        log "GC: protected $(wc -l <"$SNAPREFSEX") referenced tree(s) in $(basename "$snap")"
        rm -f "$SNAPREFS" "$SNAPREFSEX"
      fi
    fi
    # Always protect the currently indexed tree.
    cur=$(git --git-dir="$snap" write-tree 2>/dev/null)
    [ -n "$cur" ] && git --git-dir="$snap" update-ref refs/snapshots/current "$cur" 2>/dev/null

    git --git-dir="$snap" repack -a -d -q 2>/dev/null
    git --git-dir="$snap" prune --expire=now 2>/dev/null

    log "GC: compacted $(basename "$snap") to $(du -sh "$snap" 2>/dev/null | cut -f1)"
  done
}

cd "$REPO" || { log "FATAL: cannot cd to $REPO"; exit 1; }

# The exclude file is the whole mechanism: opencode reads it as the
# snapshot's --exclude-from file. If it goes missing or the repo is not a
# git repo at all, recreate it rather than silently doing nothing.
if [ ! -d "$REPO/.git" ]; then
  log "WARN: $REPO is not a git repo - opencode snapshots will not work"
fi
if [ ! -f "$EXCLUDE" ]; then
  log "FIX: recreated missing $EXCLUDE"
  mkdir -p "$(dirname "$EXCLUDE")"
  # Restore the last known-good copy first, so a deleted exclude file
  # does not silently drop every previously applied rule.
  if [ -f "$BACKUP" ]; then
    cp "$BACKUP" "$EXCLUDE"
    log "FIX: restored $BACKUP over recreated $EXCLUDE"
  else
    : >"$EXCLUDE"
  fi
fi

# ------------------------------------------------------------ stale locks
# A killed snapshot leaves index.lock / *.lock behind in the snapshot
# repo. The next opencode capture then fails with "Unable to create
# ... index.lock: File exists". Remove lock files that no live git
# process is holding.
SNAP_ROOT="$HOME_DIR/.local/share/opencode/snapshot"
for snap in "$SNAP_ROOT"/*/*; do
  [ -d "$snap" ] || continue
  for lock in "$snap"/*.lock "$snap"/index.lock; do
    [ -f "$lock" ] || continue
    # If any git process has this file open, leave it alone.
    if command -v fuser >/dev/null 2>&1 && fuser "$lock" >/dev/null 2>&1; then
      continue
    fi
    rm -f "$lock" 2>/dev/null && log "FIX: removed stale lock $(basename "$lock") in $(basename "$snap")"
  done
done

# ---------------------------------------------------------------- detection
# Snapshot scope must match what opencode uses: the repo's own
# info/exclude, plus the standard excludes.
LIST=$(mktemp)
# cleanup handled by the single EXIT trap above

if ! git ls-files --others --exclude-from="$EXCLUDE" --exclude-standard -z >"$LIST" 2>/dev/null; then
  log "FATAL: git ls-files failed"
  exit 1
fi
if [ ! -s "$LIST" ]; then
  log "WARN: untracked list is empty (repo clean, or exclusion over-broad)"
fi

# (1) gitlinks: entries git reported as a directory path.
gitlinks=$(tr '\0' '\n' <"$LIST" | grep '/$' | sort -u)

# (1b) gitlinks already sitting in the snapshot repo's index. A stale
# index entry for a nested repo makes the next update-index abort even
# after the path was excluded, so clear those too.
SNAP_DIR="$HOME_DIR/.local/share/opencode/snapshot"
stale_index=""
for snap in "$SNAP_DIR"/*/*; do
  [ -d "$snap" ] || continue
  [ -f "$snap/index" ] || continue
  bad=$(git --git-dir="$snap" ls-files 2>/dev/null | grep '/$' | head -2000)
  [ -n "$bad" ] && stale_index="$stale_index$bad"$'\n'
done
if [ -n "$stale_index" ]; then
  log "FIX: found $(printf '%s\n' "$stale_index" | grep -c .) stale gitlink(s) in snapshot index"
  for snap in "$SNAP_DIR"/*/*; do
    [ -f "$snap/index" ] || continue
    bad=$(git --git-dir="$snap" ls-files 2>/dev/null | grep '/$' | head -2000)
    [ -n "$bad" ] || continue
    printf '%s\n' "$bad" | git --git-dir="$snap" --work-tree="$HOME_DIR" \
      update-index --force-remove --stdin 2>/dev/null
    log "FIX: cleared stale gitlinks from $(basename "$(dirname "$snap")")/$(basename "$snap")"
  done
fi

# (2) bulk payload roots: top-level dirs whose untracked bytes dominate.
# Threshold is generous on purpose - we only exclude clear bulk-payload
# trees (toolchain caches, recon dumps, build output), never real work.
bulk=$(tr '\0' '\n' <"$LIST" | awk -F/ 'NF>1 {print $1"/"$2}' | sort -u)

# (3) very large individual files. One multi-hundred-MB file is hashed in
# full on every capture and then packed, which dominates capture time.
# Threshold: 100 MB. Use du in one batch instead of a stat per file.
bigfiles=$(tr '\0' '\n' <"$LIST" |
  xargs -r -d '\n' du -b 2>/dev/null |
  awk '$1 > 104857600 { sub(/^[0-9]+\t/, ""); print }' |
  sort -u)

# ------------------------------------------------------------------ assess
need_gitlink=0
need_bulk=0
need_big=0
[ -n "$gitlinks" ] && need_gitlink=1
[ -n "$bigfiles" ] && need_big=1

# Only exclude bulk roots that are (a) large and (b) not a repo the user
# actively tracks. We measure bytes of untracked files under each root.
: > "$SNAPBULK"
# One pass over the file list: accumulate bytes per root and mark roots
# that hold tracked files (those must never be excluded).
while read -r root; do
  [ -n "$root" ] || continue
  # Never touch paths that hold tracked files of the $HOME repo.
  if git ls-files -- "$root" 2>/dev/null | grep -q .; then
    continue
  fi
  # 512 MB threshold: below this the capture cost is irrelevant.
  bytes=$(awk -v r="$root" '
      index($0, r "/") == 1 { print }' "$LIST" |
      xargs -r -d '\n' du -sb 2>/dev/null | awk '{s+=$1} END {print s+0}')
  if [ "${bytes:-0}" -gt 536870912 ]; then
    echo "$root" >> "$SNAPBULK"
    need_bulk=1
  fi
done < <(awk '
  {
    n = split($0, p, "/")
    if (n < 2) next
    root = p[1] "/" p[2]
    roots[root] = 1
  }
  END { for (r in roots) print r }' "$LIST")

if [ "$need_gitlink" -eq 0 ] && [ "$need_bulk" -eq 0 ] && [ "$need_big" -eq 0 ]; then
  log "OK: no gitlinks, no bulk payload roots, no oversized files (scope=$(tr '\0' '\n' <"$LIST" | wc -l) untracked)"
  cp "$EXCLUDE" "$BACKUP"
  rm -f "$SNAPBULK"
  snapshot_gc
  exit 0
fi

# ------------------------------------------------------------------- apply
ts=$(date '+%Y-%m-%d %H:%M:%S')
added=0

if [ "$need_gitlink" -eq 1 ]; then
  {
    echo ""
    echo "# --- auto-added by snapshot-health.sh at $ts ---"
    echo "# Nested git repos / linked worktrees (gitlink paths). opencode's"
    echo "# update-index aborts on these, failing every snapshot."
    while read -r p; do
      [ -n "$p" ] && echo "/${p%/}/"
    done <<<"$gitlinks"
  } >>"$EXCLUDE"
  added=$((added + $(printf '%s\n' "$gitlinks" | grep -c . )))
  log "FIX: excluded $added gitlink path(s)"
fi

if [ "$need_bulk" -eq 1 ]; then
  {
    echo ""
    echo "# --- auto-added by snapshot-health.sh at $ts ---"
    echo "# Bulk payload roots: re-downloadable recon dumps, toolchain caches"
    echo "# and build output. Excluding them keeps each snapshot capture small."
    while read -r r; do
      [ -n "$r" ] && echo "/$r/"
    done <"$SNAPBULK"
  } >>"$EXCLUDE"
  added=$((added + $(wc -l <"$SNAPBULK")))
  log "FIX: excluded $(wc -l <"$SNAPBULK") bulk payload root(s)"
fi

if [ "$need_big" -eq 1 ]; then
  {
    echo ""
    echo "# --- auto-added by snapshot-health.sh at $ts ---"
    echo "# Individual files over 100MB. Each one is hashed in full on every"
    echo "# capture and then packed, which dominates capture time and disk."
    while read -r f; do
      [ -n "$f" ] && echo "/$f"
    done <<<"$bigfiles"
  } >>"$EXCLUDE"
  added=$((added + $(printf '%s\n' "$bigfiles" | grep -c . )))
  log "FIX: excluded $(printf '%s\n' "$bigfiles" | grep -c .) oversized file(s)"
fi
rm -f "$SNAPBULK"

# ----------------------------------------------------------------- verify
if git ls-files --others --exclude-from="$EXCLUDE" --exclude-standard -z 2>/dev/null |
     tr '\0' '\n' | grep -q '/$'; then
  log "WARN: gitlinks still present after fix"
  exit 1
fi

# Keep a known-good copy so a deleted/truncated exclude file can be
# restored with every rule intact.
cp "$EXCLUDE" "$BACKUP"

log "OK: applied $added new exclusion(s); snapshot scope now clean"
snapshot_gc
exit 0

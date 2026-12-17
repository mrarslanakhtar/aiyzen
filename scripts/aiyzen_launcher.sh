#!/usr/bin/env bash
set -e
export AIYZEN_HOME="${AIYZEN_HOME:-@AIYZEN_HOME@}"
export AIYZEN_ROOT="${AIYZEN_ROOT:-$AIYZEN_HOME}"
export PYTHONPATH="$AIYZEN_HOME${PYTHONPATH:+:$PYTHONPATH}"
if [ -f "$AIYZEN_HOME/env" ]; then
  while IFS= read -r __line || [ -n "$__line" ]; do
    case "$__line" in ''|'#'*) continue ;; esac
    __key="${__line%%=*}"
    [ "$__key" = "$__line" ] && continue
    __val="${__line#*=}"
    __key="${__key#export }"
    __key="${__key// /}"
    case "$__val" in
      \"*\") __val="${__val#\"}"; __val="${__val%\"}" ;;
      \'*\') __val="${__val#\'}"; __val="${__val%\'}" ;;
    esac
    export "$__key=$__val"
  done < "$AIYZEN_HOME/env"
fi
exec python3 -m aiyzen "$@"

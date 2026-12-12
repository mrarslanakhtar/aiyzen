#!/usr/bin/env bash
# Bind every skill directory to the working agents in ARTEX.
#
# A partial binding is the quiet failure: the router names a skill, the agent is
# not allowed to load it, and the load is reported as "missing". This binds the
# whole set to the agents that need it.
#
# Override with: SKILLS_DIR=... AGENTS="planner worker" ARTEX_DIR=... ./bind-skills.sh
set -euo pipefail

SKILLS_DIR="${SKILLS_DIR:-$HOME/ARTEX/skills}"
ARTEX_DIR="${ARTEX_DIR:-$HOME/ARTEX}"
AGENTS="${AGENTS:-planner worker mainagent reporter}"

[ -d "$SKILLS_DIR" ] || { echo "no skills dir at $SKILLS_DIR" >&2; exit 1; }
[ -d "$ARTEX_DIR" ] || { echo "no ARTEX at $ARTEX_DIR" >&2; exit 1; }

psql() { docker compose -f "$ARTEX_DIR/docker-compose.yml" exec -T postgres psql -U "${PGUSER_ARTEX:-artex}" -d "${PGDB_ARTEX:-artex}" "$@"; }

sql="$(mktemp)"
trap 'rm -f "$sql"' EXIT
for d in "$SKILLS_DIR"/*/; do
  n="$(basename "$d")"
  for a in $AGENTS; do
    printf "insert into agent_skill_visibility(agent_id,skill_name,enabled) select id,'%s',true from agents where key='%s' on conflict do nothing;\n" "$n" "$a"
  done
done > "$sql"

psql -v ON_ERROR_STOP=1 -q -f - < "$sql"
echo "bound:"
psql -tAc "select a.key, count(*) from agent_skill_visibility v join agents a on a.id=v.agent_id group by 1 order by 1;"

# Start prompt: sync AIYZEN into any harness on any machine

Give the repo link plus the prompt below to any agent on a new machine. It is written for a first-time operator and for a harness that has never seen AIYZEN. It installs what is missing, syncs the engine and every skill into whichever harness is present (OpenCode, Claude Code, Codex, Hermes, or the ARTEX engine), verifies the result, fetches the live scope, and only then starts work. It stops for the operator to file.

The only things the person must supply:

- the Bugcrowd Hacker API token (starts with `Token `, from https://bugcrowd.com/settings/api_credentials)
- the engagement URL or code

Everything else is installed, linked and verified by the prompt.

## The prompt

```text
You are installing and synchronising the AIYZEN offensive-security engine on this
machine, then using it. Work in the current directory. Do every step in order, show
the command and its output, and if something fails, fix it before moving on.

The theme, and it is not decoration: nothing scattered, nothing broken, nothing that
stops dead. A skill that produces a finding and does not name where it goes next is a
defect. If you find one, fix it and say so.

0) DETECT
   - OS and package manager (apt/dnf/pacman, brew, winget/choco). On WSL, treat it as
     Linux with apt.
   - Which harnesses exist on this machine:
       OpenCode  ~/.config/opencode
       Claude    ~/.claude
       Codex     ~/.codex
       Hermes    ~/.hermes
       ARTEX     ~/ARTEX
   - Report the list. You will sync every one that exists.

1) PREREQUISITES (install only what is missing)
   git curl python3 pip jq dig openssl pdftotext node npm
   - Debian/Ubuntu: sudo apt-get update && sudo apt-get install -y git curl python3 python3-pip jq dnsutils openssl poppler-utils nodejs npm
   - Fedora: sudo dnf install -y git curl python3 python3-pip jq bind-utils openssl poppler-utils nodejs npm
   - macOS: brew install git curl jq bind openssl poppler node
   - Windows: winget install Git.Git Python.Python.3.12 jqlang.jq OpenSSL.Light OpenJS.NodeJS
   Confirm each with --version.

2) GET AIYZEN
   - If ~/arsenal-skills already exists, update it:
       git -C ~/arsenal-skills pull --ff-only
     else clone it:
       git clone https://github.com/mrarslanakhtar/aiyzen.git ~/arsenal-skills
   - Confirm PARTS.md, skills/ and scripts/ exist. Report the skill count:
       ls ~/arsenal-skills/skills | wc -l

3) SYNC SKILLS INTO EVERY HARNESS (keep native skills)
   - Run:
       bash ~/arsenal-skills/scripts/sync-harnesses.sh
   - It symlinks AIYZEN skills into every harness root, fills gaps, and never deletes a
     native directory that differs from the repo. ARTEX is handled in copy mode because a
     container cannot resolve host symlinks.
   - Report the per-harness line it prints (linked / refreshed / filled / native-kept).
   - If a harness root does not exist, create it and re-run so it is included.

4) VERIFY THE SYNC (do not skip; a broken sync is worse than none)
   - python3 ~/arsenal-skills/scripts/validate-skills.py
       expect: errors=0, warnings only from imported skills
   - python3 ~/arsenal-skills/scripts/build_routing_index.py
       regenerates docs/routing-index.md and skills/route-skills/SKILL.md
   - python3 -m pytest ~/arsenal-skills/tests -q
   - Confirm the dispatch map exists and is small enough to inject:
       wc -c ~/arsenal-skills/skills/route-skills/SKILL.md
   - Report all four results.

5) ENGINE WIRING — ARTEX (skip if ARTEX is absent)
   - ARTEX runs from a container. Skills are a bind mount, so a sync is live immediately.
     Engine code is baked into the image, so code changes need a deploy.
     Build the frontend once if the embedded dist is empty, then build WITH the tag:
       cd ~/ARTEX
       [ -d server/webui/dist ] && [ -n "$(ls -A server/webui/dist)" ] || {
         (cd web && NEXT_EXPORT=1 npm run build:static)
         mkdir -p server/webui/dist && cp -a web/out/. server/webui/dist/
       }
       go build -tags embedui -ldflags "-s -w" -o artex ./cmd/artex
       docker cp artex artex-artex-1:/app/artex
       docker restart artex-artex-1
   - The tag is not optional. Without `-tags embedui` the binary serves
     "Frontend is not embedded in this binary" instead of the UI. Confirm the fix:
       strings artex | grep -c "Frontend is not embedded"     # must be 0
       curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8787/   # 200
   - `docker compose build` may fail on hosts without buildx (the Dockerfile uses
     FROM --platform=$BUILDPLATFORM). If it fails, use the binary swap above and say so.
   - Bind the full skill set to the working agents. A partial binding is the quiet
     failure: the router names a skill, the agent cannot load it, and the load is
     reported as "missing". Run:
       bash ~/arsenal-skills/scripts/bind-skills.sh
     It binds every skill directory to planner, worker, mainagent and reporter and prints
     the per-agent count.
   - Verify routing injection is live:
       docker logs artex-artex-1 --since 5m | grep "\[routing\]"
     expect a line like: [routing] injected NNNN chars from /app/skills/route-skills/SKILL.md
   - Verify no runtime misses:
       python3 ~/arsenal-skills/scripts/check_missing_skills.py
   - THEN RESUME the task. A restart pauses in-flight work; resume it explicitly.

6) ENGINE WIRING — OpenCode (skip if absent)
   - Skills are symlinks, so a sync is live after an OpenCode restart. Tell the operator
     to restart OpenCode, because the skill catalog is read at start.
   - Confirm route-skills resolves:
       readlink ~/.config/opencode/skills/route-skills

7) BUGCROWD TOKEN
   - Confirm BUGCROWD_API_TOKEN is set and starts with "Token ". If not, ask the operator,
     add it to the shell profile, source it, and verify. Never print the full token.

8) TARGET
   - TARGET = the current folder name (basename "$PWD"). If unclear, ask.

9) FETCH THE LIVE SCOPE (never hand-type scope)
   - The Hacker API base is: https://hacker-api.bugcrowd.com
   - From https://bugcrowd.com/engagements/<code>, the engagement code is the last segment.
   - Preferred: aiyzen init --target <TARGET> --bugcrowd <code> --platform bugcrowd
   - If the CLI is unavailable, fetch directly and save the raw response:
       curl -sS -H "Authorization: $BUGCROWD_API_TOKEN" \
         -H "Accept: application/vnd.bugcrowd+json" \
         "https://hacker-api.bugcrowd.com/engagements/<code>" -o state/bugcrowd-engagement.json
   - Report how many assets are in scope and out of scope. If the API returns 401 or 403,
     stop and ask for a fresh token; do not invent scope.

10) WRITE THE SCOPE CONTRACT
   - Produce state/scope.json and scope.md: in-scope assets, out-of-scope assets, excluded
     bug classes, rate rules. Default deny. Deny wins.
   - Show the first ten in-scope and first ten out-of-scope entries.

11) DRY RUN FIRST
   - aiyzen run --target <TARGET> --once --dry-run
   - Read the first phase prompt. Confirm the scope, the boundary and the phase look
     right. Fix anything wrong before spending API time.

12) RUN
   - aiyzen run --target <TARGET>
   - Phases: recon -> rank -> surface -> hunt -> validate -> chain -> audit -> report.
   - At every checkpoint ask the two questions: is this a total kill, and is every chain
     formally proven? Keep going until the audit has no open P1 gap.
   - Route first, act second: load route-skills, then the skill it names for the gap.
     A confirmed result must leave with a named next skill. It must never stop dead.

13) OBSIDIAN HUB (optional but useful)
   - aiyzen obsidian --target <TARGET>; report the vault path.
   - If Obsidian is installed, open it. If not, the vault is plain markdown and can wait.

14) WRAP UP
   - aiyzen status --target <TARGET>
   - Report: what was tested, findings, chains, and what sits at READY_FOR_OPERATOR_REVIEW.
   - Do not file. The operator files.

HARNESS APPENDIX
- OpenCode: skills at ~/.config/opencode/skills (symlinks). Restart required after sync.
- Claude Code: ~/.claude/skills (symlinks). Restart required.
- Codex: ~/.codex/skills (symlinks). Restart required.
- Hermes: ~/.hermes/skills (symlinks). Restart required.
- ARTEX: ~/ARTEX/skills (copies; bind-mounted into the container). Container restart
  required only for engine code, not for skills.

RULES
- Enforce scope before every request. Default deny, deny wins.
- Draft only; never submit, send or publish.
- Every claim needs a command and its output. "Demonstrated", not "could".
- Only touch in-scope assets. Gathering may be broad; testing stays inside the boundary.
- Native skills that differ from the repo are kept. Never delete them to force a sync.
- If a step is impossible on this machine, say which step and why, and continue with the
  rest. A partial sync that is reported is usable; a silent one is not.
```

## Notes

- The prompt is harness-agnostic. Step 0 decides which of the five harnesses exist, and steps 3, 5 and 6 sync only those.
- The dispatch map, `skills/route-skills/SKILL.md`, is both a normal skill and the block the engine injects into planner and worker prompts. It is generated from every skill's routing table, so it cannot drift unless someone edits a router without re-running `scripts/build_routing_index.py`.
- Nothing is deleted. The sync script replaces symlinks and fills gaps; a real directory that differs from the repo is treated as native and left alone.
- Scope is always fetched, never typed. The Hacker API base is `https://hacker-api.bugcrowd.com` and the token starts with `Token `.
- Restart is part of the install. Skills are read at harness start and engine code is baked into the ARTEX image, so a sync without a restart is a no-op that looks successful.
- If the machine has no Bugcrowd engagement, replace steps 9 and 10 with a local scope file:
  `aiyzen init --scope <file> --target <TARGET> --platform <platform>`.

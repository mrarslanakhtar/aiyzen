# Start prompt: install AIYZEN with your harness

Give this prompt to OpenCode, Claude Code or Codex on the target machine. The short copy-paste version is [`INSTALL-PROMPT.md`](../INSTALL-PROMPT.md) (also in README); this file has the full failure rules. `install.sh` does the work and `ready.py` decides success.

Supported harnesses: **OpenCode** (primary), **Claude Code**, **Codex**. Hermes and ARTEX work only if already wired; do not advertise them.

## Prompt (copy everything in the block)

```text
Install AIYZEN on this machine, verify it, and stop.

1. Run: curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/aiyzen/master/install.sh | bash
   (pipe to bash, not sh). If curl or git is missing, install it with this system's
   package manager first. If the URL fails, clone
   https://github.com/mrarslanakhtar/aiyzen.git and run its install.sh instead.
2. Run: python3 ~/.aiyzen/scripts/ready.py
   Its exit code and output decide success, not install.sh's own messages.
3. If ready.py did not print the READY line, fix every defect it lists by following
   the hint in the defect text, then run ready.py again. Re-run install.sh when a
   defect says a file or automation is missing. After two attempts at the same
   defect, stop and report the exact defect text plus what you already tried.
4. Keys are the only manual step, and only if OpenCode has no model configured yet.
   If ready.py says no keys are set and I have not configured a model, ask me once
   for a model key, then put it in ~/.aiyzen/env (or use `opencode auth login` where
   it exists). Never echo a key, never put it in a command, never commit it.
5. Only when ready.py itself printed it, copy the line verbatim from its output:
   AIYZEN IS CONFIGURED AND READY TO USE
   Then tell me to open a new terminal and restart this harness once so PATH,
   AIYZEN_ROOT, MCP servers and plugins load.
6. Do not start a campaign, do not file or submit anything, and never print the READY
   line after a failure, a timeout, a partial install, or on your own judgement.
```

## Failure rules

`ready.py` prints the READY line; the agent may only copy it from that output.

- **install.sh fails:** read the real error, retry once, install the named dependency, re-run. Never claim installed because earlier lines printed.
- **install.sh exits 0 but ready.py fails:** trust `ready.py` (install masks non-critical steps).
- **Same defect twice:** stop, paste the full defect list, classify it (fixable now / needs operator / environment limit), ask. No third identical attempt, no READY.
- **Changing defects:** continue, log each round, hard cap five rounds.
- **No network:** if `~/.aiyzen` exists, skip install and run `ready.py` (say it was skipped); otherwise stop and ask for network or a repo copy. Never fabricate.
- **No key:** ask once; `ready.py` still prints READY with a warning, so state the warning.
- **Invalid key (401/403):** one retry, report provider + status + endpoint, ask for a replacement.
- **Timeout:** report command, timeout and last output; treat as not installed.

## After READY: start the campaign

The install prompt stops at READY. Starting work is a separate prompt, and the scope comes from the API, never hand-typed:

```bash
aiyzen init --target <target> --bugcrowd <engagement-code> --platform bugcrowd
aiyzen fetch-scope --target <target>          # refresh
aiyzen run --target <target>
```

- Bugcrowd Hacker API base `https://hacker-api.bugcrowd.com`, token starts with `Token `, stored in `~/.aiyzen/env`; a 401/403 means stop and ask.
- Draft only. The operator files; every skill stops at `READY_FOR_OPERATOR_REVIEW`.

More: [`USAGE.md`](USAGE.md), [`RECIPES.md`](RECIPES.md), [`../INSTALL.md`](../INSTALL.md).

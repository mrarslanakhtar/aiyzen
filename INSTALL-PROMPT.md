# AIYZEN install prompt for OpenCode

Fresh machine with WSL/Linux + OpenCode installed + one model already set: copy
everything inside the block below into OpenCode and send it.

```text
Install AIYZEN on this machine and stop.

1. If curl or git is missing, install them with the system package manager
   (for example: sudo apt-get update && sudo apt-get install -y curl git).
2. Run: curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/aiyzen/master/install.sh | bash
3. Run: python3 ~/.aiyzen/scripts/ready.py
   Its exit code and output decide success, not install.sh's own messages.
4. If ready.py lists defects, fix every one using the FIX hint printed beside it
   and run ready.py again. After two identical failures, stop and report the exact
   defect text plus what you already tried.
5. If ready.py says no keys are set and I have not already configured a model in
   OpenCode, ask me once for my model key, then put it in ~/.aiyzen/env (or run
   `opencode auth login`). Never echo or commit the key.
6. Only when ready.py itself prints `AIYZEN IS CONFIGURED AND READY TO USE`, tell
   me to open a new terminal and restart OpenCode once so PATH, AIYZEN_ROOT, the
   MCP servers and the plugin load.
7. Do not start a campaign, do not file anything. Stop at READY.
```

Full failure rules and the longer prompt: [`docs/START-PROMPT.md`](docs/START-PROMPT.md).

## Manual installation (no agent)

Needs `curl` and `git` (`sudo apt-get update && sudo apt-get install -y curl git` if missing).

```bash
git clone https://github.com/mrarslanakhtar/aiyzen.git ~/aiyzen && cd ~/aiyzen && ./install.sh
python3 ~/.aiyzen/scripts/ready.py
```

Or the single non-interactive command:

```bash
curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/aiyzen/master/install.sh | bash
python3 ~/.aiyzen/scripts/ready.py
```

`ready.py` must print `AIYZEN IS CONFIGURED AND READY TO USE` before you continue.

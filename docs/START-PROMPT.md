# Start prompt: run AIYZEN on any engagement

Share this repo plus the prompt below. The recipient installs once (one command),
then pastes the prompt into OpenCode. The prompt syncs the engine, downloads the
live scope and brief from Bugcrowd using the Hacker API token, runs the whole
autopilot, builds the Obsidian hub, and stops for the operator to file.

## One-time install (the recipient runs this in a terminal)

```bash
curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/aiyzen/master/install.sh | bash
```

For Bugcrowd programs, put the Hacker API token (from
https://bugcrowd.com/settings/api_credentials, it starts with `Token `) in `~/.bashrc`:

```bash
echo 'export BUGCROWD_API_TOKEN="Token xxxxxxxx:yyyyyyyy"' >> ~/.bashrc
source ~/.bashrc
```

`aiyzen doctor` should then pass. The Obsidian app is not required; the hub is plain
markdown.

## The prompt (paste into OpenCode, then fill the engagement where asked)

```text
You are running the AIYZEN autonomous offensive-security engine in this OpenCode
harness. Work in the current directory. Execute the steps below in order and show the
output of each. If a command fails, fix it before moving on.

0) SYNC (one time)
   - Run `aiyzen doctor`.
   - If `aiyzen` is missing, install and link it into this harness:
       curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/aiyzen/master/install.sh | bash
   - Run `aiyzen doctor` again and confirm the core checks pass. New skills load on the
     next OpenCode start; the CLI works immediately.

1) TARGET
   - TARGET = the current folder name (`basename "$PWD"`). If it is unclear, ask me.

2) SCOPE (download it live from Bugcrowd using the token; do not look for a local scope file)
   - Confirm BUGCROWD_API_TOKEN is set in the environment (its value starts with "Token ").
     If it is not set, stop and ask me to add it to ~/.bashrc, then run `source ~/.bashrc`.
   - Get the Bugcrowd engagement URL or code from me if I have not already given one. If I
     gave a URL like https://bugcrowd.com/engagements/<code>, the engagement code is the
     last path segment.
   - Download the live scope and brief from Bugcrowd:
       aiyzen init --target <TARGET> --bugcrowd <engagement-code> --platform bugcrowd
     This pulls the live scope and brief from the Bugcrowd Hacker API, writes
     state/scope.json and scope.md, and initializes the campaign. Never print the full token.
   - Report how many assets are in scope and out of scope.

3) AUTOPILOT
   - Run `aiyzen run --target <TARGET>` and follow it through
     recon -> rank -> surface -> hunt -> validate -> chain -> audit -> report.
   - At each checkpoint answer "is this total kill?" and "is every chain formally proven?",
     and keep going until the audit is covered with no open P1 gap.
   - Show `aiyzen status --target <TARGET>` as you go.

4) OBSIDIAN HUB (markdown vault; the Obsidian app is not required)
   - Run `aiyzen obsidian --target <TARGET>` and tell me the vault path.

5) WRAP UP
   - Show `aiyzen status --target <TARGET>`.
   - Give a short report: what was tested, findings, chains, and what is ready at
     READY_FOR_OPERATOR_REVIEW.
   - Do not file anything; I file.

RULES
- Enforce scope before every request (scope_check): default-deny, deny-wins.
- Draft only; never submit.
- Every claim needs a command and its output ("done/demonstrated", not "can/could").
- Only touch in-scope assets; leave out-of-scope alone.
```

## Notes

- The scope is never hand-typed: `aiyzen init --bugcrowd <code>` pulls the live scope and
  brief from the Bugcrowd Hacker API using `BUGCROWD_API_TOKEN`.
- Everything runs through OpenCode: `aiyzen run` builds a prompt per phase and calls
  `opencode run --agent build`.
- The engine drafts; the operator files. Every run stops at READY_FOR_OPERATOR_REVIEW.
- If a local scope file is ever used instead, the same prompt works with
  `aiyzen init --scope <file> --target <TARGET> --platform <platform>`.

# Start prompt: one-shot setup + run on any machine

Share this repo plus the prompt below. The prompt is written for a first-time user: it
installs every prerequisite, installs Obsidian if missing, installs and configures the
Obsidian MCP, installs and syncs AIYZEN into OpenCode, fetches the live scope with the
Bugcrowd token, does a dry run, then runs the whole autopilot and builds the Obsidian
hub. It stops for the operator to file.

The only things the person must supply are the Bugcrowd Hacker API token (from
https://bugcrowd.com/settings/api_credentials, it starts with `Token `) and the
engagement URL or code. The prompt installs and configures everything else.

## The prompt (paste into OpenCode in an empty engagement folder)

```text
You are setting up and running the AIYZEN autonomous offensive-security engine on this
machine for the first time. Work in the current directory. Do every step in order, show
the output of each, and if a command fails, install the missing dependency and fix it
before moving on.

0) DETECT THE PLATFORM
   - Report the OS and the package manager (apt/dnf/pacman on Linux, brew on macOS,
     winget/choco on Windows). On WSL, treat it as Linux (apt); GUI apps run through WSLg
     or can be installed on the Windows host.

1) INSTALL PREREQUISITES (only what is missing): git, curl, python3, pip, jq, dig
   (dnsutils/bind-utils), openssl, pdftotext (poppler-utils), node + npm.
   - Debian/Ubuntu: sudo apt-get update && sudo apt-get install -y git curl python3 python3-pip jq dnsutils openssl poppler-utils nodejs npm
   - Fedora: sudo dnf install -y git curl python3 python3-pip jq bind-utils openssl poppler-utils nodejs npm
   - macOS: brew install git curl jq bind openssl poppler node
   - Windows: winget install Git.Git Python.Python.3.12 jqlang.jq OpenSSL.Light OpenJS.NodeJS
   - Confirm each with its --version.

2) INSTALL THE OBSIDIAN APP if it is not already installed
   - Check first (e.g. `which obsidian` or the app in the Applications/Programs list).
   - Linux: try `flatpak install -y flathub md.obsidian.Obsidian`, else
     `sudo snap install obsidian --classic`, else download the AppImage from
     https://obsidian.md/download, `chmod +x` it and place it on PATH.
   - macOS: `brew install --cask obsidian`.
   - Windows: `winget install Obsidian.Obsidian`.
   - On WSL or a headless box where a GUI cannot open, still continue: the vault is plain
     markdown and will open once Obsidian is available; say so.

3) INSTALL AND CONFIGURE THE OBSIDIAN MCP
   - Install the MCP server: `npm install -g obsidian-mcp` (confirm with `obsidian-mcp --help`).
   - This is what lets OpenCode read and write the vault. If Node/npm were just installed,
     reopen the shell or export PATH so `obsidian-mcp` resolves.

4) INSTALL AND SYNC AIYZEN INTO THIS OPENCODE HARNESS
   - Run `aiyzen doctor`. If `aiyzen` is missing, install and link it:
       curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/aiyzen/master/install.sh | bash
   - The installer creates the vault under ~/.aiyzen/aiyzen-vault, links the skills into
     OpenCode, and wires the Obsidian MCP into ~/.config/opencode/opencode.json.
   - Verify the MCP entry is present and enabled: the `mcp.obsidian` key in
     ~/.config/opencode/opencode.json should run `obsidian-mcp serve --vault main=<vault>`.
     If it is missing, add it yourself (keep the other existing keys intact).
   - Run `aiyzen doctor` again and confirm the checks pass. New skills and the MCP load on
     the next OpenCode start; the CLI works immediately.

5) BUGCROWD TOKEN
   - Confirm BUGCROWD_API_TOKEN is set in the environment (its value starts with "Token ").
     If it is not set, ask me for it, add it to ~/.bashrc, run `source ~/.bashrc`, and
     verify it again. Never print the full token.

6) TARGET
   - TARGET = the current folder name (`basename "$PWD"`). If it is unclear, ask me.

7) DOWNLOAD THE LIVE SCOPE (do not look for a local scope file)
   - If I have not given a Bugcrowd engagement URL or code, ask me for it. From
     https://bugcrowd.com/engagements/<code>, the engagement code is the last path segment.
   - Run:
       aiyzen init --target <TARGET> --bugcrowd <engagement-code> --platform bugcrowd
   - This pulls the live scope and brief from the Bugcrowd Hacker API using the token,
     writes state/scope.json and scope.md, and initializes the campaign. Report how many
     assets are in scope and out of scope.

8) DRY RUN FIRST (sanity check before spending API time)
   - Run `aiyzen run --target <TARGET> --once --dry-run`.
   - Behave as if a real run: this prints the first phase prompt and does not advance the
     campaign state. Read it, and confirm to me that the scope, in/out-of-scope assets and
     the phase prompt look correct. Fix anything wrong before the real run.

9) RUN THE AUTOPILOT
   - Run `aiyzen run --target <TARGET>` and follow it through
     recon -> rank -> surface -> hunt -> validate -> chain -> audit -> report.
   - At each checkpoint answer "is this total kill?" and "is every chain formally proven?",
     and keep going until the audit is covered with no open P1 gap.
   - Show `aiyzen status --target <TARGET>` as you go.

10) BUILD THE OBSIDIAN HUB
   - Run `aiyzen obsidian --target <TARGET>` and report the vault path.
   - Open that vault in Obsidian (the app from step 2), and confirm the Obsidian MCP tools
     can read it. If the app cannot open in this environment, just give me the path.

11) WRAP UP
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

- The prompt installs everything (prerequisites, Obsidian app, Obsidian MCP, AIYZEN) and
  only needs the Bugcrowd token and the engagement URL/code from the person.
- The scope is never hand-typed: `aiyzen init --bugcrowd <code>` pulls the live scope and
  brief from the Bugcrowd Hacker API using `BUGCROWD_API_TOKEN`.
- A dry run (`--once --dry-run`) is done before the real run; it prints the first phase
  prompt without advancing campaign state, so the operator can confirm the scope first.
- Everything runs through OpenCode: `aiyzen run` builds a prompt per phase and calls
  `opencode run --agent build`.
- The engine drafts; the operator files. Every run stops at READY_FOR_OPERATOR_REVIEW.
- If a local scope file is used instead, replace step 7 with
  `aiyzen init --scope <file> --target <TARGET> --platform <platform>`.

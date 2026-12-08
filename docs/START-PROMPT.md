# Start prompt: run AIYZEN on any engagement

Share this repo plus the prompt below. The recipient installs once (one command),
then pastes the prompt into OpenCode. The prompt syncs the engine, fetches or reads
the scope, runs the whole autopilot, builds the Obsidian hub, and stops for the
operator to file.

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

## The prompt (paste into OpenCode, then fill the target / engagement where asked)

```text
You are running the AIYZEN autonomous offensive-security engine in this OpenCode
harness. Work in the current directory and do everything below in order. Show the
output of each step. Agar koi command fail ho to pehle fix karo, phir aage barho.

0) SYNC (one time):
   - Run `aiyzen doctor`.
   - If `aiyzen` is missing, install and link it into this harness:
       curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/aiyzen/master/install.sh | bash
   - Run `aiyzen doctor` again and confirm the core checks pass. Nayi skills agle
     OpenCode start par load hoti hain; CLI abhi bhi kaam karta hai.

1) ENGAGEMENT:
   - TARGET = the current folder name (use `basename "$PWD"`). Agar unclear ho to mujhse pooch lo.
   - Find the scope in this directory: scope.md, scope.json, or a policy PDF.
     PDF ho to pehle `pdftotext -layout <pdf> <name>.txt` chalao aur txt use karo.

2) SCOPE INGEST (do me se aik):
   - Bugcrowd program aur BUGCROWD_API_TOKEN set hai (format "Token xxx:yyy"):
     engagement URL/code mujhse lo (agar nahi diya), phir chalao:
       aiyzen init --target <TARGET> --bugcrowd <engagement-code> --platform bugcrowd
   - Warna local scope file se:
       aiyzen init --scope <scope-file> --target <TARGET> --platform <hackerone|bugcrowd|intigriti|other>
   - Phir batao kitne assets in-scope aur out-of-scope hain.

3) AUTOPILOT:
   - Run `aiyzen run --target <TARGET>` and follow it through
     recon -> rank -> surface -> hunt -> validate -> chain -> audit -> report.
   - Har checkpoint par "is this total kill?" aur "is every chain formally proven?"
     ka jawab do, aur tab tak chalao jab tak audit covered ho aur koi open P1 gap na bache.
   - Beech me status dikhao: aiyzen status --target <TARGET>

4) OBSIDIAN HUB (markdown vault; Obsidian app ki zaroorat nahi):
   - Run `aiyzen obsidian --target <TARGET>` and tell me the vault path.

5) WRAP UP:
   - Show `aiyzen status --target <TARGET>`.
   - Give me a short report: what was tested, findings, chains, and what is ready at
     READY_FOR_OPERATOR_REVIEW.
   - Kuch file mat karna; main file karunga.

RULES:
- Har request se pehle scope enforce karo (scope_check): default-deny, deny-wins.
- Sirf draft karo, kabhi submit mat karo.
- Har claim ke saath command + output rakho; "can/could" nahi, "done/demonstrated" likho.
- Sirf in-scope assets par kaam karo; out-of-scope ko touch mat karo.
```

## Notes

- The prompt is language-mixed (English + Roman Urdu) on purpose; any LLM reads it fine.
- `aiyzen init --bugcrowd` fetches the live scope and brief from the Bugcrowd Hacker
  API using `BUGCROWD_API_TOKEN`, so the recipient does not hand-type the scope.
- Everything runs through OpenCode: `aiyzen run` builds a prompt per phase and calls
  `opencode run --agent build`.
- The engine drafts; the operator files. Every run stops at READY_FOR_OPERATOR_REVIEW.

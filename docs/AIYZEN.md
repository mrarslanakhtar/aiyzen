# AIYZEN

AIYZEN is the command-line engine for this skill library. It turns a scope file into an autonomous campaign with deterministic gates, a chain ledger, an independent advisor checkpoint, a hostile reproduction gate, and a package the operator can file.

## Install

From a clone:

```bash
git clone https://github.com/mrarslanakhtar/aiyzen.git
cd aiyzen
./install.sh
```

One line:

```bash
curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/aiyzen/master/install.sh | bash
```

The installer:

- checks and installs core dependencies (`python3`, `git`, `curl`, `jq`, `dnsutils`, `openssl`);
- copies the engine to `~/.aiyzen`;
- creates `~/.local/bin/aiyzen`;
- creates the Obsidian vault, `Targets/` and `Inbox/` folders;
- adds the Obsidian MCP server to the OpenCode config when `obsidian-mcp` is available;
- links the skills into the five harness roots;
- generates OpenCode slash commands.

Options: `--home DIR`, `--bin DIR`, `--vault DIR`, `--no-skills`, `--no-deps`, `--no-obsidian`, `--uninstall`.

## First run

```bash
aiyzen doctor
aiyzen init --scope scope.md --target acme --platform hackerone
aiyzen run --target acme
aiyzen status --target acme
```

`aiyzen run` starts the autonomous loop. Use `--dry-run` to inspect the prompts without calling the model, and `--once` to stop after one phase.

## Commands

| Command | Job |
|---|---|
| `aiyzen init` | parse scope, create engagement, initialize campaign |
| `aiyzen run` | autonomous phase loop with budgets and checkpoints |
| `aiyzen status` | campaign phase, advisor decision, chain ledger |
| `aiyzen audit` | deterministic round audit |
| `aiyzen chain` | attack-chain ledger |
| `aiyzen advise` | advisor checkpoint decision |
| `aiyzen reality` | agreement-bias and proof check |
| `aiyzen gate` | hostile gate on the latest package |
| `aiyzen reports` | list packages |
| `aiyzen doctor` | environment and tool checks |
| `aiyzen skills` | list installed skills |
| `aiyzen update` | pull and relink |
| `aiyzen config` | show or set defaults |

## The loop

```text
scope -> recon -> rank -> surface -> hunt -> validate -> chain -> audit
                                                          |
                                                          v
                                                 advisor? -> report -> hostile -> done
                                                          ^              |
                                                          |              v
                                                          +---------- defects
```

Deterministic scripts own the numbers:

- `scope_check.py` decides in or out of scope.
- `round_audit.py` computes coverage and gaps.
- `chain_log.py` records nodes, edges, root cause, kill potential.
- `deep_check.py` decides when an advisor pass is due.
- `hostile_gate.py` checks package integrity and self-containment.
- `report_pack.py` hashes the package and runs the platform linter.
- `browse` (MCP) drives the operator's real browser for SPA routes, logged-in flows, clicks and downloads; pairing is the only human step (`scripts/install_browse.sh`).
- Caido on `127.0.0.1:8081` is the traffic layer: `scripts/caido_up.sh` starts it, selects a project and proves capture; history and replay come through the `caido` MCP server (`scripts/install_caido.sh`).
- The SubQ council (`subq-council`, `scripts/subq_sync.py`) syncs the official SubQ models with the whole campaign: `subq/subq-savant-1.4` (4M) reads the canonical snapshot of state + vault + hub + graph + skill catalogue and proposes candidates; `subq/subq-snap-1.3` (decision) scores the top 10 and picks the next move. Hourly tick with a snapshot-hash gate (no model call when unchanged).

The model decides the next test. The scripts decide when the test is missing or the reasoning has become a yes-man.

## Autonomy and checkpoints

AIYZEN runs until:

- the round or minute budget is reached;
- a P1 candidate needs a state-changing confirmation;
- scope changes;
- the audit is covered and no P1 follow-up is open;
- two rounds add no new host, endpoint, parameter, identity, finding or chain edge.

Every checkpoint is resumable from `state/campaign.json`. A failed hostile gate returns to the owning skill, rebuilds the package, and gates again.

## Configuration

```bash
aiyzen config
aiyzen config max_rounds 8
aiyzen config agent_cmd "opencode run --agent build --auto"
```

Defaults live in `~/.aiyzen/config.json`. Target state lives under `~/recon/<target>/`.

The Obsidian vault is configured automatically at install time:

```bash
aiyzen config vault
```

A target is mirrored with:

```bash
aiyzen status --target acme
```

or directly:

```bash
python3 ~/.aiyzen/scripts/obsidian_sync.py --target acme
```

## The one question

Every chain and report ends with:

> **Is this total kill?**

If yes, show the confirmed path to control, data or money. If no, name the cap. A sample is not total kill.

The second question is:

> **Are all attack-chains and reports formally proven end to end?**

If not, the defects return to the tester skills and the gate repeats.

## AIYZEN and the skills

The skills are the knowledge. AIYZEN is the engine that loads them, sequences them, enforces the gates and preserves the state. The operator can use the skills directly in a harness, or let AIYZEN drive them.

## Safety

AIYZEN is for authorized testing. The scope contract is enforced before requests. The agent drafts, the operator files. Nothing is submitted or sent by the engine.

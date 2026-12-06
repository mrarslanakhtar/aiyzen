# AIYZ

AIYZ is the command-line engine for this skill library. It turns a scope file into an autonomous campaign with deterministic gates, a chain ledger, an independent advisor checkpoint, a hostile reproduction gate, and a package the operator can file.

## Install

From a clone:

```bash
git clone https://github.com/mrarslanakhtar/aiyz.git
cd aiyz
./install.sh
```

One line:

```bash
curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/aiyz/master/install.sh | bash
```

The installer:

- checks and installs core dependencies (`python3`, `git`, `curl`, `jq`, `dnsutils`, `openssl`);
- copies the engine to `~/.aiyz`;
- creates `~/.local/bin/aiyz`;
- creates the Obsidian vault, `Targets/` and `Inbox/` folders;
- adds the Obsidian MCP server to the OpenCode config when `obsidian-mcp` is available;
- links the skills into the five harness roots;
- generates OpenCode slash commands.

Options: `--home DIR`, `--bin DIR`, `--vault DIR`, `--no-skills`, `--no-deps`, `--no-obsidian`, `--uninstall`.

## First run

```bash
aiyz doctor
aiyz init --scope scope.md --target acme --platform hackerone
aiyz run --target acme
aiyz status --target acme
```

`aiyz run` starts the autonomous loop. Use `--dry-run` to inspect the prompts without calling the model, and `--once` to stop after one phase.

## Commands

| Command | Job |
|---|---|
| `aiyz init` | parse scope, create engagement, initialize campaign |
| `aiyz run` | autonomous phase loop with budgets and checkpoints |
| `aiyz status` | campaign phase, advisor decision, chain ledger |
| `aiyz audit` | deterministic round audit |
| `aiyz chain` | attack-chain ledger |
| `aiyz advise` | advisor checkpoint decision |
| `aiyz gate` | hostile gate on the latest package |
| `aiyz reports` | list packages |
| `aiyz doctor` | environment and tool checks |
| `aiyz skills` | list installed skills |
| `aiyz update` | pull and relink |
| `aiyz config` | show or set defaults |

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

The model decides the next test. The scripts decide when the test is missing.

## Autonomy and checkpoints

AIYZ runs until:

- the round or minute budget is reached;
- a P1 candidate needs a state-changing confirmation;
- scope changes;
- the audit is covered and no P1 follow-up is open;
- two rounds add no new host, endpoint, parameter, identity, finding or chain edge.

Every checkpoint is resumable from `state/campaign.json`. A failed hostile gate returns to the owning skill, rebuilds the package, and gates again.

## Configuration

```bash
aiyz config
aiyz config max_rounds 8
aiyz config agent_cmd "opencode run --agent build"
```

Defaults live in `~/.aiyz/config.json`. Target state lives under `~/recon/<target>/`.

The Obsidian vault is configured automatically at install time:

```bash
aiyz config vault
```

A target is mirrored with:

```bash
aiyz status --target acme
```

or directly:

```bash
python3 ~/.aiyz/scripts/obsidian_sync.py --target acme
```

## AIYZ and the skills

The skills are the knowledge. AIYZ is the engine that loads them, sequences them, enforces the gates and preserves the state. The operator can use the skills directly in a harness, or let AIYZ drive them.

## Safety

AIYZ is for authorized testing. The scope contract is enforced before requests. The agent drafts, the operator files. Nothing is submitted or sent by the engine.

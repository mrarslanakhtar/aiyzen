# AIYS

AIYS is the command-line engine for this skill library. It turns a scope file into an autonomous campaign with deterministic gates, a chain ledger, an independent advisor checkpoint, a hostile reproduction gate, and a package the operator can file.

## Install

From a clone:

```bash
git clone https://github.com/mrarslanakhtar/arsenal-skills.git
cd arsenal-skills
./install.sh
```

One line:

```bash
curl -fsSL https://raw.githubusercontent.com/mrarslanakhtar/arsenal-skills/master/install.sh | bash
```

The installer:

- copies the engine to `~/.aiys`;
- creates `~/.local/bin/aiys`;
- links the skills into the five harness roots;
- generates OpenCode slash commands.

Options: `--home DIR`, `--bin DIR`, `--no-skills`, `--uninstall`.

## First run

```bash
aiys doctor
aiys init --scope scope.md --target acme --platform hackerone
aiys run --target acme
aiys status --target acme
```

`aiys run` starts the autonomous loop. Use `--dry-run` to inspect the prompts without calling the model, and `--once` to stop after one phase.

## Commands

| Command | Job |
|---|---|
| `aiys init` | parse scope, create engagement, initialize campaign |
| `aiys run` | autonomous phase loop with budgets and checkpoints |
| `aiys status` | campaign phase, advisor decision, chain ledger |
| `aiys audit` | deterministic round audit |
| `aiys chain` | attack-chain ledger |
| `aiys advise` | advisor checkpoint decision |
| `aiys gate` | hostile gate on the latest package |
| `aiys reports` | list packages |
| `aiys doctor` | environment and tool checks |
| `aiys skills` | list installed skills |
| `aiys update` | pull and relink |
| `aiys config` | show or set defaults |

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

AIYS runs until:

- the round or minute budget is reached;
- a P1 candidate needs a state-changing confirmation;
- scope changes;
- the audit is covered and no P1 follow-up is open;
- two rounds add no new host, endpoint, parameter, identity, finding or chain edge.

Every checkpoint is resumable from `state/campaign.json`. A failed hostile gate returns to the owning skill, rebuilds the package, and gates again.

## Configuration

```bash
aiys config
aiys config max_rounds 8
aiys config agent_cmd "opencode run --agent build"
```

Defaults live in `~/.aiys/config.json`. Target state lives under `~/recon/<target>/`.

## AIYS and the skills

The skills are the knowledge. AIYS is the engine that loads them, sequences them, enforces the gates and preserves the state. The operator can use the skills directly in a harness, or let AIYS drive them.

## Safety

AIYS is for authorized testing. The scope contract is enforced before requests. The agent drafts, the operator files. Nothing is submitted or sent by the engine.

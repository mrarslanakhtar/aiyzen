# AI engine landscape

A working comparison of open AI penetration-testing engines reviewed while building AIYZEN. The table records the strengths worth copying and the weaknesses worth avoiding. It is a design record, not a scoreboard.

## Engines reviewed

| Engine | Reported strength | Reported weakness | What AIYZEN adopts |
|---|---|---|---|
| [ARTEX](https://github.com/BaaRai/ARTEX) | planner/worker split, asset graph plus exploration graph, recorded HTTP evidence, approval gates, isolation | heavy self-hosted stack, web-first, setup cost | two-graph thinking, evidence binding, approval gates |
| [Strix](https://github.com/usestrix/strix) | multi-agent orchestration, dynamic validation, Docker sandbox, root agent delegates all testing | cloud/commercial gravity, token-heavy, less deterministic | root/worker separation, threat model, coverage reconciliation |
| [Shannon](https://github.com/KeygraphHQ/shannon) | source plus live exploit, "no exploit no report", independent critic, random adversarial sweeps | needs source, web/API focus | critic gate, no-exploit-no-report, random sweep |
| [CyberStrikeAI](https://github.com/a-wakeel/cyberstrikeai) | attack-chain modeling, knowledge base, MCP tools, replayable operations | complex, UI-heavy, many moving parts | chain model, knowledge reuse, replay |
| [HexStrike AI](https://github.com/0x4m4/hexstrike-ai) | 150+ tools, decision engine, attack-chain discovery, MCP | tool wrapper risk, reasoning depth varies | tool routing, decision engine |
| [PentAGI](https://github.com/vxcontrol/pentagi) | execution supervision, long-term memory, knowledge graph, sandbox | heavy, infrastructure-first | supervision, memory, graph |
| [Pentest Swarm](https://github.com/Armur-Ai/Pentest-Swarm-AI) | real swarm, blackboard, verification oracles, chain YAML | alpha, noise, resource cost | verification oracles, blackboard, chain templates |
| [ubench](https://github.com/uditgoenka/ubench) | script owns every number, gates, state machines, proof before "fixed" | developer/code focus, small surface | deterministic proof, score keeper, gates |
| [PentestGPT](https://github.com/GreyDGL/PentestGPT) | task tree, reasoning loop, benchmark presence | prompt-heavy, weak reproducibility | task decomposition |
| [CAI](https://github.com/aliasrobotics/cai) | agent framework, multi-agent patterns, broad tooling | framework, not an opinionated campaign | role patterns, human oversight |
| [RedAmon](https://github.com/samugit83/redamon) | attack-surface graph, Kali sandbox, approval gates | code/PR focus | graph-first surface, sandbox |
| [xalgorix](https://github.com/xalgorix/xalgorix) | 22-phase pipeline, exploit verification, CVSS reports | rigid pipeline | phase coverage, verification |
| [Dark-Moon](https://github.com/ASCIT31/Dark-Moon) | 50 specialists, evidence-checked attack-path graph | resource-heavy | specialist routing, evidence graph |
| [PentestAgent](https://github.com/GH05TCREW/pentestagent) | black-box, bug-bounty and red-team workflows | less deterministic proof | black-box workflow |
| [Zen AI Pentest](https://github.com/marketplace/actions/zen-ai-pentest) | multi-agent scanning and compliance reporting | scanner gravity | compliance framing |
| **AIYZEN** | scope contract, campaign controller, same-root-cause chains, advisor subagent, hostile zero-context gate, self-contained package, CLI install | new, smaller ecosystem | the combination above |

## The gap AIYZEN closes

Most engines are strong in one layer: orchestration, tool breadth, memory, or reporting. The common gaps are:

1. **Scope is prose, not code.** AIYZEN makes the contract machine-checked.
2. **Findings are collected, not composed.** AIYZEN requires the output of one finding to be the input of the next, under the same root cause.
3. **The model grades itself.** AIYZEN separates the author from the critic, the critic from the hostile gate, and the gate from the operator.
4. **Reports are not reproducible.** AIYZEN builds a hashed, self-contained package and reproduces it from the package alone.
5. **State is in the chat.** AIYZEN keeps the campaign in `~/recon` and mirrors it to notes.
6. **The engine is not installable.** AIYZEN installs with one command and exposes a real CLI.

## Design rules taken from the field

- The planner delegates; the worker touches the target.
- The threat model is shared and amended, not re-derived by every agent.
- Coverage is reconciled before finish.
- The critic re-verifies; it does not trust the author.
- A finding is not fixed until a script proves it.
- A chain is a dependency, not a co-location.
- The operator files; the engine drafts.

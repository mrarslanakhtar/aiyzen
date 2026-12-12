# 03 - Escalation

7 skills. They are one system: each owns one job and names the next by name, so a harness or planner never has to guess what to load.

| Skill | Owns | Hands to |
|---|---|---|
| `total-kill` | sequencing: one path from an unprivileged start to a terminal asset, the seven kill criteria, the kill score, the planner contract | `escalation-on-landing`, `chain-hunt`, `verification-gate` |
| `escalation-on-landing` | the per-class matrix (30 classes), the recursive loop protocol, mutation axes, the escalation ledger | `total-kill`, `chain-hunt`, `exploit-completion` |
| `escalation-attempts` | executing and recording one attempt | `escalation-on-landing`, `escalation-thinking` |
| `escalation-thinking` | forcing reconsideration of a weak finding through three lenses | `escalation-on-landing`, `chain-hunt` |
| `chain-hunt` | composing findings and proving each transition | `exploit-completion`, `total-kill` |
| `exploit-completion` | making one payload land (redirects, expected-outcome diff, change approach) | `hunt-variant`, `chain-hunt` |
| `phpinfo-to-rce` | the phpinfo-to-execution playbook | `escalation-on-landing`, `total-kill` |

Retired to pointers: `escalation-ladders` -> `escalation-on-landing`; `kill-shot` -> `total-kill`.

## How they compose

```text
total-kill          decides WHICH path and WHEN it is a kill
   |
escalation-on-landing   supplies the per-class ladder and the loop rules
   |
escalation-attempts     runs and records one attempt
escalation-thinking     forces a new lens when attempts stall
   |
exploit-completion   makes the payload land
hunt-variant         repeats the shape elsewhere
   |
chain-hunt           joins findings into one path
   |
verification-gate    proves it (part 04)
```

## Routing contract

Every skill in this part carries a `ROUTING AND BOUNDARY` section: what it owns, what it does not, and a gap-to-skill table. A gap with no named owner is a planning defect. The planner should read each skill's `Planner output` line to find the machine artifact it can dispatch from.

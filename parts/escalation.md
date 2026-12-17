# 03 - ESCALATION

10 skills.

| Skill | Purpose |
|---|---|
| `bug-chaining` | Standalone bug chaining skill — synthesized from omni-killchain, omni-references/chaining-impact, triage-validation, apex-hunter, web2-vuln-classes... |
| `chain-hunt` | Build, test and score attack chains from confirmed findings. A chain exists only when the output of one finding is accepted as the input of the nex... |
| `cross-company-impact-matrix` | Group-level kill planning across affiliated in-scope companies. Builds the per-company value table, the shared-infrastructure dependency graph, and... |
| `escalation-attempts` | Log and drive every escalation attempt for a finding so low and medium bugs are pushed toward their strongest reachable impact before the report. T... |
| `escalation-ladders` | Pointer only. Superseded by escalation-on-landing, which now owns the per-class escalation ladders, the capability lattice, the recursive loop disc... |
| `escalation-on-landing` | The single source for escalation. A finding is not a conclusion: every confirmed Medium/Low triggers an immediate recursive loop that mutates one p... |
| `escalation-thinking` | Force the engine to THINK about weak findings again and again. A Medium or Low can usually be made strong by iterating variants, escalating the cap... |
| `phpinfo-to-rce` | Chain phpinfo to RCE via exec check when info.php exposed. |
| `route-skills` | The dispatch map. Read before choosing any other skill: intent to skill, so a result is escalated, chained, proved or reported instead of stopping... |
| `total-kill` | The kill engine. A total kill is a demonstrated, repeatable, end-to-end path from an unprivileged start to a terminal asset with every hop evidence... |

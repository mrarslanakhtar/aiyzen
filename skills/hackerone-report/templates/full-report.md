# <Root cause> in <surface>: <impact>, <worst case>

---
* **Weakness:** CWE-<id> (<name>)
* **Severity:** **<Label>: CVSS 3.1 `<vector>` = <score>** on the <path> path, conditional on <assumption>; **<floor score> <floor label>** unconditional on the <other path>.
* **Affected assets:** `<asset identifier>` (<type>, <tier>); verified <read-only / with transactions> through `<endpoint>`.
* **Versions:** `<repo>@<commit>`, `<package>@<version>`, block `<number>`. Evidence level <0 to 5>.
* **Verified:** <date>, <date>.
---

# Summary

<!-- Pattern: Standard | Evidence-led | Path-led | Decision-led | Minimal. Keep the order: C-level paragraph, technical paragraph, remainder. -->
<!-- FIRST SENTENCE = the single most powerful sentence: the worst concrete consequence or what the attacker walks away with, first. Voice: we/our only (never I/my/mine); active; neutral and confident; no hedge words; humanized; triager-facing single document with everything embedded. -->

<C-level paragraph, 2 to 5 lines. Plain language: what is broken, who is affected, what they lose, and the worst case. No file names, no function names, no CWE.>

<Technical paragraph, 3 to 7 sentences. The exact control that is missing, where it is missing, what the code does instead, and what you executed. One or two numbers.>

- **Root cause:** <the control that is absent>
- **Impact:** <what an attacker can do>
- **Consequence:** <what the victim loses>
- **Worst case:** <the largest reachable outcome>

<One sentence for the fix. One sentence for the cost of leaving it unfixed.>

---

# Affected Code & Configuration

<One sentence on where the line numbers come from and where excerpts live.>

## The <signed preimages / request path / control> and its verifier

| Location | What it does |
|---|---|
| `<file>` lines <a> to <b> | <What it does wrong, not just where it lives> |
| `<file>` lines <a> to <b> | <...> |
| `<config>` | <Deployment or configuration fact that removes a control> |

---

# Actor Model

## Attacker

<Authentication level, network position, required knowledge, required state. Use AV/PR/UI vocabulary.>

## Victim

<Who loses what. Separate the identity misused from the state corrupted. Name second-order victims.>

---

# Expected vs Actual Behavior

## Expected

<What a correct implementation enforces, and where the canonical mechanism already exists in the system.>

## Actual

<What the implementation does instead, and why the check cannot distinguish the two states.>

---

# Root Cause Analysis

## The causal chain

Because `<control>` is absent at `<location>`, `<state>` is reachable by `<actor>`.

| Step | Location | Consequence |
|---|---|---|
| 1. <...> | `<file>` <lines> | <...> |
| 2. <...> | `<file>` <lines> | <...> |
| 3. <...> | `<file>` <lines> | <...> |

## <Optional: the internal contrast>

<Show the same mechanism implemented correctly for a neighbouring case, proving the omission is a coverage gap.>

## Different root cause

<Compare with the nearest sibling finding by mechanism, not symptom. State what this report analyses that the sibling does not.>

---

# Proof of Concept

<One sentence: what the reader will reproduce. No package references below this line.>

## Prerequisites

- <Toolchain and version>
- <Runtime and version>
- <Network access or none>
- <Disk or time>

### Step 01. <Verb the action>

```bash
<command>
```

We observed:

```text
<marker=true>
<stable hash or value>
```

**Proves:** <Observation>. <Why it matters>. <What it unlocks>.

### Step 02. <Verb the action>

```bash
<command>
```

We observed:

```text
<marker_OK>
```

**Proves:** <Observation>. <Why it matters>. <What it unlocks>.

### Step 03. <Verb the action>

```bash
<command>
```

We observed:

```text
<negative control rejected>
<positive case accepted>
```

**Proves:** <Observation>. <Why it matters>. <What it unlocks>.

---

# Supporting Evidence

<Optional. Detail, long tables, and secondary vectors that the PoC does not need. This section may reference package paths.>

---

# Impact

<!-- Pattern: Consequence stack | Scenario walkthrough | Quantified table | Chain delta | Compliance map. Keep the order: C-level paragraph, technical paragraph, remainder. -->
<!-- FIRST SENTENCE = the single most powerful sentence: the worst concrete consequence, first. -->

<C-level paragraph, 3 to 6 lines. Who loses what, how much, and the worst case, in plain language. No code names.>

<Technical paragraph. The mechanism and the precondition. What state is reachable, why the control fails, what you executed, and the numbers that make it real.>

## <Consequence 1>

<Who loses what. How much. How often. Precondition. Scale.>

## <Consequence 2>

<Who loses what. How much. How often. Precondition. Scale.>

## Scale

<Maximum controllable value, attacker capital, compounding. State the ceiling and whether it is reachable.>

---

# Severity + CVSS 3.1

**<Label>: <score>.** `<vector>`.

| Metric | Value | Justification |
|---|---|---|
| AV | <N/A/L/P> | <one line> |
| AC | <L/H> | <one line> |
| PR | <N/L/H> | <one line> |
| UI | <N/R> | <one line> |
| S | <U/C> | <one line> |
| C | <H/L/N> | <one line> |
| I | <H/L/N> | <one line> |
| A | <H/L/N> | <one line> |

**Unconditional floor:** <score> `<vector>`. <why it holds without the main assumption>.

| Assumption | If true | If false |
|---|---|---|
| <assumption> | <score> | <score or latent> |

**Program tier: <tier>.** <Quote the program's examples and state which are met verbatim, which are conditional, and which are not claimed.>

---

# What Is Not Claimed

- <Latent or unreachable path.>
- <Precondition not observed in production.>
- <Impact not executed.>
- <Scope not tested.>
- <Alternative explanation ruled out.>

---

# Duplicate Differentiation

| Dimension | This report | Nearest sibling |
|---|---|---|
| Root cause | <...> | <...> |
| Vulnerable transition | <...> | <...> |
| Prerequisite | <...> | <...> |
| Impact | <...> | <...> |
| Fix | <...> | <...> |

<One paragraph: same root cause or not, and why the impact is distinct.>

---

# Recommended Fix

1. **Minimal fix.** <Smallest change that closes the vulnerability. Name the function and value.>
2. **Structural fix.** <Change that prevents the class from returning.>
3. **Regression test.** <Test that fails before the fix and passes after.>

---

# Evidence Index

## Artifacts

| Artifact | Path |
|---|---|
| <Source trace> | `<path>` |
| <Test> | `<path>` |
| <Raw output> | `<path>` |
| <Figure> | `<path>` |

## Figure notes

<How the figures were produced, and from which text inputs.>

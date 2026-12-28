# <Root cause> in <surface>: <impact>, <worst case>

---
* **Weakness:** CWE-<id> (<name>)
* **Severity:** **<Label>: CVSS 3.1 `<vector>` = <score>**
* **Affected assets:** `<asset identifier>` (<type>)
* **Versions:** `<repo>@<commit>`. Evidence level <0 to 5>.
* **Verified:** <date>.
---

# Summary

<!-- Pattern: Standard | Evidence-led | Path-led | Decision-led | Minimal. Keep the order: C-level paragraph, technical paragraph, remainder. -->
<!-- FIRST SENTENCE = the single most powerful sentence: the worst concrete consequence or what the attacker walks away with, first. Voice: we/our only (never I/my/mine); active; neutral and confident; no hedge words; humanized; triager-facing single document with everything embedded. -->

<C-level paragraph, 2 to 5 lines. What is broken, who is affected, what they lose, and the worst case.>

<Technical paragraph, 3 to 5 sentences. The missing control, where it is, what the code does instead, and what you executed.>

- **Root cause:** <...>
- **Impact:** <...>
- **Worst case:** <...>

---

# Affected Code & Configuration

| Location | What it does |
|---|---|
| `<file>` lines <a> to <b> | <What it does wrong> |
| `<file>` lines <a> to <b> | <...> |

---

# Root Cause Analysis

Because `<control>` is absent at `<location>`, `<actor>` can reach `<state>`.

| Step | Location | Consequence |
|---|---|---|
| 1. <...> | `<file>` <lines> | <...> |
| 2. <...> | `<file>` <lines> | <...> |
| 3. <...> | `<file>` <lines> | <...> |

---

# Reproduction

## Steps

### Step 01. <Verb the action>

```bash
<command>
```

We observed:

```text
<marker>
```

**Proves:** <Observation>. <Why it matters>.

### Step 02. <Verb the action>

```bash
<command>
```

We observed:

```text
<marker>
```

**Proves:** <Observation>. <Why it matters>.

---

# Impact

<!-- Pattern: Consequence stack | Scenario walkthrough | Quantified table | Chain delta | Compliance map. Keep the order: C-level paragraph, technical paragraph, remainder. -->
<!-- FIRST SENTENCE = the single most powerful sentence: the worst concrete consequence, first. -->

<C-level paragraph, 3 to 6 lines. Who loses what, how much, and the worst case.>

<Technical paragraph. The mechanism, precondition, and numbers.>

## <Consequence 1>

<Actor, amount, repeatability, precondition.>

---

# Severity + CVSS 3.1

**<Label>: <score>.** `<vector>`.

<One line per metric, or a short paragraph justifying the two or three contested metrics.>

---

# What Is Not Claimed

<One paragraph naming the boundary: latent, lab-only, or precondition not observed.>

---

# Recommended Fix

<Smallest change that closes it, and the test that prevents regression.>

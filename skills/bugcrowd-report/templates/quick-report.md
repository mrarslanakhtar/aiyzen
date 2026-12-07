# <Root cause> in <target>: <impact>, <worst case>

---
* **Target:** `<in-scope target>`
* **VRT:** `<category > subcategory>` (default P<n>)
* **Severity:** **P<n>: CVSS 3.1 `<vector>` = <score>**
* **Asset:** `<specific asset>`
* **Version:** `<build/commit>`. Evidence level <0 to 5>.
* **Verified:** <date>.
---

# Summary

<!-- Pattern: Standard | Evidence-led | Path-led | Decision-led | Minimal. Keep the order: C-level paragraph, technical paragraph, remainder. -->

<C-level paragraph, 2 to 5 lines. What is broken, who is affected, what they lose, and the worst case.>

<Technical paragraph, 3 to 5 sentences. The missing control, where it is, what the code does instead, and what you executed.>

- **Root cause:** <...>
- **Impact:** <...>
- **Worst case:** <...>

---

# Target and Affected Surface

| Location | What it does wrong |
|---|---|
| `<endpoint / file>` | <What it does wrong> |
| `<endpoint / file>` | <...> |

---

# Expected vs Actual

**Expected:** <one paragraph.>

**Actual:** <one paragraph.>

---

# Steps to Reproduce

## Prerequisites

- <Toolchain and version>
- <Account and target>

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

<C-level paragraph, 3 to 6 lines. Who loses what, how much, and the worst case.>

<Technical paragraph. The mechanism, precondition, and numbers.>

## <Consequence 1>

<Actor, amount, repeatability, precondition.>

---

# What Is Not Claimed / OOS

<One paragraph naming the boundary and the likely OOS clause.>

---

# Remediation

<Smallest change that closes it, and the test that prevents regression.>

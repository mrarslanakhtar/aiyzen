# Bugcrowd Description Template

> **Length note (operator, 2026-12-16):** the Bugcrowd form HARD LIMIT is 25,000 characters.
> The 24,100-24,500 figure below is a cautionary working band, not the platform cap.
> CVSS stays in the full/base report and never appears in the Bugcrowd copy.
> This file is kept byte-faithful as provenance; the live rules are in `templates/bugcrowd-description.md`.



> Derive the Bugcrowd DESCRIPTION paste body from the full/base report (report-director output).
> Cap: 24,100–24,500 characters (cap 24,500). This template is a GUIDE with room to adjust —
> every section allows minor situational adjustment ("thori bohat gunjaish"). By-and-large follow
> the structure; adapt where the finding demands. Important sentences: **bold/italic**.
> No "What Is Not Claimed" / "Duplicate Differentiation" sections (self-killers — forbidden).
> Bounty request is OPTIONAL (not required - only if operator explicitly ask for this addition). Courtesy closing at the end.

---

# Summary

<PARAGRAPH 1 — 4/5 lines. Addressed to REGULAR READERS who can understand the issue from this
para alone. SIMPLE C-level PLAIN ENGLISH brief of the COMPLETE vulnerability or chain: what is
broken, who is affected, what they lose, and the worst case. **LEAD WITH THE WIN** — open with
what you proved + the payoff, NOT caveats. Assertive proof voice: "I proved / the store IS
anonymously readable" — never "might / could / appears to / seems". No file names, no function
names. **Put the important sentences in bold/italic.** Minor adjustment per situation is OK, but
by-and-large keep this shape.>

<PARAGRAPH 2 — 4/5 lines. For TECHNICAL readers and TRIAGERS: brief of the FULL MECHANISM — the
exact control that is missing, where it is missing, what the code does instead, and what you
executed. Additions via bullets/numbers if the situation demands. **Important sentences
bold/italic.**>

<OPTIONAL — 1/2 line additional paragraph: add ONLY if the report is extraordinary, does not fit
the two paragraphs above, and a change is truly necessary. Otherwise omit.>

**THE ATTACK PATH / THE KILL CHAIN.**

<2/3 lines: a simple walkthrough of the attack in plain language. THEN 6/7 steps below, each
mixing technical + C-level language (what the attacker does + what it achieves). Minor adjustment
per situation is OK.>

1. **<Step 1>** — <capability + host/identity>.
2. **<Step 2>** — <what was returned / next capability>.
3. **<Step 3>** — <secret theft / pivot>.
4. **<Step 4>** — <what the access opened>.
5. **<Step 5>** — <payoff, with the number>.
6. **<Step 6>** — <persistence / scale>.
7. **<Step 7 (optional)>** — <terminal impact>.

<2/3 lines: FIX SUGGESTIONS in simple + C-level mix language — what to fix, and the cost of
leaving it open.>

---

# The Target

<1/2 line: HIGH-LEVEL brief about the target company and scope.>

<4/5 lines: AFTER high-level research (use OSINT/recon skills - launch free models for subagents) — what the vulnerable
application/webapp/whatever DOES, what kind of DATA it holds, how its WORKING is, and any other
important things about the target. Name the owner and the consequence of losing it.>

## HOW IT WORKS

<The straight line from a single request to the final impact — and how each hop feeds the next.
Keep it tight; the Attack Path above already carries the chain.>

---

# Steps to Reproduce

## Mechanism

<One sentence: read-only statement + what the reader will reproduce. Each step shows the real
output.>

## Setup

<One or two sentences. Define the base URL, the tag and any helper once so each step stays short.>

```bash
TAG=<unique-tag>
BASE=https://<target>
<helper function>
```

<Negative control sentence that isolates the mechanism as the cause.>

## Step 1 — <Verb the action>

```bash
<command, non-interactive and copy-pasteable>
```

Result: `<machine-readable marker>`. **What this Proves:** <observation>. <why it matters>.

## Step 2 — <Verb the action>

```bash
<command>
```

**What this Proves:** <observations>. <why it matters>. <what it adds / it's relevancy in attack chain>

## Step 3 — <Negative control>

```bash
<command>
```

Result: `<rejected or absent>`. **What this Proves:** <the check still works, and the positive case is the
difference>.

<Add as many steps as the finding needs. Each step: real command + real output
+ a "What This Proves:" 2/3 sentences. Steps must be self-contained — a triager may never open the zip.>

---

# Impact

<PARAGRAPH 1 — 3/4 lines, C-level: who loses what, how much, and the worst case, in plain
language. No code names.>

<PARAGRAPH 2 — technical: the mechanism and the precondition — what state is reachable, why the
control fails, what you executed, and the numbers that make it real.>

## What the attacker gets
<One sentence: this is standing capability, not a single read. All executed, read-only.>

- **<Capability 1>** <scope and number>.
- **<Capability 2>** <scope and number>.
- **<Capability 3>** <the payoff, and the proof that it is live>.

## What was exposed

| Data | Volume | Why it matters |
|---|---|---|
| <Data class> | <count> | <the security consequence> |

<One paragraph: the scale, the comparison that makes it concrete, and the ceiling.>

## What is missing
<List the absent controls, not the limits of the claim. One control per bullet.>

- <No authentication on the state-changing action.>
- <No validation on the path field.>

## The worst case
<One paragraph: the largest reachable outcome in plain language, then why the P-level and the
impact class follow.>

## Severity
<The VRT category and its default priority, the P-level claimed, and the one reason it holds.
No CVSS vector: Bugcrowd rates with the VRT plus P1 to P5 taxonomy.>

## Detection
<What a defender would see, what leaves no trace, and the read-only discipline used during testing.
State that every command was rerun and matched the captures.>

---

# Remediation

1. **Minimal fix.** <Smallest change that closes the vulnerability.>
2. **Structural fix.** <Change that prevents the class from returning.>
3. **Secrets fix.** <Rotate exposed secrets, encrypt stored secrets, disable debug.>
4. **Regression test.** <Test that fails before the fix and passes after.>
5. **Detect and rotate.** <What to treat as disclosed, and what to alert on.>

---

<COURTESY CLOSING — 1/2 lines, warm + human (not formulaic): a genuine thank-you to the security
team + an open offer to help. Write it like a person, not a form. Example shape: "Thanks for the
care you put into this review — happy to run any extra tests or share more evidence if it helps."
Do NOT grovel or undersell; courtesy with confidence.>

---

## Template notes (guidance, not part of the paste body)

- **Cap:** 24,100–24,500 characters (cap 24,500). If over, trim from non-important sections: drop repeated
  output, internal IDs, anything the base already proves twice. NEVER cut the Summary verdict, the
  Impact backbone, the end-to-end proof, the negative control, or the courtesy closing.
- **Self-killers forbidden:** do NOT add "What Is Not Claimed" or "Duplicate Differentiation"
  sections. Negative checks (what is NOT claimed, duplicate/OOS reasoning) live in the engine
  ledger + README filing notes, NOT the description body.
- **Flexibility:** every section above allows minor situational adjustment. The structure is a
  floor/guide, not a cage — adapt line counts, step counts, and subsections to the finding. But
  keep the Summary verdict + Impact backbone + proof + negative control + courtesy closing.
- **Spine order:** Summary → The Target → Steps to Reproduce → Impact → Remediation → (optional
  Bounty request if operator explicitly ask for this addition) → Courtesy closing.
## VOICE — humanize + confident (apply to EVERY section)

**CONFIDENT:**
- Assertive proof voice: "I **proved** / **demonstrated** / **confirmed** / **executed** / **is**" — never "might / could / would / appears to / seems / arguably / possibly".
- **Lead with the win:** open the Summary with what you proved + the payoff, not caveats.
- Every claim carries a **number or a control** (count, size, negative control). "anonymously readable" → "789/789 listed, direct GET returns the doc with no cookie, wrong-key control = 403".
- Severity stated **without apology**: the P-level + the VRT category + the ONE reason, firm. Active voice, direct English grammar. No CVSS in a Bugcrowd copy.
- The ask is firm + respectful: "I respectfully request a bounty of $X" — not "I would like to maybe ask".
- Frame the negative control as confidence: "the control rules out coincidence."

**HUMANIZE:**
- First-person researcher voice — a person talking to the security team, not a form: "I tested this read-only", "happy to run more tests on request".
- **Vary sentence rhythm** — mix short punchy sentences with longer ones. Uniform cadence reads robotic. ("The store was open. Anyone could read it.")
- **Prose for narrative; bullets only for lists/counts/hops.** Bullets everywhere reads robotic.
- Natural connectors ("so", "but", "and") for flow; contractions sparingly ("it's", "doesn't").
- Courtesy that is genuine, not groveling — thank the team, offer help, but do not undersell.
- Never use anything that looks AI-written. No emojis, no em-dashes (—), no decorative symbols.

**BANNED WORDS / PHRASES (AI-cliché + hedge):**
- Hedge: `maybe, might, could, would, possibly, seems, should be able to, arguably, somewhat, generally, more or less, more than likely`.
- AI-cliché: `delve, leveraging, robust, seamless, comprehensive, crucial, pivotal, "it's worth noting", "in today's landscape", "tapestry", "game-changer", "unlock", "harness", "elevate", "furthermore", "moreover", "in conclusion"`.
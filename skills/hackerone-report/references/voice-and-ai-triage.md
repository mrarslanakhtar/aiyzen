# Voice and AI-Triage Resistance

Two readers matter: the human triager who decides severity, and the automated pass that routes, scores, or flags the report before a human sees it. Write for both without writing like a machine.

---

## The voice

Engineer to engineer. The reader is smart, busy, and skeptical. They have seen fifty reports this week and can smell a template.

| Do | Don't |
|---|---|
| Short sentences, one idea each | Long compound sentences with three clauses |
| Active voice: "The verifier accepts the bytes" | Passive: "The bytes are accepted by the verifier" |
| Concrete nouns: certificate, batch, cookie, grant | Abstraction: issue, weakness, flaw, problem |
| Numbers and identifiers | Adjectives: significant, severe, major, critical |
| Researcher voice, first person plural for executed work: "We ran", "Our request returns" | "I ran", "my test", "It was determined that" |
| State uncertainty explicitly | Hedge every sentence |
| Vary sentence length | Uniform 25-word sentences |
| One paragraph per idea | Walls of text |

Avoid: emoji, exclamation marks, rhetorical questions, "imagine", "think of it as", "in today's landscape", "it is worth noting", "let's dive in".

## Language rules (hard)

- **We/our only.** Use "we/our" for executed work. Never use "I/my/mine/me/myself".
- **Active voice, direct wording.** Name the actor and the object.
- **Neutral and confident.** No offensive framing, no defensive justification, no apology, no marketing language.
- **No hedge words:** could, might, may, possibly, probably, seems, appears, arguably, presumably, likely, maybe, perhaps, potentially, somewhat, generally, typically.
- **Humanized language.** Plain words, varied sentence length, concrete nouns and numbers. No AI tell phrases (see the banned vocabulary above).
- **Most powerful sentence first.** The first sentence of the Summary and of the Impact section is the worst concrete consequence or what the attacker walks away with.
- **Triager-facing single document.** Embed every exact request, response (status line, headers, body excerpt), control and number. Never reference internal files, internal state, other findings, task/campaign ids, internal tools or internal process words. No dependency on any external file, attachment or link.

---

## Banned vocabulary

These words appear so often in generated text that they weaken a report. Replace them with a specific noun or delete them.

| Word | Replace with |
|---|---|
| comprehensive | (delete) or list the thing |
| robust | (delete) or state the property |
| leverage | use |
| delve | examine, run, read |
| seamless | (delete) |
| holistic | (delete) |
| tapestry, landscape, realm | (delete) |
| moreover, furthermore, additionally | and, also, or a new sentence |
| crucial, pivotal, vital | (delete) or give the consequence |
| testament | evidence |
| navigate | handle, reach, traverse |
| utilize | use |
| facilitate | help, allow |
| myriad, plethora | many, or a number |
| underscore, highlight, showcase | show |
| cutting-edge, state-of-the-art | (delete) |
| game-changer | (delete) |
| in conclusion, overall | (delete) |
| it is important to note | (delete) |
| as an AI, as a language model | (delete; never mention) |

Also avoid the template phrases: "This report will", "The following sections", "In this report, we", "It should be noted", "Due to the fact that".

---

## Anchor lexicon

Every finding gets four to eight specific nouns that belong to it. They are the fingerprint that separates the report from a sibling.

| Finding | Anchors |
|---|---|
| Cross-network signature replay | commit certificate, gateway batch, bridge attestation, domain tag, batch id, debit clamp |
| Password reset takeover | reset token, host header, redirect host, token binding, expiry window |
| Tenant IDOR | tenant id, object owner, list endpoint, cursor, account switcher |
| Cache poisoning | cache key, unkeyed header, X-Forwarded-Host, TTL, edge node |
| LLM tool abuse | tool call, retrieval chunk, system prompt, markdown image, callback URL |

Rules:

- Use anchors in the title, the first paragraph, and each impact subsection.
- Do not repeat a generic word ("vulnerability", "issue", "flaw") when an anchor fits.
- Do not invent anchors the system does not use; take them from code, UI, or docs.

---

## The first 200 words

A triager decides whether to keep reading in the first screen. Write it in three parts.

1. **C-level paragraph, 2 to 3 lines.** What is broken, who is affected, what they lose, and the worst case. No file names, no function names, no CWE.
2. **Technical paragraph, 4 to 6 sentences.** The exact control that is missing, where it is missing, what the code does instead, and what you executed. One or two numbers.
3. **Navigation block.** A short bullet or numbered chain: root cause, impact, consequence, worst case. Then one sentence for the fix and one for the cost of leaving it unfixed.

No preamble, no scope statement, no methodology, no thanks.

---

## Paragraph and sentence limits

| Unit | Target | Hard limit |
|---|---|---|
| Sentence | 12 to 25 words | 40 words |
| Paragraph | 3 to 6 sentences | 6 sentences |
| Summary | 3 parts: C-level, technical, bullets | 6 sentences per paragraph |
| Impact | 3 parts: C-level, technical, consequences | 6 sentences per paragraph |
| Section | 1 to 3 screens | - |

A paragraph longer than six sentences is two paragraphs. A sentence longer than forty words is two sentences.

---

## House style

Reports are plain prose. Use normal punctuation and Markdown structure.

- No em dashes or en dashes in prose. Use a comma, period, colon, or parentheses.
- No arrows, checkmarks, warning signs, section signs, or decorative bullets.
- No emoji.
- No smart quotes. Use straight quotes.
- Write ranges with "to": "steps 1 to 4", not "steps 1-4".
- Standard Markdown headings, tables, and code fences are fine.

The goal is a report that reads like an engineer wrote it, not a slide deck.

---

## Formatting for the eye

- Separate top-level sections with `---`.
- Use tables for dense facts: locations, metrics, assumptions, comparisons.
- Use `##` subsections in every long section; a 60-line wall is unreadable.
- Use `### Step 01.` for reproduction steps, not `## 1.`.
- Never start a heading with a digit; some renderers treat it as a list.
- Put expected output in a ```text fence, commands in a ```bash fence.
- Bold only lead-ins (`**Proves:**`, `**Severity:**`), not whole paragraphs.
- No HTML. No `§`. No nested blockquotes.
- Keep code lines under 100 characters where possible.

---

## AI-triage resistance

Automated triage routes by title and first paragraph, matches against prior reports, and flags generic or low-evidence text. Defend on five fronts:

### 1. Unique title vocabulary

Use at least two anchors in the title. Do not reuse the title pattern of a prior report. If the obvious title is "Missing authorization on X", find the mechanism: *"X trusts a client-supplied role name"*.

### 2. Strip internal IDs

Remove `F001`, `H-12`, ticket numbers, and prior-report IDs from the body. Describe siblings by mechanism. Internal IDs invite a matcher to group reports that are actually distinct.

### 3. Machine-readable markers

Include `MARKER=true` and `MARKER_OK` lines in expected output. They make claims checkable and signal executed work.

### 4. Executed evidence in the first screen

A number, a hash, or a marker in the summary separates the report from a source-reading exercise.

### 5. Root-cause differentiation

State the nearest sibling and why the root cause differs. A matcher that sees a shared symptom still sees a distinct mechanism.

---

## Bad → good

**Bad:**

> In today's rapidly evolving landscape, access control is a crucial aspect of modern web applications. This report will delve into a comprehensive analysis of an IDOR vulnerability that could potentially allow an attacker to access sensitive data.

**Good:**

> The invoice endpoint authorizes by the `account_id` query parameter and never checks that the invoice belongs to the caller. Any authenticated user can read another tenant's invoice by changing one integer; we retrieved 12 invoices, including billing addresses and tax IDs, from a second account.

**Bad:**

> It is important to note that the signing process does not include a domain separator. This may lead to replay attacks in certain scenarios.

**Good:**

> The signed preimage is the bare SSZ encoding: no chain id, no domain tag, no message type. A signature made on testnet therefore verifies on mainnet, and we executed the replay: the same certificate finalises a block the receiving chain never voted for.

---

## Tone traps

| Trap | Fix |
|---|---|
| Overclaiming | "We executed X" only for what you executed |
| Underclaiming | State the demonstrated impact; do not apologize for it |
| Marketing | No "revolutionary", "powerful", "unprecedented" |
| Academic | No "we posit", "it follows that", "henceforth" |
| Legal | No "shall", "hereby", "pursuant to" |
| Apologetic | No "unfortunately", "sadly", "regrettably" |
| Meta | No "this report", "the author", "the researcher" |

---

## Final read-aloud test

Read the Summary aloud. If you stumble, the sentence is too long. If you would not say it to a colleague, rewrite it. If it sounds like a press release, cut adjectives until it sounds like a bug.

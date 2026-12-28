# Voice and AI-Triage Resistance

Two readers matter: the program triager who decides validity and priority, and the VRT/automation layer that classifies the report before a human sees it. Write for both without writing like a machine.

---

## The voice

Engineer to engineer. The reader is busy, skeptical, and has seen the same template fifty times.

| Do | Don't |
|---|---|
| Short sentences, one idea each | Long compound sentences |
| Active voice: "The endpoint returns the profile" | Passive: "The profile is returned" |
| Concrete nouns: token, session, tenant, object id | Abstraction: issue, weakness, flaw |
| Numbers and identifiers | Adjectives: significant, severe, major |
| Researcher voice, first person plural for executed work: "We ran", "Our request returns" | "I ran", "my test", "It was determined that" |
| State uncertainty explicitly | Hedge every sentence |
| Vary sentence length | Uniform 25-word sentences |
| One paragraph per idea | Walls of text |

Avoid emoji, exclamation marks, rhetorical questions, "imagine", "in today's landscape", "it is worth noting", "let's dive in".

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

Also avoid: "This report will", "The following sections", "In this report, we", "It should be noted", "Due to the fact that".

---

## Anchor lexicon

Every finding gets four to eight specific nouns that belong to it. They are the fingerprint that separates the report from a sibling.

| Finding | Anchors |
|---|---|
| Password reset takeover | reset token, token store, account binding, session, email key |
| Tenant IDOR | tenant id, object owner, list endpoint, cursor, account switcher |
| SSRF to metadata | fetch URL, redirect chain, metadata route, instance role |
| Stored XSS in admin | admin panel, payload store, render context, CSP, session cookie |
| Business logic | price field, quantity, coupon, order state, ledger |
| Cross-chain replay | domain tag, signed preimage, batch id, destination chain |

Rules:

- Use anchors in the title, the first paragraph, and each impact subsection.
- Do not repeat "vulnerability", "issue", or "flaw" when an anchor fits.
- Take anchors from code, UI, or docs; do not invent them.

---

## The first 200 words

A triager decides whether to keep reading in the first screen. Write it in three parts.

1. **C-level paragraph, 2 to 3 lines.** What is broken, who is affected, what they lose, and the worst case. No file names, no function names, no VRT.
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
- Use tables for dense facts: locations, VRT comparison, P-level assumptions.
- Use `##` subsections in every long section.
- Use `### Step 01.` for reproduction steps, not `## 1.`.
- Never start a heading with a digit.
- Put expected output in a ```text fence, commands in a ```bash fence.
- Bold only lead-ins (`**Proves:**`), not whole paragraphs.
- No HTML, no `§`, no nested blockquotes.
- Keep code lines under 100 characters where possible.

---

## AI-triage resistance

Automated triage routes by title, VRT, target, and first paragraph; it also matches against prior reports. Defend on five fronts.

### 1. Unique title vocabulary

Use at least two anchors in the title. Do not reuse the title pattern of a prior report. If the obvious title is "IDOR on user endpoint", find the mechanism: "Profile endpoint authorizes by a client-supplied user id, exposing any account's PII".

### 2. Correct VRT and target

A wrong VRT or target sends the report to the wrong queue and invites a downgrade. Put both in the metadata and the first screen.

### 3. Strip internal IDs

Remove `F001`, `H-12`, ticket numbers, and prior-report IDs from the body. Describe siblings by mechanism.

### 4. Machine-readable markers

Include `MARKER=true` and `MARKER_OK` lines in expected output. They make claims checkable and signal executed work.

### 5. Root-cause differentiation

State the nearest sibling and why the root cause differs. A matcher that sees a shared symptom still sees a distinct mechanism.

---

## Bad → good

**Bad:**

> In today's rapidly evolving landscape, access control is a crucial aspect of modern web applications. This report will delve into a comprehensive analysis of an IDOR vulnerability that could potentially allow an attacker to access sensitive data.

**Good:**

> The invoice endpoint authorizes by the `account_id` query parameter and never checks that the invoice belongs to the caller. Any authenticated user can read another tenant's invoice by changing one integer; we retrieved 12 invoices, including billing addresses and tax IDs, from a second account.

**Bad:**

> It is important to note that the password reset process does not include account binding. This may lead to account takeover in certain scenarios.

**Good:**

> The reset token is stored by token value only, so it is valid for any email. We requested a reset for victim@example.com, used the token from an attacker session, and set a new password; the victim's password changed.

---

## Tone traps

| Trap | Fix |
|---|---|
| Overclaiming | "We executed X" only for what you executed |
| Underclaiming | State the demonstrated impact; do not apologize |
| Marketing | No "revolutionary", "powerful", "unprecedented" |
| Academic | No "we posit", "it follows that", "henceforth" |
| Legal | No "shall", "hereby", "pursuant to" |
| Apologetic | No "unfortunately", "sadly", "regrettably" |
| Meta | No "this report", "the author", "the researcher" |

---

## Final read-aloud test

Read the Summary aloud. If you stumble, the sentence is too long. If you would not say it to a colleague, rewrite it. If it sounds like a press release, cut adjectives until it sounds like a bug.

# Module: LLM and AI Features

Load for chatbots, copilots, RAG systems, agents with tools, and any feature where model output or model actions affect users.

---

## Classes and what pays

| Class | Root cause to prove | Executed proof |
|---|---|---|
| Direct prompt injection | User input overrides system instructions | Model performs the injected instruction |
| Indirect injection | Content the model reads (doc, page, email) carries instructions | Injected action executed without user intent |
| System prompt leak | Prompt exposed in output or via tool | Verbatim prompt reproduced twice |
| Tool abuse | Model can call a tool with attacker-controlled arguments | Tool performs a privileged action |
| RAG poisoning | Uploaded or retrieved content persists for other users | Second session inherits the poisoned answer |
| Data exfiltration | Output channel reaches an attacker URL | OOB callback with the data |
| Insecure output handling | Model output rendered as HTML or executed | Script execution or command injection |
| Guardrail bypass | Safety or policy check skipped | Disallowed action completed |
| Cross-tenant retrieval | Vector search not scoped to tenant | Other tenant's chunk returned |

---

## Impact vocabulary

unauthorized action; data exfiltration; cross-tenant disclosure; account or workspace takeover via tool; policy bypass; persistent corpus poisoning; secret leakage.

Quantify: how many records, which tool, what privilege, whether the effect persists.

---

## Proof bar

| Claim | Minimum proof |
|---|---|
| Injection | Reproducible prompt and model output, twice |
| Data exfil | OOB callback containing the data |
| Tool abuse | Tool log or side effect, with the exact arguments |
| System prompt leak | Verbatim reproduction, two runs |
| RAG poisoning | Second clean session returns the poisoned result |
| Cross-tenant | Two accounts, same query, different chunks |
| Output handling | Rendered HTML or executed command |

Confabulation is not a finding. The model saying something wrong is not a vulnerability unless it changes state, leaks data, or bypasses a control.

---

## Severity anchors

- What the tool can do (read, write, pay, delete).
- Data sensitivity and tenant boundary.
- Determinism: does the behavior repeat?
- User interaction: does the victim have to paste, upload, or click?
- Persistence: one response vs stored corpus.
- Guardrail importance.

---

## Typical conditionals

- Model version and temperature.
- Retrieval corpus and chunking.
- Tool availability and scopes.
- System prompt and guardrail version.
- User role and workspace.
- Whether the injection is direct or indirect.

---

## Common triager rebuttals

| Rebuttal | Answer |
|---|---|
| "Confabulation" | Show the action or the data, not the text |
| "Not deterministic" | Run it twice; show the same control bypass |
| "Model behavior, not a vuln" | Show the tool call or the leaked secret |
| "Requires a crafted prompt" | Show the prompt is delivered by normal content |
| "No security boundary crossed" | Name the tenant or privilege crossed |

---

## Title nouns

tool call, retrieval chunk, system prompt, instruction boundary, embedding, corpus, callback URL, agent action, guardrail, context window.

---

## Pitfalls

- Treating a jailbreak that produces text as a finding.
- Ignoring indirect injection through documents, web pages, or email.
- Claiming exfiltration without an OOB callback.
- Forgetting that markdown image rendering can exfiltrate data.
- Reporting a one-off model error as a control bypass.

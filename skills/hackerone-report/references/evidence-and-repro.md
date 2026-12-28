# Evidence and Reproduction

The reproduction is the report. Everything else is commentary.

---

## Proof levels

| Level | Name | Definition | Acceptable for |
|---|---|---|---|
| 0 | Theoretical | No source review, no test | Nothing; rewrite |
| 1 | Source-supported | The mechanism exists in code, reasoned from source | Low/Medium mechanisms; never Critical alone |
| 2 | Environment-confirmed | Reproduced in a lab or controlled environment | Medium; High with a live path |
| 3 | Controlled reproduction | Deterministic test with stable output | High |
| 4 | End-to-end demonstrated | Full path in a faithful environment, with victim state change | Critical |
| 5 | Independently cross-checked | Reproduced from the package alone by a second run, or against production state | Extreme |

Put the level in the metadata block and the highest level reached per claim in the claim ledger. Never average levels.

---

## Claim ledger

Before drafting, build this table. It is the contract between the report and the evidence.

| Claim | Type | Level | Artifact | Procedure |
|---|---|---|---|---|
| Signed bytes contain no chain id | Observed | 5 | `logs/probe.log` | compiled encoder, four encodings |
| A certificate from A verifies on B | Observed | 4 | `evidence/cert/run.log` | Rust test |
| The batch drains another depositor | Observed | 4 | `evidence/batch/run.log` | Foundry test |
| Mainnet deployment will reuse the key | Inferred | - | deployment addresses | inference, stated as such |
| An operator could reuse a validator key | Derived | 2 | registry source | source plus live state |

Types:

- **Observed:** you ran it and recorded the output.
- **Derived:** deterministic reasoning from observed evidence.
- **Inferred:** evidence-supported interpretation.
- **Hypothetical:** not yet established.
- **Unverified:** incomplete, stale, or disputed.

Never upgrade a type silently. Repetition is not evidence. Documentation is not evidence. A prior session's conclusion is not evidence.

---

## Determinism

A reproduction that changes between runs is not a reproduction.

| Source of drift | Fix |
|---|---|
| Random keys | `PrivateKey::from([i+1; 32])`, fixed seed, fixed mnemonic |
| Timestamps in output | Remove from assertions; print only stable fields |
| Random salts or nonces | Fixed salt array, fixed counter |
| Network state | Pin block number; cache the response |
| Dependency versions | Pin commit, lockfile, toolchain file |
| Hash-map ordering | Sort before printing |
| Locale or timezone | Set `LC_ALL=C`, UTC |
| Absolute paths | Relative to the package root |

Every stable identifier (hash, address, digest) is repeated in the report so a reviewer can compare without trusting the log.

---

## Self-containment

The **Proof of Concept** section must run without opening a single attachment.

Rules:

- Zero references to `evidence/`, `logs/`, `poc/`, `screenshots/`, `repro/`, `reference/`.
- Source the test needs is embedded in a heredoc, or fetched from a pinned public commit.
- Commands create their own directories and clean up if needed.
- Prerequisites are listed with versions.
- If the test lives in the package, the PoC still writes or copies it inline; it never says "see `poc/...`".

The whole report is a triager-facing single document: it embeds every request, response, status line, body excerpt, control and number, and never relies on another file, attachment or link. Internal references (state/tests/..., 01_recon/..., /home/..., evidence/..., F123, finding #123, PoE, binding, ARTEX, AIYZEN, hostile gate, ready_for_operator_review) must not appear.

---

## Step anatomy

Each step has five parts:

1. **Purpose:** one sentence, imperative.
2. **Command:** exact, copy-pasteable, non-interactive.
3. **Expected output:** a fenced block with the lines that matter.
4. **Proves:** 2–3 sentences: observation, relevance, consequence.
5. **Boundary:** what the step does not show, when it matters.

Example:

```markdown
### Step 04. Run: the preimage carries no chain identity

```bash
python3 verify.py --search-chain-ids
```

We observed:

```text
CONTAINS_chain_a_be32=false
CONTAINS_chain_b_be32=false
```

**Proves:** neither chain id appears in the preimage in any byte order or width,
so both networks sign the same bytes for the same vote. This is the root cause
in one observation: the signature is bound to the vote, not to the chain that
produced it.
```

A one-sentence `Proves:` states what happened but not why it matters. Use three sentences when the observation is subtle or the consequence is contested.

---

## Markers

Use uppercase, greppable markers for the claims a reviewer will check:

```text
GROUND_TRUTH_MATCH=true
CERTIFICATE_REPLAY_ACCEPTED=true
BATCH_CROSS_CHAIN_REPLAY_OK
UNBACKED_CREDIT_OK
UNBOUNDED_MINT_OK
```

Rules:

- One marker per claim, stable across runs.
- `_OK` for a demonstrated effect; `=true/false` for a boolean property.
- Print the marker only after the assertion passes, or print the value and assert separately.
- Repeat the key markers in the report's Impact section so text and output agree.

---

## Negative control

Every strong reproduction includes a control that shows the check still works:

- tamper one byte of the signed payload and show rejection;
- use the wrong key and show rejection;
- use the wrong chain and show rejection;
- submit the unmodified payload and show acceptance.

Without a control, a reviewer cannot tell whether the system accepts everything or only the replayed case.

---

## Clean-sandbox protocol

Run this before delivery, from the final zip, not the working tree.

```bash
rm -rf /tmp/repro && mkdir -p /tmp/repro/home
cd /tmp/repro && unzip -q /path/to/SUBMISSION.zip
cd SUBMISSION
sha256sum -c SHA256SUMS.txt
# fresh HOME so no cached keys, configs, or tool state
export HOME=/tmp/repro/home
# run every PoC step verbatim, then the package lab
```

Check:

- every command exits zero;
- every expected marker appears;
- no step needs a file outside the package;
- no step needs a path from the author's machine;
- the lab builds from scratch (or from the pinned dependency cache);
- the checksum manifest verifies every file.

Record the result in the package README: date, clean home, marker list, pass count.

---

## Package layout

```
<slug>_p<sev>.md              # the argument
README.md              # triager guide, must match the report
poc/                   # scripts and sources used by the PoC
logs/                  # raw outputs cited by the report
evidence/              # tests, traces, analyses cited outside the PoC
screenshots/           # rendered excerpts, with input text
SHA256SUMS.txt         # every file
```

Rules:

- `README.md` and `<slug>_p<sev>.md` must agree on severity, step count, and file count. A stale README is a credibility defect; check it after every edit.
- Raw logs are unedited. If they contain local paths, say so once.
- Screenshots have a text input file so they can be re-rendered.
- The manifest is generated last and verifies inside the zip.

---

## Common failures

| Failure | Symptom | Fix |
|---|---|---|
| **Stale README** | README says Medium 6.8; report says Critical 10.0 | Regenerate the README from the report; add it to the lint pass |
| **Missing dev-dependency** | `cargo test` fails on a clean clone | Insert the dependency in the command, guarded by a grep |
| **Absolute path** | `/home/author/...` in a script | Use `$HOME` or package-relative paths |
| **Non-deterministic key** | A different hash every run | Fixed seed |
| **Network at test time** | RPC rate limit changes output | Pin the block; cache the response |
| **Untested package** | Works in the working tree, fails from the zip | Clean-sandbox run from the zip |
| **Expected output drift** | Report shows a hash the test no longer prints | Re-run and update both, or pin the input |
| **Hidden attachment** | PoC says "see evidence/" | Inline the artifact |

---

## Reproduction checklist

- [ ] Prerequisites list toolchain, versions, network, disk.
- [ ] Every command non-interactive and copy-pasteable.
- [ ] Every step has expected output and a 2–3 sentence `Proves:`.
- [ ] At least one negative control for the core claim.
- [ ] Fixed keys, salts, blocks, commits.
- [ ] Stable hashes repeated in the report.
- [ ] Zero package references inside the PoC.
- [ ] Clean-sandbox run from the final zip passes.
- [ ] Checksums verify inside the zip.
- [ ] README matches the report.

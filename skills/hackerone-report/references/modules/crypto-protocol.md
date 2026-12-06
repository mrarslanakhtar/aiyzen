# Module: Crypto and Protocol

Load for signature schemes, key management, consensus protocols, and cryptographic primitives outside smart contracts.

---

## Classes and what pays

| Class | Root cause to prove | Executed proof |
|---|---|---|
| Domain separation | Signed bytes lack chain, type, or context tag | Same signature verifies in two domains |
| Nonce reuse | Deterministic nonce repeats across messages | Key recovered from two signatures |
| Signature malleability | Malleable encoding accepted | Altered signature still verifies |
| Key management | Weak derivation, storage, or rotation | Key recovered or reused |
| Replay | No nonce, expiry, or session binding | Same message accepted twice |
| Consensus safety | Conflicting values finalised at one height | Two certificates verify |
| Consensus liveness | Threshold or timeout flaw | Zero decisions under stated conditions |
| Threshold signature | Aggregation accepts duplicate or missing shares | Invalid quorum accepted |
| Hash collision or length extension | Weak construction | Two inputs share a digest, or MAC forged |
| Randomness | Predictable seed or modulo bias | Outcome predicted or biased |

---

## Impact vocabulary

signature forgery; cross-domain replay; key recovery; safety failure; liveness halt; validator impersonation; invalid quorum; supply or balance corruption.

Quantify: threshold crossed, keys affected, value at risk, repeatability.

---

## Proof bar

| Claim | Minimum proof |
|---|---|
| Domain separation | Same bytes and signature verified under two contexts |
| Nonce reuse | Two signatures with the same `r`; recovered key matches |
| Malleability | Altered signature accepted by the verifier |
| Replay | Same message accepted twice; state changes |
| Safety | Two conflicting certificates verify at one height |
| Liveness | Honest nodes make zero decisions for N rounds |
| Threshold | Invalid share set accepted |

Use fixed vectors. Print the bytes, the digest, and the verification result. Show the negative control: a one-byte change rejected.

---

## Severity anchors

- Threshold crossed (1/3, 2/3, majority).
- Value at risk or supply affected.
- Key reuse probability and operator control.
- Whether the effect is safety or liveness.
- Repeatability and persistence.
- Whether the flaw is in the protocol or one client.

---

## Typical conditionals

- Same key registered in two networks or domains.
- Same genesis or fork version.
- Validator set overlap.
- Client version and deployment.
- Network phase (testnet vs mainnet).

---

## Common triager rebuttals

| Rebuttal | Answer |
|---|---|
| "Theoretical" | Show the verification result on real bytes |
| "Requires key reuse" | State it as a precondition; score the floor |
| "Known design" | Quote the doc comment or adjacent domain tag |
| "No live overlap" | Label latent; show the registry permits it |
| "Only liveness" | Show the halt under stated criteria |

---

## Title nouns

preimage, domain tag, chain id, nonce, certificate, vote, proposal, threshold, share, key derivation, signature scheme.

---

## Pitfalls

- Confusing byte identity with acceptance; verify through the production rule.
- Reporting a hash equality without showing what verifies it.
- Ignoring endianness when searching for a chain id.
- Claiming key recovery from a single signature.
- Forgetting that a latent defect still has an unconditional floor.

# Module: Web3

Load for smart contracts, protocol clients, consensus, bridges, and any finding where value moves on-chain.

---

## Classes and what pays

| Class | Root cause to prove | Executed proof |
|---|---|---|
| Access control | Missing modifier, wrong owner, unprotected initializer | Attacker calls the privileged function |
| Accounting desync | Invariant broken between shares, balances, and supply | Share price or balance diverges; attacker withdraws more |
| Reentrancy | State updated after external call | Repeated withdrawal or double spend |
| Oracle | Spot price or stale feed trusted | Manipulated price changes collateral or liquidation |
| Upgrade / proxy | Unprotected admin, storage collision, initializer | Implementation replaced or state corrupted |
| Signature / domain | Missing chain id, domain, nonce, or type | Cross-domain or cross-network replay |
| Consensus | Vote or certificate accepted without domain binding | Conflicting commits or liveness halt |
| Bridge | Attestation or burn intent unbound to chain/contract | Mint without deposit, or double spend |
| Economic | Incentive or rounding error | Profitable attack with stated capital |
| Randomness | Predictable seed | Outcome controlled by attacker |

---

## Impact vocabulary

fund loss; unbacked mint; insolvency; bad debt; value extraction; safety failure; liveness halt; governance capture; validator-set takeover; supply inflation; locked funds.

Quantify in token units, USD at a stated price, basis points of TVL, or voting power. State the ceiling and the repeatability.

---

## Proof bar

| Claim | Minimum proof |
|---|---|
| Fund loss | Foundry test with balances before/after, exact delta |
| Unbacked mint | Total supply and backing before/after |
| Accounting bug | Invariant assertion that fails |
| Access control | Attacker address calls the function; event emitted |
| Reentrancy | Nested call trace, doubled effect |
| Oracle manipulation | Price path and resulting state |
| Replay | Same signature verified in two domains; state changes |
| Consensus | Two conflicting certificates verify, or zero decisions |
| Bridge | Mint on destination with no source deposit |

Pin the block. Use a fork when live state matters. Show the control: wrong chain, wrong signer, or tampered payload rejected.

---

## Severity anchors

- Value at risk (TVL, pool balance, supply).
- Repeatability (one-shot, per block, unbounded).
- Capital required and whether it is recoverable.
- Precondition: key reuse, deployment address, liquidity, oracle liveness.
- Governance or validator threshold crossed.
- Whether the effect compounds.

---

## Typical conditionals

- Same signer key or admin key on two deployments.
- Same contract address and domain across chains.
- Liquidity depth sufficient for the manipulation.
- Oracle update window.
- Bridge attester set shared across domains.
- Implementation upgrade pending.

---

## Common triager rebuttals

| Rebuttal | Answer |
|---|---|
| "Admin can fix it" | Show the window before the fix and who is exposed |
| "Known design" | Quote the design intent that the behavior violates |
| "Not deployed yet" | State it as conditional; score the unconditional path |
| "Requires a key" | Classify the key holder and the realistic compromise path |
| "Theoretical" | Show the executed state transition |
| "Rounding dust" | Quantify and show repeatability |
| "Duplicate of the admin finding" | Root-cause table: authorization vs accounting |

---

## Title nouns

certificate, batch, attestation, precompile, proxy admin, implementation slot, mint authority, domain tag, nonce, invariant, share price, collateral factor, validator set, voting power.

---

## Pitfalls

- Confusing a code smell with an executable path.
- Reporting a vulnerability that the admin can pause, without noting the pause window.
- Ignoring decimal scaling between native and token representations.
- Assuming a fork block equals production after the next upgrade.
- Scoring the `uint256` maximum instead of the reachable amount.
- Forgetting that a failed transaction still costs gas and may be the attacker's goal.

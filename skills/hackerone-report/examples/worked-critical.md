# Worked Example: Cross-Network Batch Replay

A complete full-tier report, anonymized. Product names and numbers are illustrative; the structure and argument are the point. Read it as a model, not as evidence.

---

# Transfer batches are signed without a chain tag: a testnet batch replays on mainnet and drains another depositor's backing

---
* **Weakness:** CWE-345 (Insufficient Verification of Data Authenticity)
* **Severity:** **Critical, CVSS 3.1 `AV:N/AC:L/PR:N/UI:N/S:C/C:N/I:H/A:H` = 10.0** on the batch path, conditional on the first mainnet Gateway reusing the testnet batch signer key, wallet address and domain 7; **8.7 High once a validator key is reused** on the consensus path.
* **Affected assets:** `github.com/example/meridian-node` (SOURCE_CODE, Tier A); verified read-only through `rpc.testnet.meridian.example`.
* **Versions:** node `abc1234`, protocol `1.0.0`, block `1000000`. Evidence level 5.
* **Verified:** 2026-10-11, 2026-12-04.
---

# Summary

Meridian signs transfer batches, bridge attestations and consensus votes over bytes that carry no chain identity. A message signed for one network verifies on any other network that shares the same key. An attacker can turn that into a repeatable Wallet drain, a consensus safety failure, or an unbacked USDX mint.

The verifier checks Ed25519 over the bare SSZ encoding. `Vote::to_sign_bytes()`, `Proposal::to_sign_bytes()` and the Gateway batch domain never include a chain identifier, and `SignRequest` carries only `message`. We executed three consequences. A four-signature certificate from network A verifies on B for a value B never voted for. A testnet batch replays on mainnet, clamps its debit and drains another depositor's backing. A bridge attestation mints `2^200` plus three `10^30` with no deposit.

- **Root cause:** the signed preimage has no chain or domain tag.
- **Impact:** a valid signature is accepted on every network that shares the key or deployment.
- **Consequence:** safety failure, repeatable drain, and unbounded mint.
- **Worst case:** a mainnet Gateway deployment that reuses the testnet signer and domain pays out an unbacked balance.

The fix is to sign the chain id and reject a mismatch. Left unfixed, every network that shares a signer or operator key inherits the replay.

---

# Affected Code & Configuration

Line numbers are at the pinned commit. Excerpts with full context are in `evidence/source_trace.txt`.

## The signed preimage and its verifier

| Location | What it does |
|---|---|
| `crates/types/src/batch.rs` lines 34 to 45 | Declares `TransferBatch` with `deltas`, `batch_id`, `token`, `wallet`; no chain field |
| `crates/types/src/batch.rs` lines 83 to 93 | `to_sign_bytes()` returns the bare SSZ encoding; adds no domain or tag |
| `crates/gateway/src/client.rs` lines 230 to 231 | Builds `SignRequest { message }`; the wire type has no chain field |
| `crates/gateway/src/verify.rs` line 42 | Verifies Ed25519 over exactly those bytes; no domain reconstruction |
| `configs/app.production.yaml` | Signer bound to `0.0.0.0` with TLS disabled |
| `contracts/Batches.sol` lines 114 to 165 | EIP-712 domain uses `chainId = 0`; the same signature is valid on every deployment |

---

# Actor Model

## Attacker

Network-reachable and unauthenticated (`AV:N`, `PR:N`). The attacker needs no account and no key. They observe a signed batch on network A, or request one through the plaintext signer, then submit the same calldata and signature to network B.

## Victim

Two parties. The signer identity, whose signature is counted on a network it did not sign for, and the destination depositor, whose backing pays the unbacked credit. The attacker needs only a captured signature and a shared deployment.

---

# Expected vs Actual Behavior

## Expected

A signed batch should commit to the chain it was made for, so a signature lifted from testnet is rejected on mainnet. The canonical construction is a domain over chain id, contract address and message type, which the codebase already computes for other message kinds.

## Actual

The signed bytes are the bare SSZ encoding. Both the encoder and the verifier take no chain parameter, so the same input yields the same bytes everywhere, and acceptance is unconditional.

---

# Root Cause Analysis

## The causal chain

Because the chain id is absent from the signed payload, the verifier cannot distinguish deployments.

| Step | Location | Consequence |
|---|---|---|
| 1. Struct carries no chain field | `batch.rs` 34 to 45 | Nothing in the layout distinguishes networks |
| 2. Encoder adds no tag | `batch.rs` 83 to 93 | Identical input yields identical bytes |
| 3. Wire type has only bytes | `client.rs` 230 to 231 | The signer cannot be told which chain it signs for |
| 4. Verifier has no context | `verify.rs` 42 | Accepts exactly what was signed, on any chain |
| 5. Domain uses `chainId = 0` | `Batches.sol` 114 to 165 | The contract domain does not discriminate either |

## Different root cause

The single-EOA admin finding concerns who can change the implementation (CWE-269). This report concerns whether a valid signature is bound to a chain (CWE-345). The admin finding does not analyse `to_sign_bytes()`, the batch preimage, or the EIP-712 domain.

---

# Proof of Concept

The three steps below reproduce the byte identity, the drain, and the control. They need only the pinned checkout and a Rust toolchain.

## Prerequisites

- Rust 1.93.0
- Foundry 1.8.5
- Network access for the clone

### Step 01. Show the signed bytes carry no chain id

```bash
git clone https://github.com/example/meridian-node && cd meridian-node
git checkout abc1234
cp ../poc/probe.rs crates/types/tests/probe.rs
cargo test -p meridian-types --test probe -- --nocapture
```

We observed:

```text
BATCH_BYTES=0x010700000000000000250000002a000000...
BATCH_BYTES_LEN=75
CONTAINS_chain_9001=false
CONTAINS_chain_9000=false
GROUND_TRUTH_MATCH=true
```

**Proves:** the compiled encoder emits the same bytes under both chain identities, in every byte order and width. This is the root cause in one observation: the signature is bound to the batch, not to the chain that produced it.

### Step 02. Replay the batch on the destination

```bash
cd gwlab && forge test -vv --match-test testBatchReplay
```

We observed:

```text
BATCH_CROSS_CHAIN_REPLAY_OK
UNBACKED_CREDIT_OK
WALLET_DRAINED_OK
REPEATABLE_DRAIN_OK
```

**Proves:** the same calldata and signature are accepted on chain 9001 and chain 9000. The destination clamps the absent debit, credits the full amount, and the credit is withdrawn against another depositor. The drain repeats for each distinct batch id.

### Step 03. Show the verifier still works

```bash
forge test -vv --match-test testTamperedPayload
```

We observed:

```text
ATTESTATION_TAMPER_NEGATIVE_CONTROL_OK
```

**Proves:** a one-byte change to the payload is rejected, so the verifier is doing its job. The defect is the missing chain binding, not a broken signature check.

---

# Impact

A missing chain tag lets one network's signed message move value on another. A batch that was valid on testnet becomes valid on mainnet, the destination creates credit against another depositor's backing, and the attacker withdraws it. The result is a repeatable loss of the Gateway balance.

The mechanism is the debit clamp. A batch signed on chain A is accepted on chain B. If the destination account has no deposit, the debit clamps to zero while the credit is created in full. Three batches take 300e6 of credit against 300e6 of backing. The same omission breaks consensus safety and mints USDX with no deposit.

## Repeatable wallet drain

A batch signed on chain 9001 is accepted on chain 9000. Alice has no deposit there, so her debit clamps to zero while Bob is credited 100e6. Liabilities become 200e6 against 100e6 of backing. Bob withdraws; Carol is paid zero. Three batches take it to 600e6 against 300e6, and the effect is linear in replayed batches.

## Consensus safety failure

A four-signature certificate for height 7, round 2, verifies on a second network. The destination vote keeper reaches `PrecommitValue` with no local vote, and two conflicting certificates at that height both verify. If the destination also finalises a different block, two conflicting commits exist.

## Unbounded minting

The same attestation minted `2^200` plus three `10^30` on the destination with zero deposit. The amount field is a `uint256`; no per-transfer, per-chain or supply cap applies on this path.

## Scale

The Gateway holds 1,000,000 USDX at the read block; a single attestation can mint up to ~1.158e71 units. The batch drain is bounded only by the wallet balance and the number of replayable batches.

---

# Severity + CVSS 3.1

**Critical, 10.0.** `AV:N/AC:L/PR:N/UI:N/S:C/C:N/I:H/A:H`.

| Metric | Value | Justification |
|---|---|---|
| AV | N | The batch endpoint is internet-reachable |
| AC | L | Any valid signature is accepted; no state must be arranged |
| PR | N | No account or key is required |
| UI | N | No victim action is needed |
| S | C | The credit crosses into another depositor's backing |
| C | N | No data is read |
| I | H | Balances and supply are written |
| A | H | The wallet can be emptied |

**Unconditional floor:** **8.7 High** `AV:N/AC:H/PR:N/UI:N/S:C/C:N/I:H/A:H` on the consensus path, which needs a shared validator key but no deployment assumption.

| Assumption | If true | If false |
|---|---|---|
| First mainnet Gateway reuses the testnet signer key, wallet address and domain 7 | 10.0 | 8.7 |
| Same validator key on both networks | 8.7 | latent |

**Program tier: Extreme.** The program lists four examples. This report meets three verbatim: unlimited minting, consensus safety failure, and chain halt under clear criteria. Private key compromise is not claimed.

---

# What Is Not Claimed

- No mainnet Gateway is deployed yet; the 10.0 score is conditional on the deployment assumption above.
- No validator key is shared at the reading blocks; the consensus replay is latent until an operator reuses a key.
- Value votes replay only when the value identifier exists on both networks; the nil-vote case is the universal one.
- Full block acceptance from a replayed proposal part is not claimed.
- Vote extensions carry a type tag but no network tag; that path is unreachable today.

---

# Duplicate Differentiation

| Dimension | This report | Nearest sibling |
|---|---|---|
| Root cause | Missing chain tag in signed bytes | Single-EOA proxy admin |
| Vulnerable transition | Signature accepted on a second chain | Admin upgrades the implementation |
| Prerequisite | Shared signer key and deployment | Admin key compromise |
| Impact | Cross-chain drain and mint | Uncapped mint via upgrade |
| Fix | Bind the chain id into the preimage | Timelock plus multisig |

The sibling concerns authority over the implementation; this report concerns the binding of a valid signature. Neither subsumes the other.

---

# Recommended Fix

1. **Minimal fix.** Include the chain id in `to_sign_bytes()` and in the EIP-712 domain, and reject a mismatch in `verify_signed_bytes`.
2. **Structural fix.** Build the domain once in a shared constructor used by votes, proposals, batches and attestations.
3. **Regression test.** Sign on chain A, verify on chain B, expect rejection; sign on A, verify on A, expect acceptance.

---

# Evidence Index

## Artifacts

| Artifact | Path |
|---|---|
| Source trace | `evidence/source_trace.txt` |
| Encoder probe | `poc/probe.rs` |
| Batch test | `gwlab/test/BatchReplay.t.sol` |
| Raw outputs | `logs/batch_replay.log`, `logs/encoder.log` |
| Figure 1 | `screenshots/fig1.png` (input `screenshots/inputs/fig1.txt`) |

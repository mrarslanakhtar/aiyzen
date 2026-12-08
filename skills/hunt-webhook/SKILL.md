---
name: hunt-webhook
part: test
description: "Hunt inbound and outbound webhook weaknesses: missing signature, weak or replayable signature, timestamp gaps, SSRF via callback URL, event injection, cross-tenant delivery and retry abuse. 中文触发词：Webhook、回调、签名、重放、SSRF"
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# hunt-webhook: callback trust

## MISSION
Find a webhook endpoint that trusts a request it should verify, or a webhook sender that can be pointed somewhere it should not. Prove a forged event, a replayed event, an internal fetch, or a delivery to the wrong tenant.

## IRON RULES
1. Map both directions: inbound events and outbound callbacks.
2. Check signature presence, algorithm, secret strength and timestamp window.
3. Replay a valid event and a modified event.
4. Test the callback URL for SSRF, redirect and DNS rebinding.
5. Check whether the event id is idempotent and tenant-scoped.
6. Test retry behavior; a retry storm is a separate finding.
7. Record the raw body and the signature header.

## DEPTH CONTRACT
- **L1** endpoint discovered → **L2** event accepted → **L3** signature or auth gap → **L4** forged or replayed state → **L5** SSRF, cross-tenant or financial effect.
- Exhaustion: every event type, every provider, every callback field.
- Re-entry: new event, new secret, new integration.

## TESTS
| Test | Method |
|---|---|
| Missing signature | send a valid body with no signature |
| Wrong signature | flip one byte |
| Replay | resend the same event and id |
| Old timestamp | send a stale timestamp |
| SSRF | point the callback at an internal host |
| Cross-tenant | send tenant A's event id with tenant B's token |
| Event injection | add an unknown event type or extra fields |

## PIPELINE
```bash
T=target.tld; O="$HOME/recon/$T"; W="$O/webhook"; mkdir -p "$W"
curl -sk -X POST "https://$T/webhook" -H 'Content-Type: application/json' \
  --data '{"id":"evt_test","type":"payment.succeeded","data":{"amount":1}}' \
  -D "$W/response.h" -o "$W/response.b"
cat "$W/response.h"
```

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | signature absent | send modified body and check state |
| B | signature present | test wrong secret, algorithm and timestamp |
| C | replay accepted | duplicate the event and check side effect |
| D | callback SSRF | use interactsh and internal targets |
| E | cross-tenant | swap tenant id or event owner |
| F | retry storm | send duplicate events and measure |

## OUTPUT
```
$O/webhook/response.h
$O/webhook/response.b
$O/webhook/events.tsv
```

## HANDOFF
SSRF -> `hunt-ssrf`; signature crypto -> `hunt-jwt-crypto` only if JWT; race -> `hunt-race-condition`; report -> `report-director`.

## FILING RULE (hard)
- The agent drafts. The operator files.
- Never submit, send or share the report, an email, a message or a link.
- Prepare the package and stop at READY_FOR_OPERATOR_REVIEW.

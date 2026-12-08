---
name: hunt-xs-leak
part: test
description: "Hunt cross-site leaks (XS-Leaks) that infer another user's state without reading the response. Covers frame counting, onload timing, cache probing, error events, redirect and CORP/COEP gaps, with a controlled attacker origin and a negative control. 中文触发词：XS-Leak、跨站泄露、侧信道、帧计数、缓存探测"
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# hunt-xs-leak: cross-site state inference

## MISSION
Find an observable difference in cross-site behavior that reveals state the attacker cannot read. The leak is a boolean oracle: a resource exists, a user is logged in, a search result matches, a redirect happened, or a page took a different path.

## IRON RULES
1. Define the boolean state first; then find an observable that flips with it.
2. Use two controlled states (logged in and logged out, match and no match).
3. A timing difference needs repeated runs and a distribution, not one sample.
4. Frame counting requires the target to be frameable or to leak via `window.length`.
5. Error events and `onload` order are valid oracles only when they are stable.
6. Test `Cross-Origin-Opener-Policy`, `Cross-Origin-Resource-Policy` and `X-Frame-Options`.
7. A leak without attacker control of the triggering page is not a finding.

## DEPTH CONTRACT
- **L1** cross-site embed → **L2** observable difference → **L3** stable oracle → **L4** state inference → **L5** sensitive state or action.
- Exhaustion: every navigable state, every embed type, every cache path.
- Re-entry: new page, new header, new redirect, new cache policy.

## TECHNIQUES
| Technique | Observable |
|---|---|
| Frame counting | `window.length` differs by state |
| Onload timing | fast error vs slow success |
| Cache probing | resource is cached only for a logged-in user |
| Redirect oracle | final URL or history length differs |
| Error event | image or script error only for one state |
| CORP/COEP gap | protected resource is embeddable cross-origin |
| postMessage | a message is accepted only from one state |

## PIPELINE
```bash
T=target.tld; O="$HOME/recon/$T"; X="$O/xs-leak"; mkdir -p "$X"
curl -sk -D "$X/headers-anon.txt" -o /dev/null "https://$T/account"
curl -sk -D "$X/headers-auth.txt" -o /dev/null -b "$X/jar" "https://$T/account"
grep -iE 'cross-origin|x-frame|cache-control|vary' "$X/headers-anon.txt" "$X/headers-auth.txt"
```

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | no observable difference | try another embed, redirect or error event |
| B | timing noisy | run 20 samples and compare distributions |
| C | frame blocked | test `window.open`, COOP and redirect |
| D | cache oracle | test `Vary`, cookies and second identity |
| E | state inferred | quantify false positive rate with a control |

## OUTPUT
```
$O/xs-leak/headers-anon.txt
$O/xs-leak/headers-auth.txt
$O/xs-leak/samples.tsv
```

## HANDOFF
Cache -> `hunt-cache-deception`; frame policy -> `hunt-clickjacking`; report -> `report-director`.

## FILING RULE (hard)
- The agent drafts. The operator files.
- Never submit, send or share the report, an email, a message or a link.
- Prepare the package and stop at READY_FOR_OPERATOR_REVIEW.

---
name: hunt-client-desync
part: test
description: "Hunt client-side desync (CSD) where a browser reuses a connection after a request the server parses differently. Covers CL.0, TE.CL, pause-based and HTTP/2 variants, and turns a desync into cache poisoning or credential capture. 中文触发词：客户端不同步、CSD、CL.0、请求走私、浏览器"
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# hunt-client-desync: browser-level desync

## MISSION
Find a request the server leaves partially unread, so the next request on the same browser connection is prefixed by the leftover bytes. Prove the desync with a controlled second request, then show the impact: poisoned cache, captured request, or bypassed control.

## IRON RULES
1. Distinguish proxy smuggling from browser connection reuse.
2. Start with CL.0: the server ignores the body length and responds early.
3. Test `Content-Length: 0` with a body, `Transfer-Encoding`, and a pause before the body.
4. Reuse the same browser connection for the follow-up request.
5. A single curl result does not prove CSD; use a browser or a connection-reusing client.
6. Test HTTP/1.1 and HTTP/2 separately.
7. The impact must be a second request affected by the leftover bytes.

## DEPTH CONTRACT
- **L1** early response → **L2** leftover bytes → **L3** next request poisoned → **L4** cache or auth effect → **L5** user-visible impact.
- Exhaustion: every method, endpoint, content type and protocol version.
- Re-entry: new route, new CDN, new framework.

## PAYLOADS
```http
POST /endpoint HTTP/1.1
Host: target.tld
Content-Length: 0

GET /poison HTTP/1.1
Host: target.tld
```
```http
POST /endpoint HTTP/1.1
Host: target.tld
Transfer-Encoding: chunked

0

GET /poison HTTP/1.1
```

## PIPELINE
```bash
T=target.tld; O="$HOME/recon/$T"; D="$O/desync"; mkdir -p "$D"
printf 'POST / HTTP/1.1\r\nHost: %s\r\nContent-Length: 0\r\n\r\nGET /canary HTTP/1.1\r\nHost: %s\r\n\r\n' "$T" "$T" \
  | openssl s_client -connect "$T:443" -servername "$T" -quiet > "$D/raw.txt" 2>/dev/null
# A real desync shows request 2 answered with the injected prefix or redirect, not just two request lines.
grep -E 'HTTP/1.1 30[0-9]|Location:|canary' "$D/raw.txt"
# Use a connection-reusing client (browser or a socket that sends both requests), not one-shot openssl.
```

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | server reads full body | try CL.0, TE.CL, pause-based |
| B | early response | check leftover bytes in the next response |
| C | curl hides it | test with a browser or a raw socket |
| D | HTTP/2 only | test H2.CL and H2.TE |
| E | desync confirmed | test cache poison and credential capture |

## OUTPUT
```
$O/desync/raw.txt
$O/desync/requests.tsv
```

## HANDOFF
Cache impact -> `hunt-cache-poison`; proxy smuggling -> `hunt-http-smuggling`; report -> `report-director`.

## FILING RULE (hard)
- The agent drafts. The operator files.
- Never submit, send or share the report, an email, a message or a link.
- Prepare the package and stop at READY_FOR_OPERATOR_REVIEW.

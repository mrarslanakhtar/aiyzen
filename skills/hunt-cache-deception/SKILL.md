---
name: hunt-cache-deception
part: test
description: "Hunt web cache deception where a private authenticated response is cached under a static-looking path and served to an unauthenticated user. Tests path confusion, encoded slashes, suffix tricks and cache rules, then confirms with a second identity. 中文触发词：缓存欺骗、Web Cache Deception、路径混淆、私有缓存"
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# hunt-cache-deception: private response in a public cache

## MISSION
Make the cache store a response that belongs to one user, then retrieve it as another user or anonymously. The finding is not a cached page; it is another identity's data served from the cache.

## IRON RULES
1. Use an authenticated page with unique per-user data.
2. Append static-looking suffixes: `.css`, `.js`, `.png`, `.json`, `;`, `%2f`, `..;`.
3. Check whether the response is cached (`X-Cache`, `Age`, `CF-Cache-Status`).
4. Fetch the same URL without the session and compare the body.
5. A public page cached is not a finding; the private marker must survive.
6. Test the origin and the CDN independently.
7. Clear the cache between attempts or use a unique query key.

## DEPTH CONTRACT
- **L1** private page → **L2** static suffix accepted → **L3** response cached → **L4** anonymous retrieval → **L5** cross-user or cross-tenant data.
- Exhaustion: every cache rule, suffix, separator and encoding.
- Re-entry: new CDN rule, new route, new static extension.

## PAYLOADS
```text
/account/profile.css
/account/profile.js
/account/profile%2f.css
/account/profile;.css
/account/profile/..;/
/account/profile.json
/account/profile%00.css
```

## PIPELINE
```bash
T=target.tld; O="$HOME/recon/$T"; C="$O/cache-deception"; mkdir -p "$C"
for p in "/account/profile.css" "/account/profile%2f.css" "/account/profile;.css"; do
  curl -sk -b "$C/jar" -D "$C/auth.h" -o "$C/auth.b" "https://$T$p"
  curl -sk -D "$C/anon.h" -o "$C/anon.b" "https://$T$p"
  printf '%s\t%s\t%s\n' "$p" "$(md5sum "$C/auth.b" | cut -d' ' -f1)" "$(md5sum "$C/anon.b" | cut -d' ' -f1)" >> "$C/compare.tsv"
done
```

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | both bodies same | add a unique marker to the private page |
| B | no cache header | try origin, alternate CDN, different extension |
| C | cached but public | verify the private marker |
| D | cache key includes cookie | try `Vary` and cookie-less path |
| E | second user gets data | capture both identities and the cache header |

## OUTPUT
```
$O/cache-deception/compare.tsv
$O/cache-deception/auth.b
$O/cache-deception/anon.b
```

## HANDOFF
Cache key confusion -> `hunt-cache-poison`; PII -> `info-disclosure`; report -> `report-director`.

## FILING RULE (hard)
- The agent drafts. The operator files.
- Never submit, send or share the report, an email, a message or a link.
- Prepare the package and stop at READY_FOR_OPERATOR_REVIEW.

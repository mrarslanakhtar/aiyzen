---
name: hunt-hpp
part: test
description: "Hunt HTTP parameter pollution across query, body, headers and path. Tests duplicate keys, array syntax, bracket notation, separators and encoding to find parser disagreement, WAF bypass, auth or price manipulation, and cache-key confusion. 中文触发词：参数污染、HPP、重复参数、解析差异"
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# hunt-hpp: parameter pollution

## MISSION
Find a parameter parsed differently by the layers in front of and behind the application. Prove a changed authorization decision, price, filter, recipient or cached object, not just a different string in the response.

## IRON RULES
1. Establish the single-parameter baseline before adding duplicates.
2. Test query, form body, JSON body and headers separately.
3. Compare server behavior, not client rendering.
4. A duplicate that only changes the page text is a lead.
5. Test the same names with array, bracket, semicolon and encoded separators.
6. Record which value the application used: first, last, both, or joined.
7. Test a protected action, not only an echo endpoint.

## DEPTH CONTRACT
- **L1** parameter echoed → **L2** duplicate parsed → **L3** decision changes → **L4** privilege, price or filter → **L5** cache or downstream difference.
- Exhaustion: every parameter of every state-changing endpoint tested with duplicate forms.
- Re-entry: new endpoint, new gateway, new cache rule.

## PAYLOADS
```text
?id=1&id=2
?id=2&id=1
?id[]=1&id[]=2
?id=1;id=2
?id=1%26id=2
?id=1&id=2&id=3
{"id":1,"id":2}
```

## PIPELINE
```bash
T=target.tld; O="$HOME/recon/$T"; H="$O/hpp"; mkdir -p "$H"
for q in "id=1" "id=1&id=2" "id[]=1&id[]=2" "id=1;id=2"; do
  code=$(curl -sk -o "$H/body" -w '%{http_code} %{size_download}' "https://$T/api/account?$q")
  printf '%s\t%s\n' "$q" "$code" >> "$H/baseline.tsv"
done
```

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | first value wins | test last value and array form |
| B | last value wins | test reversed order and encoded separator |
| C | both values joined | test filter bypass and SQL/LDAP context |
| D | WAF blocks one form | try bracket, semicolon, case, encoding |
| E | price or role changes | capture the state change with two identities |

## OUTPUT
```
$O/hpp/baseline.tsv
$O/hpp/body
```

## HANDOFF
SQL or NoSQL context -> `hunt-sqli` / `hunt-nosqli`; auth -> `hunt-auth-bypass`; cache -> `hunt-cache-poison`; report -> `report-director`.

## FILING RULE (hard)
- The agent drafts. The operator files.
- Never submit, send or share the report, an email, a message or a link.
- Prepare the package and stop at READY_FOR_OPERATOR_REVIEW.

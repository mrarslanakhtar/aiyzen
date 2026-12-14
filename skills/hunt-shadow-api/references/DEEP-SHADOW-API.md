# DEEP-SHADOW-API — world-class hidden-API extension

**PARENT: `skills/hunt-shadow-api/SKILL.md`** (marker — read the parent first). This is the deep
extension: every angle that recovers an API the UI never references. Feed every recovered route to
`url-normalization` -> the class hunt -> the hub.

## WHY (each angle = a different hidden surface)
| Angle | Recovers |
|---|---|
| Spec archaeology | OpenAPI/Swagger/AsyncAPI/OpenRPC files (live + Wayback) |
| JS/APK mining | base paths, `/internal/*`, GraphQL ops, admin routes |
| Route brute | unlinked `/v1`, `/internal`, `/admin`, `/debug`, `/beta` |
| Method/verb drift | GET blocked but POST/DELETE live (= hidden write) |
| Version diff | v1 unauth, v2 auth (authz regression) |
| GraphQL introspection | full schema, mutations the UI hides |
| gRPC reflection | service/method list |
| Param archaeology | hidden filter/sort/expand/include params |

## TOOL MAP (exact commands)
| Tool | Command | Role |
|---|---|---|
| curl (spec probes) | loop `/openapi.json /swagger.json /v3/api-docs /api-docs /redoc /.well-known/openapi.json /asyncapi.json /openrpc.json` | spec discovery |
| wayback CDX | `curl "https://web.archive.org/cdx/search/cdx?url=HOST/*&output=json&fl=original&collapse=urlkey"` | retired specs/paths |
| kiterunner (kr) | `kr scan HOST -w routes.kite -x 20` | route brute from wordlist |
| ffuf/feroxbuster | `ffuf -u https://HOST/FUZZ -w api-words.txt -mc 200,204,301,401,403` | path family brute |
| httpx | `httpx -l routes.txt -mc 200,201,401,403,405 -mr 'api\|graphql\|json' -json` | live route classify |
| openapi-diff | `npx openapi-diff old.yaml new.yaml` | version diff |
| jq | extract `.paths`, `.components.securitySchemes` | op/param/auth map |
| grpcurl | `grpcurl -plaintext HOST:443 list` / `describe` | gRPC reflection |
| graphql-cop / inql | introspection + checks | schema + issues |
| arjun / xnLinkFinder | `arjun -u URL -m GET,POST` / `xnLinkFinder -url URL` | hidden params |
| gau/waymore | archived paths | retired routes |
| APK/JS mine | `grep -rhoE '/(api\|internal\|v[0-9]+\|graphql\|admin)/[a-z0-9/_-]+'` | base paths + ops |

## PROTOCOL (recursive)
```bash
HOSTS="api.kraken.com id.kraken.com api.nodes.kraken.com iapi.kraken.com explorer.inkonchain.com"
for H in $HOSTS; do
  # 1 spec discovery
  for p in openapi.json swagger.json swagger/v1/swagger.json v3/api-docs api-docs api-docs.json redoc .well-known/openapi.json asyncapi.json openrpc.json; do
    c=$(curl -sk -o /dev/null -w '%{http_code}' "https://$H/$p"); [ "$c" = 200 ] && echo "https://$H/$p" >> urls/specs.txt
  done
  # 2 route families
  ffuf -s -u "https://$H/FUZZ" -w api-words.txt -mc 200,201,204,301,401,403,405 -o "state/ffuf_$H.json" -of json
  # 3 method drift on every 401/403
  for u in $(jq -r '.results[].url' "state/ffuf_$H.json" 2>/dev/null); do
    for m in GET POST PUT PATCH DELETE OPTIONS; do
      c=$(curl -sk -o /dev/null -w '%{http_code}' -X $m "$u"); echo "$m $c $u";
    done
  done | tee -a state/method_drift.txt
  # 4 GraphQL introspection
  curl -sk -X POST "https://$H/graphql" -H 'content-type: application/json' \
    -d '{"query":"{__schema{types{name fields{name args{name}}}}}"}' > "state/graphql_$H.json"
  # 5 gRPC reflection
  grpcurl -plaintext "$H:443" list >> state/grpc.txt 2>/dev/null
done
cat urls/specs.txt | sort -u; cat state/method_drift.txt | sort -u
```

## SPEC ARCHAEOLOGY (the highest-yield angle)
- Pull EVERY spec (live + wayback). A retired spec still describes the current backend.
- Parse ops, params, security schemes, enums. Diff v1 vs v2: an op that lost `security` = authz regression.
- Spec `servers` often leaks staging/prd origin hosts -> asset-harvest.

## VERSION / AUTHZ DRIFT
- Enumerate `v1 v2 v3 beta internal legacy preview old mobile admin` path prefixes.
- Test the SAME op on each version: old=200 unauth, new=401 = broken authz on legacy.
- Method drift: `GET /resource` 405/401 but `POST/PUT/DELETE` may be open (hidden write).

## ROUTE FAMILY + PARAM ARCHAEOLOGY
- Route words: `internal admin debug metrics health config export import upload download webhook callback invite billing payment user account device session auth token graphql rest ws`.
- Hidden params from specs + JS + arjun: `include expand fields filter sort order limit version debug format callback redirect next`.
- A route that 401s is not dead: try unauth POST, alt content-type, X-Original-URL, trailing slash, case.

## REAL EXAMPLES (kraken R1)
- `www.kraken.com/openapi.json` 200 -> 79 paths incl. `/private/*` ops (AddExport, GetApiKeyInfo, AddOrderBatch…).
- `id.kraken.com/api/internal/*` 13 routes from archived JS (session, devices/bound-keys, documents, v2/session/login, trades/ptl/assets/list).
- `explorer.inkonchain.com/api/v1/graphql` introspection OPEN (48 types).
- `api.nodes.kraken.com/graphql` auth-gated -> one key away from schema.

## GATES
| Gate | Signal | Action |
|---|---|---|
| A | no spec on a live API host | wayback + kr/ffuf + JS mine |
| B | 401/403 route | method drift + version probe before calling dead |
| C | version diff shows removed op still served | lead -> hunt-shadow-api self / hunt-idor |
| D | introspection open | hunt-graphql |
| E | gRPC reflection | hunt-grpc |
| F | hidden param accepted | url-normalization -> class hunt |

## OUTPUT
```
urls/specs.txt            every spec URL (live+wayback)
state/specs/*             pulled specs + endpoints + auth
state/ffuf_<host>.json    route families
state/method_drift.txt    method x code x url
state/graphql_<host>.json introspection
state/grpc.txt            reflection services
```

## HANDOFF (extension)
Ops/routes -> `url-normalization` -> class hunt; schema -> `hunt-graphql`; services -> `hunt-grpc`;
authz drift -> `hunt-idor`/`hunt-auth-bypass`; confirm -> `escalation-on-landing`; then
`aiyzen-hub feed` so the hidden surface lands in the hub + vault.

**MARKER -> PARENT:** return to `skills/hunt-shadow-api/SKILL.md` and run its HANDOFF (mandatory).

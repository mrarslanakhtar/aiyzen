---
name: osint-footprint
part: recon
description: "Aggressive company, personnel and breach footprint: subsidiary and domain graph, email-pattern discovery, employee and username enumeration, document metadata, code-repo and cloud leakage, breach corpora and single-attempt credential validation. 18 tools. Turns a company name into hosts, identities, login identifiers and usable credentials."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# osint-footprint: identity graph, not a people list

## MISSION
Convert a company name into a defensible identity graph: domains, subsidiaries, hosts, employees, email patterns, usernames, accounts, documents and leaked credentials, each attributed to the target and each usable by a later skill. OSINT is scope expansion and authentication surface, not trivia collection.

## AGGRESSION DOCTRINE
1. **Attribution before action.** Every artifact ties to the target by domain, MX, ASN, certificate, document or employee list. Unattributed data is noise and a legal risk.
2. **Email patterns are discovered, then generated.** Two real addresses reveal the pattern; the pattern produces the census.
3. **Every username is a pivot:** username → email → account → breach → valid login.
4. **Documents leak more than people:** metadata names authors, software, internal paths, printers and org structure.
5. **Code and cloud are OSINT.** Public repos, package names, bucket names and CI files reveal infrastructure faster than social media.
6. **No early exit:** every discovered identity is `accounts=checked`, `breach=checked`, `pattern=tested`; two passes with no new identity.
7. **Credentials are tested once per account, lockout-aware.** A locked account is a finding too.

## IRON RULES
1. Emails are for auth testing only (registration, reset, username enumeration), never for unsolicited mail outside approved scope.
2. Leaked credentials are tested against the target's own login with a single attempt per account, respecting lockout policy.
3. Dark web means breach corpus via APIs (HIBP/IntelX/DeHashed), not marketplace crawling. No key means a documented gap, not "no leaks".
4. Every profile claim needs two independent signals or it is a maybe.
5. Every OSINT-derived host enters `hosts.txt` and `host-coverage`.
6. Every identity gets a confidence score and a provenance row.
7. Personal data is redacted in notes; only the minimum sample is retained.

## DEPTH CONTRACT
- **L1** org → **L2** domains + subsidiaries + MX/NS/ASN → **L3** emails + patterns → **L4** employees + usernames → **L5** accounts on services → **L6** leaked credentials → **L7** valid session or working login on the target.
- **Exhaustion:** every identity has `accounts`, `breach`, `pattern`, `host` status; every derived host is in `hosts.txt`; two passes with no new identity or host.
- **Re-entry:** new employee, new email, new domain, new document, new repo, new breach hit, new host.

## TOOL MAP (verified)
| Tool | Command | Output |
|---|---|---|
| theHarvester | `theHarvester -d D -b all -l 500 -f out` | hosts, emails, IPs |
| spiderfoot | `spiderfoot -s D -t DOMAIN_NAME -u all -o json -q` | OSINT graph |
| maigret | `maigret USER -a --with-domains --folderoutput out/` | accounts + domains |
| ghunt | `ghunt email user@gmail.com` (after `ghunt login`) | Google intel |
| holehe | `holehe EMAIL --only-used -C` | registered services |
| h8mail | `h8mail -t EMAIL -c config.ini` | breach hits |
| social-analyzer | `social-analyzer --username U --metadata --output json` | 900+ sites |
| blackbird | `blackbird -u USER --csv` / `-e EMAIL --pdf` | accounts |
| sherlock | `sherlock USER -o out.txt --print-found` | accounts |
| nexfil | `nexfil -u USER -f out.txt` | accounts |
| socialscan | `socialscan user@mail.com` / `socialscan USER` | availability |
| instaloader | `instaloader PROFILE --no-pictures` | Instagram metadata |
| censys | `censys search 'services.http.response.headers: ...'` | host/cert intel |
| photon | `photon -u https://D -l 2 -o out/` | crawler: emails, keys |
| metagoofil | `metagoofil -d D -f links.txt -l 50` | documents |
| exiftool | `exiftool FILE` | document metadata |
| recon-ng | `recon-ng -w proj -r script.rc` | module framework |
| phonefy | `phonefy.py -n +91XXXXXXXXXX` | phone footprint |
| usufy | `usufy.py -n USER` | username profiles |
| mailfy | `mailfy.py -n USER` | email-shape guesses |

## PIPELINE
```bash
D=target.tld; O="${AIYZEN_CAMPAIGN:-$HOME/work/$D}"; mkdir -p "$O/osint" "$O/state"
: > "$O/osint/emails.txt"; : > "$O/osint/users.txt"; : > "$O/state/identities.jsonl"

# 1 org and domain surface
theHarvester -d "$D" -b all -l 500 -f "$O/osint/harvester" >/dev/null 2>&1
spiderfoot -s "$D" -t DOMAIN_NAME -u passive -o json -q > "$O/osint/sf.json" 2>/dev/null
jq -r '.[]?|select(.hosts)|.hosts[]?' "$O/osint/harvester.json" 2>/dev/null | sort -u >> "$O/hosts.txt"

# 2 domain graph: parent, subsidiaries, mail, DNS trust
{
  dig +short MX "$D"; dig +short NS "$D"; dig +short TXT "$D"
  for ns in $(dig +short NS "$D"); do dig +short TXT "$D" @"$ns"; done
} > "$O/state/domain_trust.txt" 2>/dev/null
grep -oE 'include:[^ ]+' "$O/state/domain_trust.txt" | cut -d: -f2 | sort -u > "$O/state/spf_includes.txt"
grep -oE 'rua=mailto:[^ ;]+' "$O/state/domain_trust.txt" | cut -d: -f2 | sort -u > "$O/state/dmarc_rua.txt"

# 3 emails from harvest + crawler + documents
grep -rhoE '[a-zA-Z0-9._%+-]+@'"$D" "$O/osint" 2>/dev/null | tr 'A-Z' 'a-z' | sort -u > "$O/osint/emails.txt"
photon -u "https://$D" -l 2 -o "$O/osint/photon" >/dev/null 2>&1
grep -rhoE '[a-zA-Z0-9._%+-]+@'"$D" "$O/osint/photon" 2>/dev/null | tr 'A-Z' 'a-z' | sort -u >> "$O/osint/emails.txt"
sort -u "$O/osint/emails.txt" -o "$O/osint/emails.txt"

# 4 email pattern discovery + census
cut -d@ -f1 "$O/osint/emails.txt" | awk -F'[._-]' '{print NF}' | sort | uniq -c | sort -rn | head -5 > "$O/state/pattern_shape.txt"
cut -d@ -f1 "$O/osint/emails.txt" | sort -u > "$O/osint/users.txt"
# generate candidates from the dominant shape; keep the shape in pattern.txt
awk -F'[._-]' 'NF==2{print $1"."$2}' "$O/osint/users.txt" | sort -u > /tmp/shape1
awk -F'[._-]' 'NF==2{print $1$2}' "$O/osint/users.txt" | sort -u > /tmp/shape2
awk -F'[._-]' 'NF==2{print substr($1,1,1)"."$2}' "$O/osint/users.txt" | sort -u > /tmp/shape3
cat /tmp/shape1 /tmp/shape2 /tmp/shape3 | sort -u | sed "s/$/@$D/" > "$O/osint/email_candidates.txt"

# 5 account and breach checks per real email
while read -r E; do
  [ -z "$E" ] && continue
  holehe "$E" --only-used -C >> "$O/osint/holehe.txt" 2>/dev/null
  h8mail -t "$E" -c "$HOME/.h8mail_config.ini" >> "$O/osint/breach.txt" 2>/dev/null
done < "$O/osint/emails.txt"

# 6 username pivots
while read -r U; do
  [ -z "$U" ] && continue
  maigret "$U" -a --with-domains --folderoutput "$O/osint/maigret/" >/dev/null 2>&1
  blackbird -u "$U" --csv >/dev/null 2>&1
  sherlock "$U" -o "$O/osint/sherlock_$U.txt" --print-found >/dev/null 2>&1
  social-analyzer --username "$U" --metadata --output json >/dev/null 2>&1
done < "$O/osint/users.txt"

# 7 document metadata and code/cloud leakage
metagoofil -d "$D" -f "$O/osint/docs.txt" -l 50 -o "$O/osint/docs" >/dev/null 2>&1
find "$O/osint/docs" -type f 2>/dev/null -exec exiftool {} \; > "$O/osint/metadata.txt" 2>/dev/null
curl -s "https://api.github.com/search/code?q=%22$D%22+in:file" -H "Accept: application/vnd.github+json" > "$O/osint/github_search.json" 2>/dev/null
censys search "services.tls.certificates.leaf_data.subject.organization: \"${D%%.*}\"" > "$O/osint/censys.json" 2>/dev/null

# 8 identity ledger
while read -r E; do
  [ -z "$E" ] && continue
  printf '{"email":"%s","domain":"%s","source":"osint","accounts":"pending","breach":"pending"}\n' "$E" "${E#*@}" >> "$O/state/identities.jsonl"
done < "$O/osint/emails.txt"
```

## CREDENTIAL VALIDATION LADDER
1. **Format pass:** discard malformed hashes, placeholders, and obviously old corpora.
2. **Freshness pass:** prefer breaches within the password-policy lifetime; old hits are low value.
3. **Pattern pass:** map hash to plaintext via known algorithms or crack only a small sample.
4. **Single attempt:** one login per account, one password, record result. No spraying until policy is known.
5. **Lockout probe:** one deliberate failure to observe lockout behavior and reset window.
6. **MFA check:** if MFA is enforced, the credential is a username oracle, not an ATO.
7. **Result ladder:** `valid`, `valid+mfa`, `locked`, `invalid`, `unknown`; only `valid` counts as access.
8. **Reuse map:** same password across employees is a spray seed, not a finding by itself.

## RECURSION
```bash
# hosts from OSINT -> asset-harvest -> host-coverage
sort -u "$O/hosts.txt" -o "$O/hosts.txt"

# usernames found on one service -> new email guesses -> holehe again
grep -rhoE '[a-z0-9._-]{4,}' "$O/osint/maigret" 2>/dev/null | sort -u > "$O/osint/users2.txt"
comm -13 "$O/osint/users.txt" "$O/osint/users2.txt" >> "$O/osint/users.txt"
sort -u "$O/osint/users.txt" -o "$O/osint/users.txt"

# every new username feeds the candidate generator
sed "s/$/@$D/" "$O/osint/users2.txt" >> "$O/osint/email_candidates.txt"
sort -u "$O/osint/email_candidates.txt" -o "$O/osint/email_candidates.txt"

# leaked creds -> validation ladder (single attempt)
grep -iE 'password|hash' "$O/osint/breach.txt" | head -50 > "$O/osint/creds.txt"
```

## DECISION GATES (routing, never stopping)
| Gate | Signal | Action |
| A | email domain ≠ target and MX ≠ target | third party; discard or attribute explicitly |
| B | breach hit older than policy lifetime and MFA enforced | low value; test once, record result, keep as username oracle |
| C | username on 20+ services | public/high-profile identity; pivot to impersonation angle |
| D | no HIBP/IntelX key | record `breach=unavailable` in gap ledger; never claim "no leaks" |
| E | email pattern found | generate census and test registration/reset behavior on the target |
| F | document metadata names internal hosts or software | feed hosts to `asset-harvest`, software to `info-disclosure` |
| G | repo/cloud hit | feed bucket/endpoint to `info-disclosure` and `js-endpoint-mining` |
| H | every identity status filled and two passes with no new identity | hand off; keep re-entry armed |

## FORCED PIVOTS (when OSINT looks thin)
1. **Subsidiary domains:** brand + country TLD, acquired companies, product names.
2. **SPF/DMARC domains:** include and rua hosts often belong to the same org.
3. **Certificate organization:** search CT by company name, not only domain.
4. **Employee naming:** LinkedIn/public directories → pattern → census.
5. **Document trail:** PDFs, slide decks, press kits, investor files, job posts.
6. **Code trail:** GitHub orgs, package registries, CI configs, Docker Hub.
7. **Phone and address:** phonefy plus public records → new domains and people.
8. **Conference and press:** speaker bios, author pages, team pages.

## PITFALLS (measured)
- `spiderfoot` needs long runtime; `-u passive` first, `-u all` overnight.
- `ghunt` requires authenticated cookies (`ghunt login`); without them it exits.
- `h8mail` without config silently returns nothing; verify key presence.
- `social-analyzer` false-positives heavily; require 2+ independent tools.
- Instagram/LinkedIn scraping is rate-limited and ToS-bound; public metadata only.
- `theHarvester -b all` needs API keys for several sources; check per-source counts.
- Email candidate generation can explode; cap by known employee count and validate via holehe.

## RELATION GRAPH (feeds historical-sweep)

Emit one row per discovered relation. The historical sweep refuses a main-only graph.

```text
$O/osint/relations.jsonl
{"domain":"acme.com","related_domain":"acme.co.uk","relation":"alias","source":"rdap","confidence":"observed","evidence":"..."}
```

Collect from RDAP/WHOIS, certificate SANs, Wikipedia and SEC filings, Crunchbase, annual reports, acquisition announcements, press releases, job posts, app stores, GitHub orgs and shared ASN/certificate/MX infrastructure. Mark a relation `inferred` until a document or certificate ties it to the target.

## OUTPUT
```
$O/osint/emails.txt            target-attributed emails
$O/osint/email_candidates.txt  generated pattern census
$O/osint/users.txt             usernames
$O/osint/holehe.txt            registered services per email
$O/osint/breach.txt            leaked-credential hits
$O/osint/maigret/              per-username account maps
$O/osint/metadata.txt          document metadata
$O/osint/github_search.json    code-repo hits
$O/osint/relations.jsonl       alias, parent, subsidiary, acquisition and brand graph
$O/state/identities.jsonl      identity ledger with confidence
$O/hosts.txt                   OSINT-derived hosts (fed back)
```

## EVIDENCE AND FALSE-POSITIVE DISCIPLINE

1. **A finding is a request, a response and a control.** Without the control, it is a hypothesis.
2. **Label the evidence.** OBSERVED, DERIVED, INFERRED, HYPOTHESIS.
3. **A 200 is not success.** Parse the body; error bodies and silent discards return 200.
4. **Minimum proof.** One record plus a count, never a bulk extract.
5. **No impact, no finding.** If it cannot chain and cannot demonstrate a consequence, it is a note.

## INPUTS — collect before you test

This class is not testable from a payload list alone. Gather the material first; a test without it is a guess. Shared map: `docs/FEEDERS.md`.

| Source | Take | Why |
| scope | `state/scope.json`, `scope.md`, program rules | what may be touched |
| vault | `Overview.md`, `Sessions/`, `Evidence/` | what was already mapped |
| corpus | subs, DNS, CT, ASN, JS-derived hosts | the raw surface |
| engine state | `recon/`, `mine/`, coverage ledger | what is tested and what is not |
| prior findings | filed exclusions | do not re-map a closed host as new |

If a row is empty, that is the finding: write the gap in the ledger and route it. The vault already knows part of this; read `Targets/<t>/Overview.md` before the bundle, and write the result back through `obsidian-memory` so the next session starts from context, not from zero.

## ROUTING AND BOUNDARY

**This skill owns:** Aggressive company, personnel and breach footprint: subsidiary and domain graph, email-pattern discovery, employee and username enumeration, document metadata, code-repo and cloud leakage, breach corpora and single-attem.

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
|---|---|
| mapping is done and the class needs testing | the matching `hunt-*` from the `total-kill` router |
| a primitive appeared while mapping | `escalation-on-landing` |
| need one path from surface to an asset | `total-kill` |
| coverage doubt or a suspected skip | `what-did-imiss`, `recon-ledger` |
| ownership or scope question | `recon-scope-triage`, `scope-policy` |
| a secret or credential surfaced | `info-disclosure`, then `escalation-on-landing` |
| the relation graph is ready for archived endpoints | `historical-sweep` |

## AGGRESSION HOOK

Mapping is not progress until a primitive exists. A host list, a path list and a JS bundle are inputs, not results. Push until the map names a testable surface for a specific class, or record the exact gate that stops it.

**Planner output:** `state/recon/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF
Emails → `identity-impersonation` (signup/reset tests); hosts → `asset-harvest`/`host-coverage`; usernames → social/brand checks; documents → `info-disclosure`; credentials → validation ladder; repos/buckets → `js-endpoint-mining` and `info-disclosure`.

## ENGINE WIRING (required)

- **Code-host names:** `github-subdomains`/`gitlab-subdomains` for the org -> `hosts.txt`; GitHub org repos -> `js-endpoint-mining`.
- **Favicon pivot:** hash every live host's favicon and query Shodan/Censys to reveal origin IPs behind CDN and sibling hosts. (Hosts -> `asset-harvest` pass 3.)
- **DNS / mail surface:** MX, SPF includes, DKIM selectors, DMARC rua, AXFR -> `state/dns.txt`; these feed spoof, takeover and `identity-impersonation` paths.
- **Emit + mirror:** write `osint/relations.jsonl` and `hosts.txt`, then run `python3 "$AIYZEN_ROOT"/scripts/asset_graph.py --target "$D"; python3 "$AIYZEN_ROOT"/scripts/obsidian_sync.py --target "$D"` so discovered hosts become asset nodes, not isolated notes.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If another section says submit, send or share, read it as prepare for the operator.
- Test actions defined by the skill, such as registering an account or receiving mail in a mailbox you control, are not filing.


## AYZEN EXPANSION (2026-12-18): the company graph, ruthlessly

Identity work is not a domain list. It is a graph: legal entity -> brands -> domains -> ASN/IP -> apps/packages -> people/mail. Every node needs a proof and every edge a source. No count cap: keep expanding while a source yields.

### Node types and where to get them
| Node | Sources (run all, record every yield) |
|---|---|
| Legal entity | WHOIS registrant, RDAP, national registry (Firmenbuch/northdata, OpenCorporates), VIES VAT, sanctions lists, trademark (EUIPO/USPTO) |
| Parent / subsidiary / acquisition | registry filings, press releases, annual reports, Wayback of the company site, logo/brand pages, Wikipedia, Crunchbase, job ads |
| Brand / product | marketing pages, OIDC scope names, product subdomains, app-store listings, npm/PyPI package names, favicon clusters |
| Domain | CT (crt.sh, CertSpotter), aggregators, mail records (MX/SPF/DMARC), certificate SANs, archive URLs, code references |
| ASN / netblock | `asnmap -ip`, whois, PeeringDB, BGP lookups, reverse DNS on the range |
| IP | resolve the estate, PTR records, reverse-IP sources, origin discovery (default vhost cert, favicon pivot) |
| App / package | Play/App Store, GitHub org, npm/PyPI/RubyGems namespaces, APK/IPA download hosts |
| Person / mail | role addresses (security@, admin@, support@), commit authors, mail pattern, MX tenants |

### Commands
```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"; mkdir -p "$C/osint/raw" "$C/state"
subfinder -d "$T" -all -silent
curl -s "https://api.certspotter.com/v1/issuances?domain=$T&include_subdomains=true&expand=dns_names"
theHarvester -d "$T" -b all -l 300 -f "$C/osint/raw/harvester"
asnmap -ip <origin-ip> -silent
# store the graph with proof, one JSON row per edge
printf '{"from":"%s","rel":"subsidiary_of","to":"%s","proof":"%s","source":"%s"}\n' \
  "child.example" "parent.example" "firmenbuch FN 123" "registry" >> "$C/osint/relations.jsonl"
```
Then run `python3 "$C/01_working/loop/estate_map.py" --campaign "$C" --online` so the graph lands in `state/estate.json` and the gap list names what is still unknown.

### Iron rules for this expansion
- A brand without a domain is an open question, not a zero: search CT by brand name, by favicon hash, by tracking id and by mail tenant.
- A domain without a company is a lead for `recon-scope-triage`, never a discard.
- Registrant privacy is not a dead end: pivot on NS, MX, TXT verification ids, favicon, analytics ids, TLS org fields and shared origin.
- Out-of-scope labels expand, they never close the node (operator master rule).


## Executor (2026-12-21): `01_working/loop/whois_pivot.py` (backlog C33)

WHOIS/RDAP is redacted for many TLDs, but when it answers it names the owner - and a mismatch is the real find.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/whois_pivot.py" --campaign "$C"
# -> state/whois_pivot.tsv     domain, registrar, registrant, email, created, expires, ns
# -> state/whois_groups.json   registrant/email groups
```

Rules:
- A domain in the estate whose registrant differs from the operator's family is a **namesake**, not an affiliate: demote it to pending-proof before testing.
- Redaction ("redacted for privacy", "not disclosed") is recorded as empty, never guessed.
- A true reverse-WHOIS service (Whoxy/ViewDNS) needs a key: recorded gap, not faked.
- Measured 2026-12-21: 26 domains, 3 registrant groups, 7 email groups, 15 fully redacted; `dnsbox.us` registered to an unrelated person, `lefty.io` to a different agency - both now pending-proof.

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `asset-harvest` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).

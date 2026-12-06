---
name: osint-footprint
description: "Company, personnel and breach/darkweb footprint: domains, emails, usernames, employees, leaked credentials, social accounts. Tools: theHarvester, spiderfoot, maigret, ghunt, holehe, h8mail, social-analyzer, blackbird, sherlock, socialscan, nexfil, instaloader, censys, photon, metagoofil, recon-ng, exiftool, usufy/mailfy/searchfy/phonefy (+ breach APIs). Use to expand scope (hosts derived from OSINT), find valid usernames/emails for auth testing, and locate leaked credentials tied to the target. 中文触发词：OSINT、情报收集、员工信息、邮箱枚举、泄露密码、暗网、社交媒体"
version: 2.1.0
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# osint-footprint

## MISSION
Convert a company name into: hosts, employee identities, valid login identifiers, and leaked credentials — all attributed to the target, all usable by later skills.

## IRON RULES
1. **Attribution before action.** Every artifact must tie to the target (domain, MX, ASN, employee list). Unattributed data is noise and a legal risk.
2. **Emails are for auth testing only** (registration, reset, username enumeration) — never for spam/phishing outside an approved social-engineering scope.
3. **Leaked credentials must be tested against the target's own login** with a single attempt per account, respecting lockout policy.
4. **Dark web = breach corpus via APIs** (HIBP/IntelX/DeHashed keys), not illegal marketplace crawling. If no key, document the gap.
5. **Recurse:** every employee username feeds `maigret`/`sherlock`; every discovered host feeds `asset-harvest`.

## DEPTH CONTRACT
- **L1** org → **L2** domains + MX/ASN → **L3** emails/usernames → **L4** accounts on services (ghunt/holehe) → **L5** leaked credentials → **L6** valid session on target.
- Exit: every discovered identity has `accounts=checked`, `breach=checked`, and every host derived from OSINT is in `hosts.txt`.

## TOOL MAP (verified)
| Tool | Command | Output |
|---|---|---|
| theHarvester | `theHarvester -d D -b all -l 500 -f out` | hosts, emails, IPs |
| spiderfoot | `spiderfoot -s D -t DOMAIN_NAME -u all -o json -q` | full OSINT graph |
| maigret | `maigret USER -a --with-domains --folderoutput out/` | accounts + domains |
| ghunt | `ghunt email user@gmail.com` (after `ghunt login`) | Google account intel |
| holehe | `holehe EMAIL --only-used -C` | services where email is registered |
| h8mail | `h8mail -t EMAIL -c config.ini` | breach hits (needs API keys) |
| social-analyzer | `social-analyzer --username U --metadata --output json` | 900+ sites |
| blackbird | `blackbird -u USER --csv` / `-e EMAIL --pdf` | accounts + reports |
| breach APIs | `curl -s -H "hibp-api-key: $KEY" https://haveibeenpwned.com/api/v3/breachedaccount/$EMAIL` | breach names |

| socialscan | `socialscan user@mail.com` / `socialscan USER` | email/username availability (uses API checks) |
| nexfil | `nexfil -u USER -f out.txt` | username across ~350 sites |
| instaloader | `instaloader PROFILE --no-pictures` | Instagram public profile metadata |
| censys | `censys config` then `censys search 'services.http.response.headers: ...'` | Censys host/cert intel (needs API key) |
| photon | `photon -u https://D -l 2 -o out/` | OSINT crawler: emails, keys, endpoints, DNS |
| metagoofil | `metagoofil -d D -f links.txt -l 50` | public documents + metadata |
| recon-ng | `recon-ng -w proj -r script.rc` | module framework (API-key driven) |
| exiftool | `exiftool FILE` | document/image metadata (author, GPS, software) |
| usufy | `usufy.py -n USER` | username -> profiles (OSRFramework) |
| mailfy | `mailfy.py -n USER` | email-shape guessing from username |
| searchfy | `searchfy.py -q "query"` | dork-style search across engines |
| phonefy | `phonefy.py -n +91XXXXXXXXXX` | phone number footprint |

## PIPELINE
```bash
D=target.tld; O=~/recon/$D; mkdir -p $O/osint
# 1 org surface
theHarvester -d $D -b all -l 500 -f $O/osint/harvester >/dev/null 2>&1
jq -r '.[]?|select(.hosts)|.hosts[]?' $O/osint/harvester.json 2>/dev/null | sort -u >> $O/hosts.txt
spiderfoot -s $D -t DOMAIN_NAME -u all -o json -q > $O/osint/sf.json 2>/dev/null
# 2 identities
grep -rhoE '[a-z0-9._%+-]+@'"$D" $O/osint/*.json 2>/dev/null | sort -u > $O/osint/emails.txt
while read -r E; do holehe "$E" --only-used -C 2>/dev/null; done < $O/osint/emails.txt > $O/osint/holehe.txt
while read -r E; do h8mail -t "$E" -c ~/.h8mail_config.ini 2>/dev/null; done < $O/osint/emails.txt > $O/osint/breach.txt
# 3 usernames from emails
cut -d@ -f1 $O/osint/emails.txt | sort -u > $O/osint/users.txt
while read -r U; do
  maigret "$U" -a --with-domains --folderoutput $O/osint/maigret/ >/dev/null 2>&1
  blackbird -u "$U" --csv >/dev/null 2>&1
  social-analyzer --username "$U" --metadata --output json >/dev/null 2>&1
done < $O/osint/users.txt
```

## RECURSION
```bash
# hosts from OSINT -> asset-harvest -> host-coverage
sort -u $O/hosts.txt -o $O/hosts.txt
# usernames found on one service -> pivot to email guess -> holehe again
grep -rhoE '[a-z0-9._-]{4,}' $O/osint/maigret 2>/dev/null | sort -u > $O/osint/users2.txt
comm -13 $O/osint/users.txt $O/osint/users2.txt >> $O/osint/users.txt
# leaked creds -> single-attempt validation against target SSO/login
grep -iE 'password|hash' $O/osint/breach.txt | head -20 > $O/osint/creds.txt
```

## GATES
- **A:** email domain ≠ target domain and MX ≠ target → discard (third party).
- **B:** breach hit older than 2 years and password policy enforced MFA → low value; test once, note result.
- **C:** username resolves to 20+ accounts → identity is public/high-profile; check for impersonation angle (`identity-impersonation`) instead of credential attacks.
- **D:** no API keys for HIBP/IntelX → record `breach=unavailable` in the gap ledger, do not claim "no leaks".
- **E:** every OSINT host must appear in `host-coverage` output, else scope is incomplete.

## PITFALLS (measured)
- `spiderfoot` needs a long runtime; use `-u passive` first, `-u all` overnight.
- `ghunt` requires authenticated cookies (`ghunt login`); without them it exits.
- `h8mail` without config silently returns nothing — verify key presence.
- `social-analyzer` false-positives heavily; require 2+ independent tools to agree on a profile.
- Instagram/LinkedIn scraping is rate-limited and ToS-bound; keep to public metadata.

## OUTPUT
```
$O/osint/emails.txt     target-attributed emails
$O/osint/users.txt      usernames
$O/osint/holehe.txt     registered services per email
$O/osint/breach.txt     leaked-credential hits
$O/osint/maigret/       per-username account maps
$O/hosts.txt            OSINT-derived hosts (fed back)
```

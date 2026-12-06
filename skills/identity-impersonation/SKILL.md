---
name: identity-impersonation
description: "Brand and human identity impersonation: typosquats and homographs, SPF/DKIM/DMARC spoofability with proof-of-delivery, lookalike social accounts, and helpdesk/SSO identity confusion that exposes internal tickets (your proven Ticket Trick P1 pattern). Tools: dnstwist, sherlock, blackbird, social-analyzer, maigret, ghunt, holehe, dig, curl. Evidence-first, VRT-mapped. 中文触发词：身份冒用、仿冒域名、钓鱼、邮箱伪造、品牌保护、工单泄露、SSO"
version: 2.0.0
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# identity-impersonation

## MISSION
Prove an attacker can **act as the target** — to its users, its support desk, or its mail system — and that the impersonation yields data or access. Cosmetic lookalike registration is P4; delivered spoof + ticket access is P1.

## IRON RULES
1. **Registration is not impact.** A typosquat domain parked with no MX and no content is not a finding.
2. **Email spoof claim requires delivery proof:** `SPF fail/none`, `DMARC none`, message accepted by a real inbox, `Received` headers showing the forged envelope. Screenshot the inbox.
3. **Only test delivery to mailboxes you control** (your own account, a program-supplied test inbox). Never mail real employees.
4. **Identity confusion beats phishing kits.** SSO/helpdesk flows that trust an unverified email domain are the highest-yield class in your corpus (Ticket Trick: register `@target.com`-shaped address → receive internal tickets).
5. **All impersonation tests stay inside the program's social-engineering policy.** If the policy forbids SE, report the *configuration* (spoofable domain, unverified signup) without exploitation.

## DEPTH CONTRACT
- **L1** brand → **L2** domains (typo/homograph/TLD) → **L3** mail capability (MX, SPF, DKIM, DMARC) → **L4** delivery proof → **L5** identity confusion (SSO/helpdesk) → **L6** data obtained.
- Exit: every generated domain has `mx=checked spoof=tested`; every impersonation channel has a documented verdict.

## TOOL MAP (verified)
| Purpose | Command |
|---|---|
| typosquats | `dnstwist --registered -f csv -o out.csv D` |
| DNS/TXT | `dig +short MX D`; `dig +short TXT D`; `dig +short TXT _dmarc.D`; `dig +short TXT default._domainkey.D` |
| usernames | `sherlock BRAND -o out.txt --print-found` |
| accounts | `blackbird -u BRAND --csv`; `social-analyzer --username BRAND --metadata --output json` |
| person pivot | `maigret USER -a --with-domains` |
| Google identity | `ghunt email x@gmail.com` (after login) |
| email registration | `holehe EMAIL --only-used -C` |

## PIPELINE
```bash
D=target.tld; B=${D%%.*}; O=~/recon/$D; mkdir -p $O/identity
# 1 domain permutations, registered only
dnstwist --registered -f list "$D" | sort -u > $O/identity/domains.txt
dnstwist --registered -f csv -o $O/identity/typos.csv "$D"   # audit copy
# 2 which ones can receive mail (real impersonation capability)
while read -r X; do
  mx=$(dig +short MX "$X" | head -1)
  [ -n "$mx" ] && printf '%s\t%s\n' "$X" "$mx" >> $O/identity/mailcapable.tsv
done < $O/identity/domains.txt
# 3 spoofability of the real domain
{ echo "== SPF";   dig +short TXT "$D" | grep -i spf
  echo "== DMARC"; dig +short TXT "_dmarc.$D"
  echo "== DKIM";  dig +short TXT "default._domainkey.$D"; } | tee $O/identity/mail_auth.txt
# 4 brand accounts / lookalikes
sherlock "$B" -o $O/identity/sherlock.txt --print-found >/dev/null 2>&1
blackbird -u "$B" --csv >/dev/null 2>&1
social-analyzer --username "$B" --metadata --output json >/dev/null 2>&1
```

## TICKET / SSO IDENTITY CONFUSION (your corpus's P1 pattern)
Checklist, in order, against the support portal / SSO / invite flow:
1. **Unverified signup:** register with `anything@target.tld` (or `target.tld@attacker.tld` if the parser splits on the wrong `@`) — does the app accept without DNS/email verification?
2. **Domain-trusting SSO:** does the IdP auto-link an account by email domain? Register the lookalike domain, email `ceo@target.tld` shape, observe role granted.
3. **Ticket routing:** does a support ticket created from a `@target.tld` address land in the internal queue and get echoed back (subject/body/attachments)?
4. **Alias collision:** `support@`, `admin@`, `it@` aliases on a lookalike domain; check catch-all MX.
5. **Reply path:** does the desk reply from an internal address to the attacker-chosen address (thread hijack)?
Evidence: signup request, unverified state, ticket id + content screenshot, identity of internal users visible.

## RECURSION
```bash
# every lookalike that resolves -> same pipeline as the real domain
while read -r X; do dnstwist --registered -f csv -o /tmp/$X.csv "$X"; done < $O/identity/domains.txt
# every discovered employee handle -> maigret/sherlock, then holehe on guessed emails
```

## GATES
- **A:** domain registered, no MX, no content, no history → P4; log and move on.
- **B:** SPF present **and** DMARC `p=reject` **and** DKIM aligned → spoof claim invalid; do not report.
- **C:** SPF `~all` + DMARC `p=none` + delivered to your inbox with `Received` → valid finding (P3-P4 alone, chains to P1 if used in reset/SSO).
- **D:** unverified domain signup on support/SSO → test ticket visibility immediately; that is the P1.
- **E:** any test requires mailing a real employee → stop, report configuration only.

## PITFALLS (measured)
- `dnstwist` needs `--registered` to filter; without it you get hundreds of unregistered names.
- `sherlock` false-positives on generic handles; confirm profile content/branding before claiming impersonation.
- Lookalike detection tools do not check MX; capability comes from `dig MX`, not from registration.
- `holehe` output is "registered/not registered", not authentication — never phrase it as account takeover.
- Zendesk/helpdesk subdomain takeover is a separate class (dangling `*.zendesk.com` CNAME) — pair with `host-coverage`.

## VRT MAPPING
| Evidence | VRT | Priority |
|---|---|---|
| spoof + delivered + used for reset/SSO | Broken Authentication / Social Engineering | P1-P2 |
| unverified signup exposes internal tickets | Broken Authentication and Session Management | P1 |
| lookalike domain with MX serving credential page | Social Engineering > Phishing | P2-P3 |
| registered typosquat, no service | Brand/Impersonation | P4 |
| spoofable domain (no delivery test) | Email Security Misconfiguration | P3 |

## OUTPUT
```
$O/identity/typos.csv        permutations + DNS status
$O/identity/mailcapable.tsv  lookalikes that can receive mail
$O/identity/mail_auth.txt    SPF/DKIM/DMARC evidence
$O/identity/sherlock.txt     brand handles
$O/identity/ticket_proof/    signup request, ticket screenshot, headers
```

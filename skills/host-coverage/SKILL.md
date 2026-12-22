---
name: host-coverage
part: recon
description: "Aggressive completeness audit that proves NO host was skipped: per-host CT recursion, wildcard algebra, SAN mining, PTR/vhost/port surface, origin discovery, disposition ledger and a named gap queue. Use after asset-harvest, before deep testing, and whenever scope feels quiet."
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# host-coverage: the missing-host audit

## MISSION
Take `hosts.txt` and answer one question with evidence: **which target assets are still untested, and why?** Then eliminate that list. Coverage is an equation, not a feeling: every known name gets exactly one disposition backed by a command.

## AGGRESSION DOCTRINE
1. **CT is per label, not per apex.** Query `%.target.tld` and every `%.api.target.tld` found. Certificates leak namespaces.
2. **SANs, PTR and vhosts are hostnames.** Every certificate on every port, every reverse record, every Host header that answers is a candidate.
3. **A host with no HTTP is still a host.** DNS exists, so takeover, mail, DNS and service vectors exist.
4. **A gap is a queue item, not a verdict.** A host marked unknown is a task, never a footnote.
5. **Coverage is recomputed after every new batch.** Any new host invalidates the audit and re-opens it.
6. **No report leaves this skill while a known host lacks a disposition or a gap lacks a named next test.**

## IRON RULES
1. Every host has exactly one state: `tested`, `queued`, `excluded`, `wildcard`, `dead`, `parked`.
2. Every excluded/dead row carries evidence: status code, DNS answer, or certificate mismatch.
3. Wildcards are captured per namespace (apex, L2, L3), not once globally.
4. `tested + queued + excluded + wildcard + dead + parked == total`, or the audit is wrong.
5. Ports and non-HTTP services are assets, not noise.
6. Origin discovery is part of coverage: a CDN edge without a tested origin is half-covered.
7. Re-audit on a new certificate, a new asset-harvest pass, or any new host from any skill.

## DEPTH CONTRACT
- **L0** apex → **L1** host → **L2** host namespace (`api.x.tld`) → **L3** vhost (`Host:` variations on one IP) → **L4** origin IP (ASN/direct, bypassing CDN) → **L5** non-HTTP service (port/protocol).
- For every level the equation must close; a level with unclassified rows blocks handoff.
- **Exhaustion:** every `queued` row has a named next test this round, zero `unknown`, and every exclusion has a reason.
- **Re-entry:** new host, new SAN, new PTR answer, new port, new vhost, new origin, or new certificate on a known host.

## TOOL MAP (verified)
| Purpose | Command |
|---|---|
| CT per host | `curl -s "https://crt.sh/?q=%25.$H&output=json" \| jq -r '.[].name_value'` |
| CertSpotter | `curl -s "https://api.certspotter.com/v1/issuances?domain=$H&include_subdomains=true&expand=dns_names"` |
| Resolve | `dnsx -l hosts.txt -a -cname -resp -silent` |
| PTR sweep | `dnsx -l ips.txt -ptr -resp -silent` |
| Wildcard probe | `dnsx -d $D -w random_labels.txt -resp -silent` |
| SAN mining | `tlsx -l resolved.txt -san -cn -silent` |
| Origin/ASN | `asnmap -d $D -silent`; `cdncheck -i live.txt -silent` |
| Ports | `naabu -l live.txt -top-ports 100 -silent` |
| HTTP probe | `httpx -l live.txt -sc -title -td -silent` |
| TLS probe | `tlsx -l live.txt -san -cn -tls-version -silent` |
| urlscan cache | `curl -s "https://urlscan.io/api/v1/search/?q=domain:$D" \| jq -r '.results[].page.domain'` |
| Zone transfer | `dig +short AXFR $D @$(dig +short NS $D \| head -1)` |

## PIPELINE
```bash
D=target.tld; O="${AIYZEN_CAMPAIGN:-$HOME/work/$D}"; mkdir -p "$O/state"
sort -u "$O/hosts.txt" -o "$O/hosts.txt" 2>/dev/null

# 1 per-host CT recursion (two levels, cached per host)
: > "$O/state/ct2.txt"
for H in "$D" $(cat "$O/hosts.txt" 2>/dev/null); do
  [ -z "$H" ] && continue
  f="/tmp/ct.$H"
  curl -s "https://crt.sh/?q=%25.$H&output=json" | jq -r '.[].name_value' 2>/dev/null | tr ',' '\n' > "$f"
  curl -s "https://api.certspotter.com/v1/issuances?domain=$H&include_subdomains=true&expand=dns_names" | jq -r '.[].dns_names[]' 2>/dev/null >> "$f"
  grep -E "\b$D\b" "$f" | sed 's/\*\.//' | sort -u >> "$O/state/ct2.txt"
  sleep 2
done

# 2 merge + wildcard algebra per namespace
cat "$O/hosts.txt" "$O/state/ct2.txt" 2>/dev/null | sort -u > "$O/hosts.raw.txt"
for ns in "$D" $(awk -F. 'NF>=4{print}' "$O/hosts.raw.txt" | sed -E 's/^[^.]+\.//' | sort -u); do
  rnd=$(head -c 8 /dev/urandom | base64 | tr -d '/+=' | tr 'A-Z' 'a-z')
  printf '%s\n' "$rnd" > /tmp/rnd."$ns"
  ans=$(dnsx -d "$ns" -w /tmp/rnd."$ns" -resp -silent 2>/dev/null)
  [ -n "$ans" ] && printf '%s\t%s\n' "$ns" "$ans" >> "$O/state/wildcard.tsv"
done

# 3 liveness, certs, ports, vhost, origin
dnsx -l "$O/hosts.raw.txt" -a -cname -resp -silent > "$O/state/live.txt"
tlsx -l "$O/state/live.txt" -san -cn -silent 2>/dev/null | grep -oE '[a-z0-9*._-]+\.'"$D" >> "$O/state/ct2.txt"
httpx -l "$O/state/live.txt" -sc -title -td -silent > "$O/state/http.txt"
naabu -l "$O/state/live.txt" -top-ports 100 -silent > "$O/state/ports.txt"
asnmap -d "$D" -silent > "$O/state/asn.txt" 2>/dev/null
cdncheck -i "$O/state/live.txt" -silent > "$O/state/edge.txt" 2>/dev/null

# 4 origin discovery: IPs that answer for the name but are not the CDN
awk '{print $2}' "$O/state/live.txt" | grep -E '^[0-9.]+$' | sort -u > "$O/state/ips.txt"
while read -r ip; do
  [ -z "$ip" ] && continue
  san=$(echo | openssl s_client -connect "$ip:443" -servername "$D" 2>/dev/null | openssl x509 -noout -text 2>/dev/null | grep -oE '[a-z0-9*._-]+\.'"$D" | head -1)
  [ -n "$san" ] && printf '%s\t%s\n' "$ip" "$san" >> "$O/state/origins.tsv"
done < "$O/state/ips.txt"

# 5 disposition algebra: every known host gets exactly one state
: > "$O/state/disposition.tsv"
while read -r H; do
  [ -z "$H" ] && continue
  if grep -qF "$H" "$O/state/http.txt" 2>/dev/null; then
    printf '%s\ttested\n' "$H" >> "$O/state/disposition.tsv"
  elif grep -qF "$H" "$O/state/live.txt" 2>/dev/null; then
    printf '%s\tqueued\n' "$H" >> "$O/state/disposition.tsv"
  elif grep -qF "$H" "$O/state/wildcard.tsv" 2>/dev/null; then
    printf '%s\twildcard\n' "$H" >> "$O/state/disposition.tsv"
  else
    printf '%s\tdead\n' "$H" >> "$O/state/disposition.tsv"
  fi
done < "$O/hosts.raw.txt"
awk -F'\t' '$2!="tested" && $2!="excluded"' "$O/state/disposition.tsv" > "$O/state/gaps.tsv"
```

## RECURSION
```bash
# any host with 3+ labels is a namespace: CT it again
awk -F. 'NF>=4' "$O/hosts.raw.txt" | sed -E 's/^[^.]+\.//' | sort -u > "$O/state/namespaces.txt"
while read -r N; do
  [ -z "$N" ] && continue
  curl -s "https://crt.sh/?q=%25.$N&output=json" | jq -r '.[].name_value' 2>/dev/null | tr ',' '\n' | sed 's/\*\.//' >> "$O/state/ct2.txt"
  sleep 2
done < "$O/state/namespaces.txt"

# new names -> re-resolve -> re-audit; one full pass must not add names
cat "$O/state/ct2.txt" >> "$O/hosts.raw.txt"
sort -u "$O/hosts.raw.txt" -o "$O/hosts.raw.txt"
printf '%s\ttotal=%s\tlive=%s\ttested=%s\n' "$(date -Is)" "$(wc -l < "$O/hosts.raw.txt")" "$(wc -l < "$O/state/live.txt")" "$(grep -c $'\ttested$' "$O/state/disposition.tsv")" >> "$O/state/coverage.tsv"
```

## DECISION GATES (routing, never stopping)
| Gate | Signal | Action |
|---|---|---|
| A | wildcard detected at any namespace | filter brute results by the wildcard A record, mark namespace wildcard |
| B | host resolves but `httpx` empty | non-HTTP service; queue protocol-specific testing, still in scope |
| C | `gaps.tsv` non-empty | assign each row to a skill with a next action, or document exclusion proof |
| D | CDN host with no target SAN | exclude from path testing, keep for takeover/DNS checks |
| E | origin IP discovered and non-CDN | promote to primary test queue; test Host header and cert match |
| F | vhost answers 2xx/30x that no DNS name covers | add as a virtual asset, queue for `url-js-harvest` |
| G | coverage equation does not close | audit the classifier before trusting any percentage |
| H | new host or SAN after handoff | re-open coverage, requeue, and re-run the equation |

## FORCED PIVOTS (when coverage looks complete too early)
1. **Certificate origins:** query CT for every IP's SAN set, not only names.
2. **PTR sweep:** every IP in the ASN → reverse DNS → new namespaces.
3. **Vhost brute:** known names against every origin IP with alternate Host headers.
4. **Alt ports:** 8080/8443/9443/3000/5000/8000/9000 services often bypass the main vhost.
5. **Subsidiary domains:** MX/NS relationships and acquired-brand domains.
6. **Cloud aliases:** app-service and bucket hostnames from JS and DNS TXT verification records.
7. **Status pages and docs:** often hosted on separate providers with separate certificates.
8. **Mobile backends:** APK strings that point at hosts absent from web recon.

## PITFALLS (measured)
- crt.sh 502 under load: retry with 10 s backoff and per-host cache.
- `tlsx` repeats the wildcard SAN for every wildcard host; dedupe by SAN value.
- `naabu` on CDN edges is noise; run it on origin IPs.
- `httpx` hides non-HTTP services by design; absence of HTTP is not absence of host.
- A CDN CNAME does not prove the origin is covered; find the IP behind it.
- urlscan search needs a key; unauthenticated calls return 401.

## OUTPUT
```
$O/hosts.raw.txt             every known name after recursion
$O/state/live.txt            resolvable names
$O/state/http.txt            HTTP-speaking subset
$O/state/ports.txt           port surface
$O/state/origins.tsv         IP + matching certificate
$O/state/wildcard.tsv        wildcard per namespace
$O/state/disposition.tsv     host + one state
$O/state/gaps.tsv            queued/untested hosts (must be empty before handoff)
$O/state/coverage.tsv        per-pass equation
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

**This skill owns:** Aggressive completeness audit that proves NO host was skipped: per-host CT recursion, wildcard algebra, SAN mining, PTR/vhost/port surface, origin discovery, disposition ledger and a named gap queue.

**It does not:** escalate, prove, report or file. Those belong to the skills below, and a result must leave this skill by name.

| If you need | Load |
| mapping is done and the class needs testing | the matching `hunt-*` from the `total-kill` router |
| a primitive appeared while mapping | `escalation-on-landing` |
| need one path from surface to an asset | `total-kill` |
| coverage doubt or a suspected skip | `what-did-imiss`, `recon-ledger` |
| ownership or scope question | `recon-scope-triage`, `scope-policy` |
| a secret or credential surfaced | `info-disclosure`, then `escalation-on-landing` |
| the surface is mapped and the class needs tests | `test-matrix` |
| the mapped surface should be a node with provenance | `obsidian-memory` |
## AGGRESSION HOOK

Mapping is not progress until a primitive exists. A host list, a path list and a JS bundle are inputs, not results. Push until the map names a testable surface for a specific class, or record the exact gate that stops it.

**Planner output:** `state/recon/<skill>/results.jsonl`, one row per action with `surface`, `result`, `confidence`, `next_skill`.

## HANDOFF
`hosts.raw.txt` and `origins.tsv` go to `url-js-harvest`, `info-disclosure` and `osint-footprint`. Any gap row is an obligation: name the skill, the next command, and the evidence that would close it.

## ENGINE WIRING (required)

- **Takeover is a handoff, not a note.** Every dangling CNAME / takeover-candidate row goes to `subdomain-takeover` in the same round (a takeover is a Critical chain primitive: OAuth redirect_uri, cookie domain, email MX). Marking it "candidate" and moving on is the miss.
- **Proof of no-skip.** Run `python3 "$AIYZEN_ROOT"/scripts/recon_ledger.py --target "$D"`; `recon/gaps.tsv` is the machine proof that no host was skipped, and `state/frontier.jsonl` is the shared blackboard handed to `expansion-loop`.
- **Contract + rank.** Run `asset_graph.py --target "$D"` so every host has a `state/recon/assets.jsonl` row, a C1 rank, and triggers.
## FILING RULE (hard)

- The agent drafts. The operator files.
- Never submit a report, send an email or message, post a public comment, or share a report link with the program or any third party.
- Prepare the package and the exact submission fields, then stop at READY_FOR_OPERATOR_REVIEW.
- If another section says submit, send or share, read it as prepare for the operator.
- Test actions defined by the skill, such as registering an account or receiving mail in a mailbox you control, are not filing.


## AYZEN EXPANSION (2026-12-21): TLS fingerprint clustering (backlog C2)

Two hosts with the same JARM hash share a TLS stack: same software, often the same origin. Cluster first, then look for the outlier.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
tlsx -l "$C/state/live.txt" -p 443 -jarm -ja3s -silent -json -c 2 -o "$C/state/tls_fingerprints.jsonl"
python3 - "$C" <<'PYJ'
import json, collections, sys
rows=[json.loads(l) for l in open(sys.argv[1]+'/state/tls_fingerprints.jsonl') if l.strip()]
cl=collections.Counter(r.get('jarm_hash') for r in rows if r.get('jarm_hash'))
for h,n in cl.most_common(): print(h, n, [r['host'] for r in rows if r.get('jarm_hash')==h][:4])
PYJ
```

Rules:
- A cluster of one is an outlier: check its IP, cert and vhost first (example-example-host.example.com is the canonical example).
- The same JARM on different IPs means the same stack somewhere else - cross-check with the cert and body hash before claiming a shared origin.
- `mismatched: true` or `expired: true` in the JSON is itself a lead (default vhost, stale certs).
- Fingerprints are recorded per host; the tech cluster goes to `visual-tech-recon`.


## AYZEN EXPANSION (2026-12-21): HTTP/1.1 vs HTTP/2 differential (backlog C6)

The same URL can reach a different backend per protocol (an h1-only origin, a WAF that inspects one version, an internal vhost on the h2 listener).

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/protocol_diff.py" --campaign "$C" --paths /
# -> state/protocol_diff.tsv        host, proto, status, size, body_sha, server
# -> state/protocol_diff_flags.json flags per host (+ http3_available)
```

Rules:
- Always run the H1-vs-H1 control: a body that differs from itself is dynamic, not a protocol difference.
- A status/server/header difference between H1 and H2 is a real backend split: route it to api-recon with the exact evidence.
- A size difference with a dynamic control is a load-balancer lead (two backends), not a protocol claim.
- HTTP/3 is a recorded gap when curl lacks `--http3`; never claim it was checked.


## AYZEN EXPANSION (2026-12-21): default-vhost certificate pivot (backlog C7)

Name nothing (no SNI) or a random SNI and the box answers with its DEFAULT vhost: the certificate usually names a different brand on the same IP.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/vhost_cert_pivot.py" --campaign "$C"
# -> state/vhost_cert_pivot.tsv   ip, mode(nosni|random), subject_cn, sans
# -> state/vhost_cert_pivot.json  per-IP both handshakes
```

Rules:
- Every SAN on a default vhost cert is an association lead with proof (`osint/relations.jsonl` row), never a silent addition and never an immediate test.
- A Cloudflare/CloudFront default cert names the CDN, not the target: label it third-party and move on.
- `default CN` that matches a known host confirms the origin; one that names an unknown brand is the real find.
- Record both modes: some stacks answer differently with and without SNI.


## Executor (2026-12-21): `01_working/loop/dnssec_walk.py` (backlog C19)

An NSEC-signed zone hands out its whole name space; NSEC3 does not.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/dnssec_walk.py" --campaign "$C" --max-names 500
# -> state/dnssec_walk.tsv   domain, state(unsigned|nsec|nsec3|no-nsec|error), names_found
# -> urls/dnssec_names.txt
```

Rules:
- DNSKEY first: no key means unsigned, and that is recorded as such.
- Walk the NSEC chain from the apex, bounded, one resolver, sequential.
- An NSEC3 zone yields **no names** (hashed): record `nsec3`, never claim enumeration.
- Measured 2026-12-21 on 26 domains: example.com and example.edu are signed with NSEC3, the rest unsigned, 0 names walked.


## Executor (2026-12-21): `01_working/loop/timing_oracle.py` (backlog C25)

When every answer is the same 404, timing still separates "checked and said no" from "nothing there".

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/timing_oracle.py" --campaign "$C" --hosts 10 --samples 3
# -> state/timing_oracle.tsv         host, path, kind(control|known|candidate), status, ms_median
# -> state/timing_oracle_flags.json  slow candidates with median/control/ratio
```

Rules:
- Five random controls per host first; a candidate needs median > 1.5x control AND +60 ms.
- A timing difference is a lead, never a finding: confirm the path with a real request before claiming existence.
- Network jitter is noise: the ratio and the absolute delta must both hold.
- 1 request/second per host, 2 hosts in parallel.
- Measured 2026-12-21 on 10 hosts: 66 samples, 0 slow candidate (no oracle today).


## Executor (2026-12-21): `01_working/loop/method_surface.py` (backlog C29)

A route that answers GET may also accept PUT/PATCH/DELETE, or advertise TRACE.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/method_surface.py" --campaign "$C" --hosts 60
# -> state/method_surface.tsv        host, path, options_status, allow, head_status, trace_status
# -> state/method_surface_flags.json  interesting paths with write methods or TRACE
```

Rules:
- OPTIONS first, read `Allow`; then HEAD; then TRACE (recorded, never abused - no echo of request).
- PUT/PATCH/DELETE in Allow is a write surface: hand it to the matching hunt skill, never send a write during recon.
- TRACE enabled is a low finding: record it.
- Paths come from the version sweep (ALIVE/AUTH/VALIDATED/REDIRECT) plus `/`, capped at 3 per host.
- 1 request/second per host, 2 hosts in parallel.
- Measured 2026-12-21: 60 hosts, 64 probes, 44 interesting, 0 with write methods or TRACE.


## Executor (2026-12-21): `01_working/loop/zone_transfer.py` (backlog C38)

A zone transfer is rare but total: every name at once.

```bash
C="${AIYZEN_CAMPAIGN:-$PWD}"
python3 "$C/01_working/loop/zone_transfer.py" --campaign "$C"
# -> state/axfr.tsv               domain, ns, status(ok|refused|failed|timeout), records
# -> state/axfr/<domain>.zone.txt only when a transfer really succeeded
```

Rules:
- One AXFR per nameserver, 10 s timeout, no retry storm.
- `failed` (Transfer failed) and `timeout` are distinct and both recorded.
- A transferred zone is parsed like any other name source and fed to asset-harvest.
- Measured 2026-12-21: 26 domains, 120 NS queries, 0 transfers (86 failed, 34 timeout).

## HANDOFF (mandatory)

1. **Hub / Obsidian (auto-synced)** - the hub must reflect this skill's result before you yield. Run `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/skill_sync.py --target <t>` (the `vault-autosync` plugin also runs it on stop/session-idle, so it updates without being told). It writes the node to [[Work Hub]] and [[Targets/<target>/...]] with provenance (source + evidence). If a run ends without this, the NEXT skill's start gate `vault_guard.py` fails with an ERROR and a HINT to run skill_sync.
2. **AIYZEN-HUB (auto: full VAULT-TREE feed, ALL backends)** - before yielding run `aiyzen-hub feed <t>` (fallback `python3 "${AIYZEN_ROOT:-$( [ -d $HOME/arsenal-skills/scripts ] && echo $HOME/arsenal-skills || echo $HOME/.aiyzen )}"/scripts/hub_all.py --target <t>`). It aggregates this skill's output into `state/leads.jsonl` + [[Targets/<target>/Leads Hub]] and mirrors the FULL vault TREE (dirs + every note) to EVERY hub: PRIMARY = Obsidian vault + SilverBullet desktop (space = same vault, zero-copy) + SilverBullet web mirror; MIRRORS = SiYuan doc tree, Trilium tree; plus Neo4j ingest+paths, hub app, HackMap - so each one can build its own nodes and interconnect. The feed is IDEMPOTENT: it reuses the existing notebook/parent/note set and rebuilds children, never appends duplicates. Every 5 test rounds the loop re-runs it. No lead stays only in chat.
**MANDATORY on every run (any session, after any restart):** DISK-FIRST - write `state/tests/<skill>/report.md` + `report.json` + `raw/` BEFORE feeding; every download goes to disk. LOOP - in a category loop call `category_loop.py next/advance`; a silent/failed subagent = round zero (rerun on another free model). MONITOR - after each landing run `loop_monitor.py --target <t>` (exit 1 = anomaly + hint) and `lead_categorizer.py --target <t>` for new leads. DIRECTION - persist every verdict/gate/next lever with `direction_note.py --target <t> "<note>"` (vault Direction.md) and link leads via `--lead <id>`. ESCALATE - total-kill standard: keep every finding open until Critical/P1; Medium/Low are unfinished. A close needs two different-premise loops + a named gate; quality over quantity (one proven Critical over ten Mediums); set `total_kill: true` in findings.jsonl only when proven; log every attempt with `escalation_log.py` (premise/test/result/gate) or it did not happen. TOP - read `Brain/TOP.md` (or `hub_store.py --top`) first: ranked findings, escalation gaps, chains, coverage; ADVISOR - operator-invoked only: run `aiyzen advisor --project <task dir>` when the operator asks, then consume its .json actionable_leads; never auto-launch or daemonize it. SUBQ COUNCIL - the hourly subq-council tick (Savant 1.4 full-snapshot survey + Snap 1.3 top-10 decision) reads this handoff's hub/brain/state; on the operator's `subq tick` or the hourly automation run `scripts/subq_sync.py --project <dir>` (no-op when the snapshot hash is unchanged, `--now` forces). BRAIN - run `hub_feeder.py --target <t> --ensure` (starts the background DB feeder) then `--once` to sync now; the per-project DB lives inside the vault (`<vault>/Brain/hub.kuzu` + `hub.duckdb`) and auto-derives findings, escalation gaps, blast radius, chain candidates, coverage gaps and what-did-i-miss notes.
3. **Next owner** - `url-js-harvest` has FULL read access to the whole campaign directory (`state/`, `urls/`, `mine/`, `recon/`, `findings/`, `audit/`, evidence) AND the AIYZEN-HUB state (`state/leads.jsonl`, `state/lead_graph.json`, `state/neo4j_paths.json`, [[Targets/<target>/Leads Hub]]) before it starts - never a slice. Fallback owner is `campaign-autopilot` if the primary cannot run; route on the typed row (`next_skill`).

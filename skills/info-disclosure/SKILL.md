---
name: info-disclosure
description: "Hunt sensitive-data exposure across every host: .git repos, sourcemaps, backups, .env, swagger/OpenAPI, debug endpoints, stack traces, logs, directory listings, cloud buckets, APK keys, and support-desk ticket leakage. Tools: gitjacker git-dumper trufflehog gitleaks noseyparker s3scanner cloud_enum apkleaks jsmine sourcemapper retire pdfinfo. VRT-mapped, evidence-first, chain-aware. 中文触发词：信息泄露、敏感数据、源码泄露、备份文件、云存储、调试接口、工单泄露"
version: 2.0.0
author: Muhammad Arslan Akhtar
license: MIT
platforms: [linux]
---

# info-disclosure

## MISSION
Find data the target did not mean to publish, prove it is **real** (not placeholder), then chain it into access. A leaked `.env` alone is P3; a leaked `.env` + a working key is P1.

## IRON RULES
1. **Real data or it is not a finding.** Placeholder (`changeme`, `example.com`, `AKIAIOSFODNN7EXAMPLE`) is noise.
2. **Redact before reporting.** Prove access, never paste customer PII; use the first 20 records and mask identifiers.
3. **Every leak gets a blast-radius statement:** how many records, whose, what an attacker can do next.
4. **Chain or downgrade.** Info disclosure without a pivot is usually P3/P4; document the pivot attempt.
5. **Test all hosts.** The forgotten `dev-`, `staging-`, `admin-` host leaks; the apex does not.

## DEPTH CONTRACT
- **L2** host → **L3** path class (repo/backup/config/docs/debug/log/bucket) → **L4** artifact → **L5** credential/session → **L6** downstream data access.
- Exit: every host has `repo backup config docs debug bucket` marked; every artifact has `placeholder|real|redacted` verdict.

## TOOL MAP (verified)
| Class | Command |
|---|---|
| .git | `gitjacker https://H -o out` / `git-dumper https://H/.git out` |
| secrets | `noseyparker scan . && noseyparker report`; `gitleaks detect -s . -v`; `trufflehog filesystem . --only-verified` |
| sourcemaps | `sourcemapper -jsurl https://H/app.js -output out/` |
| JS secrets | `jsmine -u https://H/app.js -o out.json` |
| S3/GCS | `s3scanner scan --bucket NAME` / `--buckets-file f.txt` |
| multi-cloud | `cloud_enum -k keyword -l out.txt` |
| APK | `apkleaks -f app.apk -o out.txt` |
| deps | `retire --path out/` |
| PDF metadata | `pdfinfo doc.pdf`; `pdftotext doc.pdf -` |

## PIPELINE (per host)
```bash
D=target.tld; O=~/recon/$D; mkdir -p $O/disclosure
while read -r H; do
  # 1 repo + common artifacts
  curl -sk -o /dev/null -w '%{http_code} .git/HEAD\n' "https://$H/.git/HEAD"
  for p in .env .env.bak config.json config.php.bak backup.zip backup.sql db.sql .DS_Store \
           swagger.json openapi.json api-docs v2/api-docs actuator/env actuator/heapdump \
           phpinfo.php server-status debug.log logs/error.log .well-known/security.txt; do
    printf '%s %s\n' "https://$H/$p" "$(curl -sk -o /dev/null -w '%{http_code} %{size_download} %{content_type}' "https://$H/$p")"
  done > $O/disclosure/$H.paths
  # 2 debug/profile endpoints (JSON body = usually live)
  grep -E '^(.*) (200|401|403) ' $O/disclosure/$H.paths | awk '{print $1}' > $O/disclosure/$H.cands
  # 3 fetch and classify
  while read -r U; do
    B=$O/disclosure/$(echo "$U"|md5sum|cut -c1-8).body
    curl -skL "$U" -o "$B"
    grep -qiE 'SQLSTATE|Traceback|stack trace|Exception in thread|root:|password|secret' "$B" \
      && echo "LEAK $U $(wc -c < "$B")B" >> $O/disclosure/hits.txt
  done < $O/disclosure/$H.cands
done < $O/hosts.txt
# 4 buckets from keywords/domains
cloud_enum -k "${D%%.*}" -l $O/disclosure/buckets.txt >/dev/null 2>&1
awk '/open|public/{print $0}' $O/disclosure/buckets.txt
# 5 APK + docs metadata
apkleaks -f app.apk -o $O/disclosure/apk.txt 2>/dev/null
```

## RECURSION
```bash
# any recovered repo/env -> search for more credentials -> test them (single attempt)
noseyparker scan $O/disclosure --datastore $O/disclosure/np.db >/dev/null && noseyparker report --datastore $O/disclosure/np.db
trufflehog filesystem $O/disclosure --only-verified
# bucket names found in JS -> enumerate again (buckets are recursive: list -> objects -> versions)
grep -rhoE '[a-z0-9.-]+\.s3[.-][a-z0-9-]*\.amazonaws\.com' $O/mine/*.js 2>/dev/null | sort -u | \
  sed -E 's#.*//?([a-z0-9.-]+)\..*#\1#' | while read -r B; do s3scanner scan --bucket "$B"; done
```

## GATES
- **A:** `.git/HEAD` 200 → stop everything else on that host; clone first (`gitjacker`), secrets are in history.
- **B:** `200` but body is the SPA shell/`<html>` for `.env` → soft-404; reject.
- **C:** secret found → `--only-verified` or replay against its service. Fail = informational.
- **D:** bucket listing works but objects are placeholders → P4; objects contain real user data → P1/P2 with count + sample.
- **E:** debug endpoint exposes env vars → check for DB/cloud creds, then attempt one read; no attempt = no impact claim.
- **F:** Ticket/helpdesk data visible (support portal, SSO confusion) → see `identity-impersonation`; this is the highest-value disclosure class in your corpus.

## PITFALLS (measured)
- `s3scanner scan --bucket` is read-only unless `--dangerous`; never enable `--dangerous` on production scope.
- `cloud_enum` needs `-l` for a logfile or output is console-only.
- `apkleaks` requires `-f` and writes plaintext secrets to the output file; store it outside the repo.
- `gitleaks detect -s` scans history only if the dir is a git repo; bare dumps need `--no-git`.
- `pdfinfo`/`pdftotext` (poppler) are the working metadata path; `metagoofil` upstream is Python 2 and does not run here.

## VRT MAPPING (from your corpus)
| Evidence | VRT category | Typical priority |
|---|---|---|
| repo/env with live creds | Sensitive Data Exposure > Credentials | P1-P2 |
| ticket/helpdesk internal data | Broken Authentication and Session Management | P1 |
| customer PII endpoint | Sensitive Data Exposure > PII | P1-P2 |
| backup/DB dump | Sensitive Data Exposure > Database | P2 |
| sourcemap with secrets | Sensitive Data Exposure > Source Code | P2-P3 |
| stack traces/debug only | Information Disclosure > Path/Stack | P3-P4 |

## OUTPUT
```
$O/disclosure/hits.txt     LEAK lines with URL + size
$O/disclosure/*.body       fetched artifacts (redact before sharing)
$O/disclosure/buckets.txt  cloud enumeration log
$O/disclosure/apk.txt      mobile secrets
```

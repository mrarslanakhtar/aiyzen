# Bugcrowd live scope fetch (Hacker API)

Fetch any Bugcrowd engagement's live details and scope before validating or filing. This is a general guide, not tied to one program. Use it to compare the platform's current scope with the local `state/scope.json`; the operator is the final authority on scope.

## Token

The header must read `Token <uuid>`.

Resolution order:

1. `HACKER_API_TOKEN`
2. `BUGCROWD_API_TOKEN`
3. The same variables in `~/.bashrc`, `~/.bash_profile` or `~/.profile`

A non-interactive shell may not load `~/.bashrc`, so read the value directly. Never print it.

```bash
TOKEN=$(grep -m1 -E 'export (BUGCROWD_API_TOKEN|HACKER_API_TOKEN)=' ~/.bashrc \
  | sed -E 's/export (BUGCROWD_API_TOKEN|HACKER_API_TOKEN)=//; s/^"//; s/"$//')
```

If the value is a raw uuid, prefix it: `Authorization: Token <uuid>`.

Base URL:

| Platform | URL |
|---|---|
| Bugcrowd (US) | `https://hacker-api.bugcrowd.com` |
| Bugcrowd (EU) | `https://hacker-api.eu.bugcrowd.net` |

A token is valid only on the platform where it was created.

## Step 1: slug to engagement UUID

The `/v1/engagements/{id}` endpoint takes a UUID, not the URL slug. The engagement URL gives the slug, so resolve it first.

```bash
SLUG="example-program"
ENGAGEMENT_ID=$(curl -sS \
  -H "Accept: application/json" \
  -H "Authorization: Token $TOKEN" \
  "https://hacker-api.bugcrowd.com/v1/engagements" \
  | jq -r ".data[] | select(.attributes.code == \"$SLUG\") | .id" | head -n 1)
```

If the slug is unknown, match on name:

```bash
ENGAGEMENT_ID=$(curl -sS \
  -H "Accept: application/json" \
  -H "Authorization: Token $TOKEN" \
  "https://hacker-api.bugcrowd.com/v1/engagements" \
  | jq -r '.data[] | select(.attributes.name? // "" | ascii_downcase | contains("example")) | .id' | head -n 1)
```

An empty result means the program is not on this account, the token is on the other platform, or the list is paginated (`limit` 20, `pagination.has_more`). Page through, or use the script below.

## Step 2: engagement details

```bash
curl -sS -H "Accept: application/json" -H "Authorization: Token $TOKEN" \
  "https://hacker-api.bugcrowd.com/v1/engagements/${ENGAGEMENT_ID}" | jq '.data.attributes'
```

Returns name, code, state, brief, reward range, organization and severity config.

## Step 3: in-scope and out-of-scope targets

```bash
curl -sS -H "Accept: application/json" -H "Authorization: Token $TOKEN" \
  "https://hacker-api.bugcrowd.com/v1/engagements/${ENGAGEMENT_ID}/scope" \
  > "${SLUG}_live_scope.json"
jq . "${SLUG}_live_scope.json"
```

Returns `engagement_id`, `vrt_version`, `last_updated_at`, `in_scope[]` (id, type, value, target group, categories, reward range), `out_of_scope[]` and `vrt_exclusions[]`.

## One-shot helper

```bash
#!/usr/bin/env bash
# bugcrowd-fetch.sh <slug> [outfile]
set -euo pipefail
TOKEN=$(grep -m1 -E 'export (BUGCROWD_API_TOKEN|HACKER_API_TOKEN)=' ~/.bashrc \
  | sed -E 's/export (BUGCROWD_API_TOKEN|HACKER_API_TOKEN)=//; s/^"//; s/"$//')
SLUG="${1:?usage: bugcrowd-fetch.sh <slug> [outfile]}"
OUT="${2:-${SLUG}_live_scope.json}"
ID=$(curl -sS -H "Accept: application/json" -H "Authorization: Token $TOKEN" \
  "https://hacker-api.bugcrowd.com/v1/engagements" \
  | jq -r ".data[] | select(.attributes.code == \"$SLUG\") | .id" | head -n 1)
[ -n "$ID" ] || { echo "ERROR: slug '$SLUG' not found on this account" >&2; exit 1; }
echo "Engagement UUID: $ID"
curl -sS -H "Accept: application/json" -H "Authorization: Token $TOKEN" \
  "https://hacker-api.bugcrowd.com/v1/engagements/${ID}/scope" > "$OUT"
echo "Scope written to $OUT"
jq '.data.in_scope[]?.value // empty' "$OUT" 2>/dev/null || jq '.in_scope[]?.value' "$OUT"
```

## Repo helpers

- `scripts/bugcrowd_fetch.py --code <slug> --out scope.json --md scope.md` resolves the engagement, fetches scope and brief, and writes a `scope.json` compatible with `scope_check.py`.
- `scripts/bugcrowd_fetch.py --list` lists engagements.
- `report-lifecycle/scripts/bugcrowd_submissions.py` handles token resolution, pagination, submissions and submission activity. It is read-only.

## Scope verification rule

The operator is the overruler on scope. The live API scope and the local `scope.json` are references, not verdicts.

1. Pull the live scope.
2. Compare it with the local scope.
3. If they disagree, do not self-resolve. Surface both values to the operator and ask for a decision.
4. Until the operator rules, treat a target that is local-only as operator-gated: record the caveat, do not file that target's report.
5. The operator may confirm or reject either way. Record the decision and proceed or park on that basis.

## Failure modes

- `401`: wrong token or the other platform. Do not retry.
- Empty `data`: program not on the account, or pagination not followed.
- `403`: token scope or resource ownership.
- `429`: rate limit; back off and resume from the last offset.
- A network error is not an empty scope. Record it and retry later.

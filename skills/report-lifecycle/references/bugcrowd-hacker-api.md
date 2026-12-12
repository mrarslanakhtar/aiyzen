# Bugcrowd Hacker API (read-only)

The harness reads the operator's own submissions to know what is filed, what the
platform recorded, and what the platform says now. It never files, comments,
votes or edits. The operator files; the operator decides.

## Token

The header must read `Token <uuid>`.

Resolution order in `scripts/bugcrowd_submissions.py`:

1. `HACKER_API_TOKEN`
2. `BUGCROWD_API_TOKEN`
3. The same variables in `~/.bashrc`, `~/.bash_profile` or `~/.profile`

A raw uuid is normalized to `Token <uuid>`. The value is never printed.

Base URL:

| Platform | URL |
|---|---|
| Bugcrowd (US) | `https://hacker-api.bugcrowd.com` |
| Bugcrowd (EU) | `https://hacker-api.eu.bugcrowd.net` |

Set `BUGCROWD_API_URL` for the EU platform. A token is valid only on the platform
where it was created. Using it on the other platform returns `401 invalid_token`.

## Endpoints used

| Command | Endpoint | Returns |
|---|---|---|
| `engagements` | `GET /v1/engagements` | id, code, name, state, type |
| `list` | `GET /v1/submissions` | flat rows: id, engagement_id, title, state, severity, needs_action, last_activity_at |
| `show` | `GET /v1/submissions/<id>?include=activities` | attributes plus `submission_activity` rows (key, created_at, actor_type) |
| `check` | same as `show` | state, severity, VRT, needs flag for a bundle ref |
| `export` | `list` + optional `show` per row | JSONL snapshot and a state/severity summary |

Pagination is `offset` + `limit` (max 20) with `pagination.has_more` and
`pagination.total_count`. The script sleeps 0.4 s between pages and between
detail calls.

## Commands

```bash
SCRIPT=~/.config/opencode/skills/report-lifecycle/scripts/bugcrowd_submissions.py

# confirm the token and map engagement ids to names
python3 "$SCRIPT" engagements --pages 3
python3 "$SCRIPT" engagements --all --json

# every submission, then filtered views
python3 "$SCRIPT" list
python3 "$SCRIPT" list --state new
python3 "$SCRIPT" list --severity p1_critical
python3 "$SCRIPT" list --needs-action
python3 "$SCRIPT" list --engagement "$ENGAGEMENT_ID"

# one submission with its activity history
python3 "$SCRIPT" show "$SUBMISSION_ID"
python3 "$SCRIPT" show "$SUBMISSION_ID" --json

# full local snapshot for duplicate checks and dashboards
python3 "$SCRIPT" export --out 06_state/submissions.jsonl --details
# writes 06_state/submissions.jsonl and 06_state/submissions.summary.json
# summary counts by state and severity

# verify a filed bundle against the platform
python3 "$SCRIPT" check "$BUNDLE"
python3 "$SCRIPT" check "$SUBMISSION_ID" --json

# append one observation row, never a state transition
python3 "$SCRIPT" snapshot "$SUBMISSION_ID"

# map platform state to a lifecycle verdict (prints only)
python3 "$SCRIPT" verdict "$SUBMISSION_ID"
```

## State to verdict map

| Platform state | Lifecycle verdict |
|---|---|
| `resolved`, `accepted` | `accepted` |
| `duplicate` | `duplicate` |
| `informational`, `not_applicable` | `na` |
| `won't_fix`, `closed` | `closed` |
| `new`, `triaged`, `unresolved` | no verdict yet |

A platform state is not a verdict until the operator confirms it. `snapshot`
records an observation. `report_lifecycle.py decided` is the only state change,
and only after the operator says so.

## Use in the campaign

- **Duplicate check before writing:** `list --json` or `export --details`, then
  compare by root cause, endpoint, state transition and VRT, not by title.
- **Filing record:** `report_lifecycle.py filed --ref <id>` stores the ref in
  `LIFECYCLE.json`; `check <bundle>` proves the platform agrees.
- **Verdict sync:** `check` or `verdict` reads the platform; the operator passes
  the decision to `report_lifecycle.py decided`.
- **Dashboard:** `export --details` is the one file that carries every submission
  and its activity history.

## Failure handling

- `401` means the token is wrong or belongs to the other platform. Do not retry.
- `403` means the token lacks the scope or the resource is not yours.
- `429` means the rate limit; back off and resume from the last offset.
- A network error is not an empty list. Record it and retry later; never write an
  empty snapshot over a real one.

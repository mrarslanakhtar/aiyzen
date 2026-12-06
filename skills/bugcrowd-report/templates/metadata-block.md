# Metadata Block

Paste directly under the title, after a `---` rule. Keep it to six lines.

```markdown
---
* **Target:** `https://app.example.com` (WEB_APPLICATION, in scope)
* **VRT:** `Broken Authentication and Session Management > Password Reset` (default P2)
* **Severity:** **P2, CVSS 3.1 `AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N` = 9.1**
* **Asset:** `app.example.com` (account recovery flow)
* **Version:** build `2026.12.01`, verified 2026-12-04. Evidence level 4.
* **Verified:** 2026-12-03, 2026-12-04.
---
```

## Rules per line

| Line | Rule |
|---|---|
| Target | Exact in-scope target; no product name |
| VRT | Category and subcategory; default priority in parentheses |
| Severity | P-level + CVSS vector + score; note override |
| Asset | The specific workflow or component |
| Version | Build, commit, app version, or deployment date; evidence level |
| Verified | First and last verification dates |

## Do not include

- Finding IDs (`F001`, `H-12`).
- Ticket numbers or prior-report IDs.
- Author names or Slack threads.
- More than one score without a label.
- A P-level without a VRT category.

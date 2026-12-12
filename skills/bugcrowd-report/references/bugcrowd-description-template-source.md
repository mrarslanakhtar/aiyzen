# Bugcrowd description template: provenance

This template was authored by the operator, not generated.

| Item | Value |
|---|---|
| Original working copy | `/home/arslan/planethoster/01_reports/bugcrowd-description-template.md` |
| Authored | 2026-12-12 |
| Canonical repo copy | `templates/bugcrowd-description.md` |
| Reference copy | `references/bugcrowd-description-template-original.md` |
| SHA256 | `5fefff698d29520248c7f42e84e9c0d9676d7be8656d0cab84c6843f8b564a80` |
| Status | operator-approved canonical template |

Rules:

1. `templates/bugcrowd-description.md` is the file the skill fills.
2. `references/bugcrowd-description-template-original.md` is the operator's original, kept byte-identical for reference.
3. If the template changes, edit the canonical copy and re-copy the reference in the same change. `tests/test_bugcrowd_description_template.py` fails when the two diverge.
4. The original `planethoster/01_reports` path is the operator's working area; the repo copy is what every harness loads.

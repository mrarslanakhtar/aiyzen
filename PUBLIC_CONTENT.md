# Public content policy

This repository is public. Every file must be safe to read without the engagement context that produced it.

## Rules

1. **No client or private program names.** Native skills use `target`, `<target>`, `example`, or an anonymized case label. Imported skills may keep public upstream report references and public company names because the upstream source is public and attributed.
2. **No report identifiers from a private corpus.** Native skills use `case A`, `case B`, not a private report id or URL.
3. **No personal data.** No employee names, personal emails, phone numbers, addresses, account ids, or customer records. Use placeholders.
4. **No passwords, keys or tokens.** A literal credential is replaced with `<lab-password>`, `<token>`, or an environment variable. Only public example keys such as `AKIAIOSFODNN7EXAMPLE` are allowed.
5. **No local absolute paths.** Use `$HOME`, `~/`, or package-relative paths. `/home/author` is allowed only as a documentation example.
6. **No private infrastructure.** Internal hostnames, partner names, ticket ids, and screen data are generalized.
7. **Evidence stays out of the repository.** Customer data, HARs, screenshots and raw logs live in `~/recon/<target>/`, which is gitignored.
8. **Imported references are public.** `docs/imported-skills.md`, frontmatter `upstream`, `NOTICE-CLAUDE-BUGHUNTER` and `NOTICE-REPORT-TEMPLATES` record provenance. Public HackerOne and Bugcrowd report links in imported skills are intentional.

## Placeholders

| Type | Use |
|---|---|
| Domain | `example.com`, `target.tld`, `acme.com` |
| Email | `user@example.com`, `attacker@evil.com` |
| Token | `<token>`, `$TOKEN`, `YOUR_TOKEN` |
| Password | `<lab-password>` or an environment variable |
| Key | `AKIAIOSFODNN7EXAMPLE` only |
| Person | `Alice`, `Bob`, `Case A` |
| Path | `$HOME`, `~/recon/<target>/` |

## Check before every push

```bash
python3 scripts/check_public.py
```

The checker scans tracked text files for private corpus strings, local paths, native-skill program names and report links, literal passwords, key shapes and unexpected email domains. CI runs it after the skill validator.

## Review questions

1. Could a reader identify the client from this file?
2. Is every email, name, number and token a placeholder?
3. Does a native skill cite a private report or program?
4. Is a credential written as a value instead of a variable?
5. Is a local path tied to one machine?
6. Does an imported public reference have provenance?

If any answer is uncomfortable, anonymize before pushing.

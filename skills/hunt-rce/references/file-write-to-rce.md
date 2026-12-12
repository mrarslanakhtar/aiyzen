# File write to RCE: the full playbook

This reference expands the `hunt-rce` skill. It is the deep version of the file-write expansion. It contains no target identifiers, hostnames, report text or customer data.

## 1. Corpus sweep ledger

A file-write lead can hide in any layer. Sweep in this order and record a count per source, so a zero is visible.

| Order | Source | Artifact | What it contributes |
|---|---|---|---|
| 1 | scope | `state/scope.json` | which roots may be swept |
| 2 | OSINT relations | `osint/relations.jsonl` | aliases, parent, subsidiaries, acquisitions |
| 3 | asset harvest | `hosts.txt`, `state/known.txt` | every host |
| 4 | URL and JS harvest | `urls/clean.txt`, `urls/js.txt`, `mine/urls.txt` | live routes and parameters |
| 5 | historical sweep | `state/historical/leads.jsonl`, `historical/artex/urls.clean.txt`, `historical/legacy.tsv` | archived routes the live site forgot |
| 6 | file-write collector | `state/rce/leads.jsonl` from `scripts/rce_leads.py` | every path, filename, extension, upload, export, log and template candidate |
| 7 | Obsidian hub | `Targets/<target>/Findings`, `Leads`, `Chains`, `Evidence`, `Research` | durable leads, prior writes, dead ends |
| 8 | source and JS | route tables, path builders, bundles | where the path is assembled |
| 9 | errors | stack traces, deploy paths, framework roots | the filesystem to aim at |
| 10 | cloud and CI | writable buckets, artifacts, pipeline config | the write reaches a runner or host |

Coverage equation per related root:

```text
write candidates = uploads + exports + log paths + template writes + config writes + archives
```

A root with one source is not swept. Record the source, the date and the count in `historical/sources.tsv` or the recon ledger.

## 2. Candidate taxonomy

| Kind | Signal | First question |
|---|---|---|
| direct upload | multipart, avatar, attachment, import | where is it stored, and who serves or parses it? |
| filename field | `filename=`, `name=`, `file=` | is the name used on disk or only in a header? |
| path field | `path=`, `dir=`, `folder=`, `logfile=` | where does it resolve after normalization? |
| log path | application-built log file | is the log inside the webroot, a cron dir or a parser? |
| export/report | PDF, XLSX, CSV, JSON, snapshot, backup | who builds it, and can the destination escape? |
| template/cache | `.twig`, `.blade`, compiled cache, view cache | does the write become an include? |
| archive | ZIP, TAR, 7z, symlink entry | does extraction write outside the target? |
| config | `.htaccess`, `.user.ini`, `.env`, YAML, INI | does a service load it as code? |
| session/temp | session file, upload temp, queue payload | who includes or unserializes it? |
| CI artifact | workflow, Jenkinsfile, Git hook, build output | does the next build execute it? |

**Any extension counts.** `.txt`, `.log`, `.json`, `.pdf`, `.jpg`, `.php`, `.jsp`, `.aspx`, `.sh`, `.py`, no extension. The consumer decides the impact.

## 3. Prove the primitive first

Before a bypass, prove the write:

1. The request that creates the file.
2. The response that says it succeeded.
3. The read-back or server-side observation.
4. A benign control file with a different name.
5. The same request repeated with a new unique name, to prove repeatability.

Record: endpoint, method, field, value, status, size, path, timestamp, identity. If the write is blind, use a read-back channel or a timing side channel.

## 4. Consumer discovery

| Written path | Consumer | Test |
|---|---|---|
| webroot | web server | request the exact URL, read the marker |
| `.user.ini` / `.htaccess` | PHP/FPM | request a PHP file and observe the prepend or config |
| cron / systemd / scheduler | runs on a timer | wait for the run, or trigger the same job |
| `authorized_keys` | SSH | log in with the owned key |
| template cache | template engine | render the page, look for the marker |
| log file | LFI or log parser | include the log, execute the marker |
| session/upload temp | include or unserialize | request the include path |
| queue worker | job or deserialization | enqueue and observe the worker |
| CI config / hook | pipeline runner | next build executes the marker |
| backup/export | another user or archive reader | download the artifact and read the marker |
| database import | `COPY ... PROGRAM`, `xp_cmdshell` | command output in the table or response |
| document renderer | PDF/Office/image parser | marker in output or OOB callback |

A write with no known consumer is a lead, not a finding. Name the consumer before claiming execution.

## 5. Extension and truncation matrix

| Control | Bypass family | Notes |
|---|---|---|
| forced `.txt` / `.jpg` / `.pdf` | newline, CR, NUL, `%00`, `;`, `?`, `#` | the path may truncate at the control character |
| trailing suffix | double extension, case, trailing dot/space, `::$DATA` | server-specific |
| path concatenation | `../`, absolute path, UNC, alternate separator | normalise the same way the server does |
| name sanitized | double encode, mixed encode, Unicode normalization, overlong UTF-8 | the validator and the filesystem may disagree |
| path-info | `/file.php/anything`, `/file.php%2f` | Apache/PHP path-info and MultiViews |
| archive | zip-slip, tar symlink, nested archive, oversized member | extraction path is the real write |
| race | parallel create, symlink swap, TOCTOU | one request writes, another swaps |
| length limit | short shell, command channel in a query string, file read primitives | the limit may bound the marker, not the channel |
| content filter | echo another field, filename, metadata, template variable | the body is attacker-controlled |
| filename header | CRLF in `Content-Disposition`, `Location` | response splitting or header injection |

Test one axis at a time and record the exact value that worked, not just "bypass".

## 6. Content control

If a request field is printed into the file, the body is code. Test:

- PHP/JSP/ASPX shell with a marker and a single command.
- Template syntax that renders server-side.
- Shell script, cron line, SSH key, `authorized_keys`.
- YAML/INI/JSON config that a service loads.
- HTML/SVG that executes in a browser (stored XSS) when the same origin serves it.
- CSV formula injection in an exported spreadsheet.
- Polyglot file that is both a valid image and a valid script.

Minimum proof: a unique marker in the file, the same marker in the execution output or read-back, and a negative control with a benign value.

## 6b. Content-addressed storage paths

A write into content-addressed storage is not a dead end. The stored path is often derived, not random:

```
path = <h40[:3]>/<h40>-<authorUuid>.<ext>
h40  = SHA1(checksumString + "-" + authorUuid)
```

The attacker can obtain the content token by writing the same bytes to their own account and reading their own checksum. That turns the path from a secret into a computed value. The universal edge is a surface that leaks the foreign checksum or content; see `hunt-idor/references/object-reference-idor.md` for the full write-time reference test, the checksum-leak matrix and the proof bar.

## 7. Modern and out-of-the-box chains

### PHP

- `php://filter` chain to generate a payload from a controlled file.
- `phar://` deserialization when a file operation touches a phar.
- `.user.ini` with `auto_prepend_file`, `.htaccess` with `php_value`.
- Composer autoload, Laravel/Symfony log and cache paths, Twig/Blade compiled cache.
- Session files, upload temp, `expect://`, `zip://`, `data://`.
- ImageMagick/Ghostscript delegate through an uploaded image.

### Java

- JSP write into a deployed webapp or a writable classpath.
- Tomcat manager, Spring Boot actuator, log4j lookup, EL injection.
- Deserialization gadget, template injection, CI artifact.
- Writable `WEB-INF`, `classes`, `lib`, exploded WAR.

### .NET

- ViewState with a recovered machineKey.
- `web.config`, IIS virtual directory, compilation temp.
- BinaryFormatter/deserialization, writable `bin`.

### Node

- EJS/Pug/Handlebars template cache.
- Next.js cache and server action.
- `node_modules` write, `package.json`, CI config.
- Prototype pollution to `child_process`.

### Python

- Pickle, Jinja2 cache, `.pth` file, `sitecustomize.py`, uploaded wheel.
- Celery task, writable virtualenv, notebook config.

### Ruby

- ERB cache, Rails cache, `Marshal.load`, Git hook, writable Gem path.

### Document and media renderers

- ImageMagick, Ghostscript, ffmpeg, LibreOffice, Pandoc, wkhtmltopdf, headless Chrome.
- PDF, SVG, DOCX, XLSX, MHT parsers.
- Office macros, XLSX formulas, SVG scripts.

### CI/CD and cloud

- Writable workflow, Jenkinsfile, Git hook, build artifact.
- Container image, serverless handler, cloud function.
- Writable bucket consumed by a runner, deployment config.

### Supply chain

- Dependency confusion, typosquat, writable registry, lockfile, build cache.

## 8. Recursive loop

| Stage | Work | Exit |
|---|---|---|
| W1 inventory | merge corpus, historical, vault and upload leads | `state/rce/leads.jsonl` |
| W2 primitive | prove write, path, content and target directory | write observed |
| W3 consumer | name every reader, server, compiler or runner | one primary consumer |
| W4 control | take extension, path and content, one axis at a time | controlled file lands |
| W5 execute/read | request, include, compile, parse or run | code, file read or privileged parse |
| W6 escalate | secrets, DB, internal service, tenant, persistence | next asset reached |
| W7 repeat | new name, path, consumer, encoding | second artifact |
| W8 prove | request/response, control, marker, expected output | evidence package |

**One attempt is not a test.** A negative kills one premise. Change one axis and retry: extension, separator, truncation char, encoding, case, trailing char, path depth, symlink, archive, content wrapper, consumer, timing. Two different-premise negatives before the lead is parked.

## 9. Evidence and gates

- One write request, one read-back or execution response, one benign control.
- Unique marker in the file and in the execution output.
- Negative control: a benign file or a missing path returns the opposite result.
- Consumer named explicitly; "might execute" is not a result.
- One record plus a count, never bulk exfiltration.
- Stop at the read line; no destructive writes outside owned objects.
- If a gate is required, name the exact unlock: Windows host, internal vantage, operator approval, victim credential.

## 10. False positives and anti-patterns

- A 200 from an upload endpoint is not execution.
- A `.php` filename is not code execution if the server serves it as text or renames it.
- A write into a temp directory is not a finding until a consumer is named.
- A log file is not code execution unless a parser includes or executes it.
- A forced extension is not a ceiling; test truncation and consumer behavior.
- A single failed payload does not close the class; it closes one premise.

## 11. Scope

This playbook is a general technique reference. It contains no engagement data, target identifiers, hostnames or report text.

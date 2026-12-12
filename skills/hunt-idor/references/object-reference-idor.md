# Object reference IDOR and derived storage paths

A write endpoint can authorize the container and still trust the object reference inside the body. The result is a cross-tenant read even when every direct read is 403. This reference covers the reference-IDOR shape, the content-addressed path variant, and the checksum oracle that removes the path from the secret set.

## 1. The reference-IDOR shape

Direct object reads are usually protected. The gap appears when a create or update DTO accepts a reference to an object the caller does not own.

Test matrix, with two tenants or boards owned by different accounts:

| Step | Caller | Object | Expected |
|---|---|---|---|
| 1 | B (owner) | creates object X | 201, `{id, path}` |
| 2 | A (non-member of B) | `GET B/{X}` | 403 or 404 |
| 3 | A | creates its own container Y | 201 |
| 4 | A | create in Y with B's `X.id` and `X.path` | 200 |
| 5 | A | `GET A/{X.id}/download` | 200 with B's bytes is the finding |

Controls: A→B container must be 403, anonymous 401, wrong path or id-only must create no object. A 200 is not proof until the download returns the foreign bytes and the sha256 matches.

The missing control is an ownership check on every referenced object at write time, not only on the container in the URL. Test create, update, copy, move, duplicate, batch, import, template and snapshot DTOs.

## 2. When the path is a secret

If the write accepts only the exact `(id, path)` pair, the finding is conditional on obtaining the path. Do not stop at "the path is opaque". Resolve the path construction first.

## 3. When the path is derived (content-addressed storage)

Many products build the storage path from a checksum. A common shape, verified in the field:

```
checksumString = contentToken + "-" + sizeHex + "-" + adler32(mime)
h40            = SHA1( checksumString + "-" + authorUuid )
path           = h40[0:3] + "/" + h40 + "-" + authorUuid + "." + ext
```

| Field | What it is | Who can get it |
|---|---|---|
| `contentToken` | global content fingerprint, stable across accounts and declared file types | upload the same bytes to your own account and read your own `checksum` |
| `sizeHex` | file size in lowercase hex | compute from the bytes |
| `adler32(mime)` | Adler-32 of the MIME string, zero padded | compute from the MIME |
| `authorUuid` | uploader UUID, also the path suffix | user/participant metadata, notifications, activity, mentions |
| `ext` | filename extension or MIME default | from the name |

The oracle is universal: own account, own board, upload the same bytes, read `file.checksum`, compute the foreign path. The victim path is never needed. This is a known-plaintext reduction, not an unconditional read: the attacker still needs the exact bytes.

`fileId` is usually a per-upload UUID and is **not** an input to the path. Do not spend time brute-forcing a path from the id; test content + author instead.

## 4. The checksum leak is the universal edge

Once the path is derived, the only remaining secret is `checksum` or the exact content. A single surface that returns `checksum` (or the content) for a foreign object makes the read universal.

Hunt these surfaces, read-only, owned objects only:

- **Co-occurrence:** board/tenant state, the object DTO, preview and media metadata, export and report rows.
- **Search:** a `file` type or a serializer that includes checksum. Echoed query strings are not data.
- **Building blocks:** page/report builders that load file metadata but render separately.
- **Download metadata:** `ETag`, `Content-MD5`, `x-goog-hash`, `x-amz-meta-*`, thumbnail headers. A thumbnail ETag is usually the thumbnail's own hash, not the source path.
- **Capability URLs:** invitations, shares, snapshots, embed tokens. They often return `{type, title, author.uuid}` and no checksum.
- **Notifications, activity, audit, webhooks, email:** author UUID usually leaks here; checksum rarely does.
- **Copy, duplicate, move, template:** a 403 on the foreign object is the expected control.
- **Preprod or alpha bundles:** a metadata serializer that includes checksum is a high-value find.

Record two different-premise negatives per surface before closing it. A 403 on the state endpoint does not close the notification, export or builder surfaces.

## 5. Proof bar

- Two owned identities separated by tenant or board.
- Owner creates the object; attacker is a non-member.
- Attacker obtains or derives the reference without seeing the victim path.
- The write returns 200 and the download returns the original bytes.
- Exact sha256 match, 3/3 fresh objects if possible.
- Controls: attacker→victim container 403, anonymous 401, wrong reference creates no object.
- A blind connect, a metadata oracle or a partial object is not a finding.

## 6. Defensive controls

- Authorize the referenced object at write time, not only the container in the URL.
- Reject a reference whose owner does not match the caller's tenant.
- Never accept a client-supplied storage path; build it server-side from the stored object.
- Do not return `checksum` or content tokens to a caller who cannot read the object.
- Keep metadata serializers, builders, exports and notifications on the same authorization check as the object read.

## 7. What this changes in a report

A conditional reference IDOR becomes much stronger when the path is derived: the report can state that the storage path is not a secret and name the exact oracle. It becomes unconditional only when a checksum or content leak is also proven. Keep the two claims separate, and put the missing edge in the impact ceiling, not in the headline.

#!/usr/bin/env python3
"""Harvest cloud storage candidates from the campaign's own corpus.

S3, GCS, Azure Blob, DigitalOcean Spaces, R2 and B2 names appear in JS bundles,
HTML, DNS records, archives and the vault long before anyone opens a bucket. This
script collects them offline, groups them by provider, and keeps the source file
so every candidate is traceable. It does not make a request.

    python3 cloud_candidates.py --dir <target_dir> [--vault <vault>]
"""
import argparse
import collections
import json
import os
import re
import sys

PATTERNS = [
    ("aws_s3_url", re.compile(r"https?://([a-z0-9][a-z0-9._-]{1,62}\.s3[.-][a-z0-9-]*\.amazonaws\.com)", re.I)),
    ("aws_s3_path", re.compile(r"https?://s3[.-][a-z0-9-]*\.amazonaws\.com/([a-z0-9][a-z0-9._-]{1,62})", re.I)),
    ("aws_s3_scheme", re.compile(r"s3://([a-z0-9][a-z0-9._-]{1,62})", re.I)),
    ("aws_s3_vhost", re.compile(r"https?://([a-z0-9][a-z0-9.-]{1,62})\.s3\.amazonaws\.com", re.I)),
    ("gcs_path", re.compile(r"https?://storage\.googleapis\.com/([a-z0-9][a-z0-9._-]{1,62})", re.I)),
    ("gcs_vhost", re.compile(r"https?://([a-z0-9][a-z0-9._-]{1,62})\.storage\.googleapis\.com", re.I)),
    ("azure_blob", re.compile(r"https?://([a-z0-9]{3,24})\.blob\.core\.windows\.net", re.I)),
    ("do_spaces", re.compile(r"https?://([a-z0-9][a-z0-9-]{1,62})\.digitaloceanspaces\.com", re.I)),
    ("cf_r2", re.compile(r"https?://([a-z0-9-]{1,62})\.r2\.cloudflarestorage\.com", re.I)),
    ("cf_r2_pub", re.compile(r"https?://(pub-[a-z0-9]{6,32})\.r2\.dev", re.I)),
    ("b2", re.compile(r"https?://f[0-9]{3}\.backblazeb2\.com/file/([a-z0-9][a-z0-9-]{1,62})", re.I)),
    ("cloudfront", re.compile(r"https?://([a-z0-9]{10,20})\.cloudfront\.net", re.I)),
    ("bucket_key", re.compile(r"[\"'](?:bucket|Bucket|bucketName|bucket_name|BUCKET)[\"']\s*[:=]\s*[\"']([a-z0-9][a-z0-9._-]{2,62})[\"']")),
]
SUFFIX = (".js", ".json", ".html", ".htm", ".txt", ".md", ".xml", ".ts", ".map", ".yaml", ".yml")


def walk(root, max_files=6000):
    n = 0
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if not d.startswith(".") and d not in ("node_modules", "__pycache__", "cmd-output")]
        for f in fn:
            if f.endswith(SUFFIX):
                n += 1
                if n > max_files:
                    return
                yield os.path.join(dp, f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--vault", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    d = os.path.abspath(a.dir)
    if not os.path.isdir(d):
        print(f"no such dir: {d}", file=sys.stderr)
        return 2
    roots = [d]
    if a.vault and os.path.isdir(a.vault):
        roots.append(os.path.abspath(a.vault))

    found = collections.OrderedDict()
    files = 0
    for root in roots:
        for f in walk(root):
            files += 1
            try:
                text = open(f, encoding="utf-8", errors="replace").read(400_000)
            except OSError:
                continue
            for provider, pat in PATTERNS:
                for m in pat.finditer(text):
                    name = m.group(1).strip(".").lower()
                    if not name or name in ("s3", "www", "static"):
                        continue
                    key = (provider.split("_")[0], name)
                    row = found.setdefault(key, {"provider": provider.split("_")[0],
                                                 "name": name, "urls": set(), "sources": set()})
                    row["urls"].add(m.group(0)[:300])
                    row["sources"].add(os.path.relpath(f, d))

    rows = []
    for (_, name), v in sorted(found.items()):
        rows.append({"provider": v["provider"], "name": name,
                     "urls": sorted(v["urls"])[:5], "sources": sorted(v["sources"])[:5],
                     "source_count": len(v["sources"])})

    outdir = os.path.join(d, "state", "cloud")
    os.makedirs(outdir, exist_ok=True)
    js = a.out or os.path.join(outdir, "candidates.json")
    with open(js, "w", encoding="utf-8") as fh:
        json.dump({"target": os.path.basename(d.rstrip("/")), "files_scanned": files,
                   "candidates": rows}, fh, indent=2)

    by = collections.Counter(r["provider"] for r in rows)
    md = [f"# Cloud storage candidates: {os.path.basename(d.rstrip('/'))}", "",
          f"Scanned {files} files. Machine copy: `state/cloud/candidates.json`.", "",
          "These are **names**, not findings. Each one still needs a request: anonymous list,",
          "object read, write, ACL, and a classification of what is inside.", "",
          "| Provider | Candidates |", "|---|---|"]
    for p, c in by.most_common():
        md.append(f"| {p} | {c} |")
    md += ["", "| Provider | Name | Sources |", "|---|---|---|"]
    for r in rows[:200]:
        md.append(f"| {r['provider']} | `{r['name']}` | {r['source_count']} |")
    md += ["", "## Test ladder per candidate", "",
           "1. anonymous ListBucket (`GET /?list-type=2` or `GET /?prefix=`)",
           "2. anonymous GetObject on one known key",
           "3. PutObject / PutObjectAcl with a unique tag, then delete it if allowed",
           "4. policy probe: `GET /?policy` for a public statement",
           "5. classify content: customer data, credentials, or public-by-design",
           "6. if write works, test content injection into the canonical host that serves it",
           "", "Route a confirmed read to `total-kill` (data asset), a write to `chain-hunt`",
           "(content injection), and credentials to `cloud-iam-deep` then `cloud-pentest`."]
    open(os.path.join(outdir, "candidates.md"), "w", encoding="utf-8").write("\n".join(md) + "\n")

    print(f"candidates: {len(rows)} files={files} -> {js}")
    for p, c in by.most_common():
        print(f"  {p}: {c}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

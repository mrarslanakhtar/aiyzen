#!/usr/bin/env python3
"""spec_history_diff.py - multi-version API spec diff (backlog C18).

Compare archived spec snapshots with the current spec we hold: an operation that
existed in an old OpenAPI/GraphQL document and is gone from the new one is a
removed-but-maybe-live candidate.

    python3 spec_history_diff.py --campaign ~/work/example-campaign [--max-snaps 3]

Targets (only when the current spec exists):
  uts.example.net           /openapi.json   openapi  state/specs/openapi_uts.example.net.json
  lb.example.app        /graphql       graphql  state/specs/graphql_lb.example.app.full.json
  intranetbackend.example.net /graphql     graphql  state/specs/graphql_intranetbackend.example.net.full.json

Output:
  state/spec_history.tsv        host, kind, snapshot_ts, state(removed|added), op
  state/spec_removed_ops.txt    operations only the archive has
Doctrine: 1 request/second, bounded snapshots, disk first.
"""
import argparse
import json
import os
import subprocess
import time
import urllib.parse

CAMP = os.environ.get("AIYZEN_CAMPAIGN", os.path.expanduser("~/work/example-campaign"))
UA = "Mozilla/5.0 aiyzen-spec-history"
TARGETS = [
    ("uts.example.net", "https://uts.example.net/openapi.json", "openapi", "openapi_uts.example.net.json"),
    ("lb.example.app", "https://lb.example.app/graphql", "graphql", "graphql_lb.example.app.full.json"),
    ("intranetbackend.example.net", "https://intranetbackend.example.net/graphql", "graphql",
     "graphql_intranetbackend.example.net.full.json"),
]


def curl(url, timeout=25, data=None, ctype=None):
    cmd = ["curl", "-sS", "-m", str(timeout), "-A", UA]
    if data is not None:
        cmd += ["-X", "POST", "-d", data]
        if ctype:
            cmd += ["-H", f"Content-Type: {ctype}"]
    cmd.append(url)
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def curl_code(url, timeout=25):
    r = subprocess.run(["curl", "-sS", "-m", str(timeout), "-A", UA, "-w", "\n%{http_code}", url],
                       capture_output=True, text=True)
    if r.returncode != 0:
        return "", "000"
    body, _, code = r.stdout.rpartition("\n")
    return body, code.strip()


def ops(kind, blob):
    out = set()
    try:
        d = json.loads(blob)
    except ValueError:
        return out
    if kind == "openapi":
        for path, item in (d.get("paths") or {}).items():
            if isinstance(item, dict):
                for meth in item:
                    if meth.lower() in ("get", "post", "put", "patch", "delete", "head", "options", "trace"):
                        out.add(f"{meth.upper()} {path}")
    else:  # graphql introspection
        schema = ((d.get("data") or {}).get("__schema") if isinstance(d, dict) else None) or {}
        for t in schema.get("types") or []:
            name = t.get("name") or ""
            if name.startswith("__"):
                continue
            for f in t.get("fields") or []:
                out.add(f"{name}.{f.get('name')}")
            for f in t.get("inputFields") or []:
                out.add(f"{name}.input.{f.get('name')}")
    return out


def cdx(url):
    """None = the archive is unavailable (never reported as 'no snapshots')."""
    q = ("https://web.archive.org/cdx/search/cdx?url=" + urllib.parse.quote(url) +
         "&output=json&collapse=digest&fl=timestamp,original,statuscode&limit=60")
    for attempt, wait in enumerate((0, 30)):
        if wait:
            time.sleep(wait)
        raw, code = curl_code(q, 45)
        if code == "200":
            if not raw.strip():
                return []  # real zero: the archive answered with an empty body
            try:
                rows = json.loads(raw)
            except ValueError:
                continue
            return [r for r in rows[1:] if len(r) >= 3 and r[2] in ("200",)]
        if code == "000" or "Temporarily Offline" in raw:
            continue
        return []
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--campaign", default=CAMP)
    ap.add_argument("--max-snaps", type=int, default=3)
    a = ap.parse_args()
    camp = os.path.abspath(os.path.expanduser(a.campaign))
    rows, removed_all = [], set()
    # a control: if the archive cannot answer for a known-archived URL, every
    # empty answer below is unreliable and must be recorded as unavailable
    ctl = cdx("http://example.com/robots.txt")
    time.sleep(1)
    archive_down = ctl is None
    if archive_down:
        print("ARCHIVE unavailable (control failed): every result is recorded as source_unavailable")
    for host, url, kind, cur_file in TARGETS:
        cur_path = os.path.join(camp, "state", "specs", cur_file)
        if not os.path.isfile(cur_path):
            print(f"{host}: no current spec ({cur_file}), skipped")
            continue
        cur = ops(kind, open(cur_path, errors="replace").read())
        snaps = cdx(url) if not archive_down else None
        time.sleep(1)
        if snaps is None:
            print(f"{host}: ARCHIVE UNAVAILABLE - recorded, not a negative")
            rows.append((host, kind, "unavailable", "source_unavailable", url))
            continue
        if not snaps:
            print(f"{host}: no archived snapshots (real zero)")
            rows.append((host, kind, "none", "no_snapshots", url))
            continue
        picks = snaps if len(snaps) <= a.max_snaps else [snaps[0], snaps[len(snaps) // 2], snaps[-1]][: a.max_snaps]
        for ts, orig, _sc in picks:
            body = curl(f"https://web.archive.org/web/{ts}id_/{orig}")
            time.sleep(1)
            if kind == "graphql" and not body.strip():
                # introspection is a POST: ask the archived endpoint is not possible;
                # record the snapshot as unreadable rather than inventing data
                rows.append((host, kind, ts, "unreadable", "(GET returned no schema)"))
                continue
            old = ops(kind, body)
            if not old:
                rows.append((host, kind, ts, "unreadable", "(no parsable operations)"))
                continue
            for op in sorted(old - cur):
                rows.append((host, kind, ts, "removed", op))
                removed_all.add(op)
            for op in sorted(cur - old):
                rows.append((host, kind, ts, "added", op))
            print(f"{host} @ {ts}: archived ops {len(old)}, removed {len(old - cur)}, added {len(cur - old)}")
    st = os.path.join(camp, "state")
    os.makedirs(st, exist_ok=True)
    with open(os.path.join(st, "spec_history.tsv"), "w") as fh:
        fh.write("host\tkind\tsnapshot_ts\tstate\top\n")
        for r in rows:
            fh.write("\t".join(r) + "\n")
    open(os.path.join(st, "spec_removed_ops.txt"), "w").write("\n".join(sorted(removed_all)) + ("\n" if removed_all else ""))
    print(f"{len(rows)} history row(s), {len(removed_all)} unique removed operation(s)")


if __name__ == "__main__":
    main()

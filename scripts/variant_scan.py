#!/usr/bin/env python3
"""variant_scan.py - find source->sink candidates so one bug becomes many.

Variant analysis (Big Sleep / Vulnhuntr): once a bug is confirmed, the same shape
usually exists elsewhere. This is a fast, heuristic source->sink scan; the
hunt-variant skill then has the model trace and confirm each candidate.

Sources: request args/body/json/form/query, Flask/Django/Express/Koa request,
PHP $_GET/$_POST/$_REQUEST, Go r.URL.Query/FormValue, Java request.getParameter.
Sinks: eval, exec, subprocess/os.system/popen, render_template/template strings,
SQL execute/query/raw, file open/sendFile/readFile, innerHTML/dangerouslySetInnerHTML.

Writes state/variants.tsv and prints candidates.

Usage:
  python3 scripts/variant_scan.py --target acme --root <repo-or-dir> [--lang py|js|go|php|java]
  python3 scripts/variant_scan.py --target acme --root .   # auto language
"""
import argparse
import json
import os
import re
import sys

SOURCES = [
    r"request\.(args|form|json|values|get|data|files|query|params|body)",
    r"\$_(GET|POST|REQUEST|COOKIE)",
    r"r\.(URL\.Query|FormValue|PostFormValue)",
    r"req\.(query|body|params|headers)",
    r"getParameter\(",
    r"@RequestParam", r"@PathVariable", r"@RequestBody",
]
SINKS = {
    "code_exec": [r"\beval\(", r"\bexec\(", r"subprocess\.", r"os\.system\(", r"os\.popen\(",
                  r"child_process", r"\bspawn\(", r"\bFunction\("],
    "template": [r"render_template\(", r"render_template_string\(", r"\.render\(", r"new Function\(", r"res\.render\("],
    "sql": [r"\.execute\(", r"\.query\(", r"\.raw\(", r"cursor\.execute", r"createQuery\(", r"sequelize\.query"],
    "file": [r"open\(", r"readFile\(", r"sendFile\(", r"send_file\(", r"readFileSync\(", r"FileInputStream"],
    "dom": [r"innerHTML", r"dangerouslySetInnerHTML", r"document\.write\(", r"insertAdjacentHTML"],
    "ssrf": [r"requests\.(get|post)\(", r"urllib", r"http\.Get\(", r"fetch\(", r"axios\("],
}
LANG_EXT = {"py": [".py"], "js": [".js", ".ts", ".jsx", ".tsx", ".mjs"],
            "go": [".go"], "php": [".php"], "java": [".java"]}


def iter_files(root, exts):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in (".git", "node_modules", "venv", ".venv", "dist", "build", "__pycache__")]
        for fn in filenames:
            if any(fn.endswith(e) for e in exts):
                yield os.path.join(dirpath, fn)


def scan(root, exts, window=40):
    src_re = re.compile("|".join(SOURCES))
    sink_res = [(kind, re.compile("|".join(pats))) for kind, pats in SINKS.items()]
    out = []
    for path in iter_files(root, exts):
        try:
            lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
        except OSError:
            continue
        for i, line in enumerate(lines):
            for kind, rx in sink_res:
                if rx.search(line):
                    # look backwards for a source inside the window (same function-ish)
                    lo = max(0, i - window)
                    src_hit = None
                    for j in range(lo, i + 1):
                        if src_re.search(lines[j]):
                            src_hit = (j, lines[j].strip()[:120])
                    if src_hit:
                        out.append({"file": path, "line": i + 1, "kind": kind,
                                    "sink": line.strip()[:120], "source_line": src_hit[0] + 1,
                                    "source": src_hit[1],
                                    "confidence": "medium" if i - src_hit[0] <= 10 else "low"})
    return out


def main():
    ap = argparse.ArgumentParser(description="source->sink variant scan")
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default="~/recon")
    ap.add_argument("--root", required=True, help="repo or directory to scan")
    ap.add_argument("--lang")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    d = os.path.join(os.path.expanduser(args.base), args.target)
    root = os.path.expanduser(args.root)
    if not os.path.isdir(root):
        print(f"root not found: {root}", file=sys.stderr)
        return 3
    exts = [".py", ".js", ".ts", ".jsx", ".tsx", ".go", ".php", ".java"]
    if args.lang and args.lang in LANG_EXT:
        exts = LANG_EXT[args.lang]
    rows = scan(root, exts)
    os.makedirs(os.path.join(d, "state"), exist_ok=True)
    path = os.path.join(d, "state", "variants.tsv")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("file\tline\tkind\tconfidence\tsink\tsource\n")
        for r in rows:
            fh.write(f"{r['file']}\t{r['line']}\t{r['kind']}\t{r['confidence']}\t{r['sink']}\t{r['source']}\n")
    if args.json:
        print(json.dumps({"count": len(rows), "path": path, "variants": rows[:100]}, indent=2, sort_keys=True))
    else:
        print(f"scanned {root}: {len(rows)} source->sink candidate(s) -> {path}")
        for r in rows[:30]:
            print(f"  [{r['kind']}/{r['confidence']}] {r['file']}:{r['line']}  {r['sink']}")
        if rows:
            print("\nTrace each candidate with hunt-variant: confirm input->sink reachability, then hand confirmed ones to the matching hunt-* skill.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
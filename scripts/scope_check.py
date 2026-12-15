#!/usr/bin/env python3
"""scope_check.py - deterministic scope and policy gate for AIYZEN campaigns.

Default deny. Deny wins. Supports Markdown scope files, JSON and a small YAML subset.

Usage:
  python3 scripts/scope_check.py init --input scope.md --name acme --out engagement.json
  python3 scripts/scope_check.py check https://api.acme.com/v1/users --scope engagement.json
  python3 scripts/scope_check.py filter --scope engagement.json --input urls.txt --out in_scope.txt
  python3 scripts/scope_check.py show --scope engagement.json

Exit codes: 0 in scope, 2 out of scope, 3 invalid input.
"""
import argparse
import fnmatch
import ipaddress
import json
import os
import re
import sys
from urllib.parse import urlsplit, urlunsplit


def _clean(value):
    value = value.strip().strip("`").strip()
    value = value.strip('"').strip("'")
    value = re.sub(r"\s+#.*$", "", value)
    return value.strip().rstrip(".,;:")


def parse_markdown(text):
    data = {
        "name": "",
        "in_scope": [],
        "out_of_scope": [],
        "seeds": [],
        "excluded_classes": [],
        "rules": {},
    }
    section = None
    sections = {
        "in scope": "in_scope",
        "in-scope": "in_scope",
        "scope": "in_scope",
        "out of scope": "out_of_scope",
        "out-of-scope": "out_of_scope",
        "seeds": "seeds",
        "seed": "seeds",
        "excluded classes": "excluded_classes",
        "excluded bug classes": "excluded_classes",
        "rules": "rules", "testing rules": "rules", "program rules": "rules", "rate limits": "rules",
        "rate limit": "rules", "rate-limit": "rules", "methods": "rules", "method policy": "rules",
        "restrictions": "rules", "testing guidelines": "rules", "guidelines": "rules",
    }
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            title = re.sub(r"^#+", "", line).strip().lower().rstrip(":")
            section = sections.get(title)
            continue
        if section == "in_scope" or section == "out_of_scope" or section == "seeds":
            if re.match(r"^[-*+]\s+|^\d+[.)]\s+", line):
                value = re.sub(r"^[-*+]\s+|^\d+[.)]\s+", "", line)
                value = _clean(value.split("(")[0])
                if value:
                    data[section].append(value)
            elif section == "seeds" and re.match(r"^[a-z0-9*. :/-]+$", line, re.I):
                data[section].append(_clean(line))
        elif section == "excluded_classes":
            if re.match(r"^[-*+]\s+", line):
                data["excluded_classes"].append(_clean(re.sub(r"^[-*+]\s+", "", line)))
        elif section == "rules":
            row = re.sub(r"^[-*+]\s+|^\d+[.)]\s+", "", line)
            if ":" in row:
                key, val = row.split(":", 1)
                data["rules"][key.strip().lower().replace(" ", "_")] = _clean(val)
    return data


def parse_simple_yaml(text):
    data = {"in_scope": [], "out_of_scope": [], "seeds": [], "excluded_classes": [], "rules": {}}
    key = None
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if re.match(r"^[A-Za-z_][\w-]*\s*:", raw) and not raw.startswith(" "):
            key, val = raw.split(":", 1)
            key = key.strip()
            val = _clean(val)
            if key in ("in_scope", "out_of_scope", "seeds", "excluded_classes"):
                if val:
                    data[key] = [v.strip() for v in val.strip("[]").split(",") if v.strip()]
                else:
                    data[key] = []
                key = key
            elif key == "name":
                data["name"] = val
                key = None
            else:
                data["rules"][key] = val
                key = None
        elif raw.startswith((" ", "\t", "-")) and key in ("in_scope", "out_of_scope", "seeds", "excluded_classes"):
            val = _clean(raw.strip().lstrip("-"))
            if val:
                data[key].append(val)
    return data


def load_scope(path):
    if not os.path.exists(path):
        raise SystemExit(f"scope file not found: {path}")
    text = open(path, encoding="utf-8").read()
    ext = os.path.splitext(path)[1].lower()
    if ext == ".json":
        data = json.loads(text)
    elif ext in (".yaml", ".yml"):
        data = parse_simple_yaml(text)
    else:
        data = parse_markdown(text)
        if not data["in_scope"] and not data["seeds"]:
            try:
                data = parse_simple_yaml(text)
            except Exception:
                pass
    for key in ("in_scope", "out_of_scope", "seeds", "excluded_classes"):
        data.setdefault(key, [])
    data.setdefault("rules", {})
    data.setdefault("name", "engagement")
    return normalize(data)


def normalize(data):
    out = {
        "name": str(data.get("name") or "engagement").strip(),
        "in_scope": [],
        "out_of_scope": [],
        "seeds": [],
        "excluded_classes": [],
        "rules": dict(data.get("rules") or {}),
        "impact_contract": dict(data.get("impact_contract") or {}),
    }
    for key in ("in_scope", "out_of_scope", "seeds", "excluded_classes"):
        seen = set()
        for item in data.get(key) or []:
            item = _clean(str(item))
            if item and item.lower() not in seen:
                seen.add(item.lower())
                out[key].append(item)
    rules = out["rules"]
    for key in ("max_rps", "rate_limit", "max_concurrency", "concurrency"):
        if key in rules:
            try:
                rules[key] = float(rules[key])
            except (TypeError, ValueError):
                pass
    for key in ("intrusive_allowed", "allow_intrusive", "safe_methods_only"):
        if key in rules:
            rules[key] = str(rules[key]).lower() in ("1", "true", "yes", "on")
    return out


def _strip_host(value):
    value = value.strip()
    if value.startswith(("http://", "https://", "ws://", "wss://")):
        return urlsplit(value)
    if "://" not in value and ("/" in value or ":" in value):
        return urlsplit("https://" + value)
    return urlsplit("https://" + value)


def _host(value):
    parts = _strip_host(value)
    host = (parts.hostname or "").lower().rstrip(".")
    try:
        host = host.encode("idna").decode("ascii")
    except UnicodeError:
        pass
    return host


def _path(value):
    parts = _strip_host(value)
    return parts.path or "/"


def _rule_kind(rule):
    if rule.startswith("/") and rule.endswith("/") and len(rule) > 2:
        return "regex"
    if re.match(r"^[0-9a-fA-F:.]+/\d+$", rule):
        return "cidr"
    r = rule
    if "://" in r:
        parts = urlsplit(r)
        r = (parts.netloc or "") + (parts.path or "")
    if "/" in r and not r.startswith("*."):
        left = r.split("/", 1)[0]
        if "." in left:
            return "path"
    return "host"


def match_rule(rule, url):
    rule = _clean(rule)
    if not rule:
        return False
    if "://" in rule:
        parts = urlsplit(rule)
        rule = (parts.netloc or "") + (parts.path or "")
    kind = _rule_kind(rule)
    host = _host(url)
    path = _path(url)
    if kind == "regex":
        try:
            return re.search(rule[1:-1], url, re.I) is not None
        except re.error:
            return False
    if kind == "path":
        rule_host, rule_path = rule.split("/", 1)
        rule_path = "/" + rule_path
        if not match_rule(rule_host, url):
            return False
        rp = rule_path.rstrip("*").rstrip("/")
        return (fnmatch.fnmatch(path, rule_path) or path == rp
                or path.startswith(rp + "/"))
    if kind == "cidr":
        try:
            return ipaddress.ip_address(host) in ipaddress.ip_network(rule, strict=False)
        except ValueError:
            return False
    if rule.startswith("*."):
        base = rule[2:].lower().rstrip(".")
        return host.endswith("." + base)
    if "/" in rule and re.match(r"^[0-9a-fA-F:.]+/\d+$", rule):
        try:
            ip = ipaddress.ip_address(host)
            return ip in ipaddress.ip_network(rule, strict=False)
        except ValueError:
            return False
    if rule.startswith("**."):
        base = rule[3:].lower()
        return host == base or host.endswith("." + base)
    if "*" in rule:
        return fnmatch.fnmatch(host, rule.lower())
    return host == rule.lower()


def evaluate(scope, url):
    rules_in = scope.get("in_scope", [])
    rules_out = scope.get("out_of_scope", [])
    for rule in rules_out:
        if match_rule(rule, url):
            return False, f"denied by out_of_scope rule: {rule}"
    for rule in rules_in:
        if match_rule(rule, url):
            return True, f"allowed by in_scope rule: {rule}"
    return False, "no in_scope rule matched (default deny)"


def cmd_init(args):
    data = load_scope(args.input)
    if args.name:
        data["name"] = args.name
    if args.seed:
        data["seeds"] = list(dict.fromkeys(data["seeds"] + args.seed))
    if not data["seeds"]:
        data["seeds"] = list(data["in_scope"])
    contract = dict(data.get("impact_contract") or {})
    contract.setdefault("impact_target", ["fund_loss", "auth_bypass", "pii_mass", "priv_esc", "gated_data", "tamper"])
    contract.setdefault("min_value", 15)
    contract.setdefault("max_mediums_reported", 1)
    contract.setdefault("p1_deadline_round", 2)
    contract.setdefault("payout_weights", {})
    out = {"name": data["name"], "in_scope": data["in_scope"], "out_of_scope": data["out_of_scope"],
           "seeds": data["seeds"], "excluded_classes": data["excluded_classes"], "rules": data["rules"],
           "impact_contract": contract}
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, sort_keys=True)
        fh.write("\n")
    print(f"wrote {args.out}: {len(out['in_scope'])} in_scope, {len(out['out_of_scope'])} out_of_scope, {len(out['seeds'])} seeds")
    return 0


def cmd_check(args):
    scope = load_scope(args.scope)
    ok, reason = evaluate(scope, args.url)
    print(("IN SCOPE" if ok else "OUT OF SCOPE") + f"\t{args.url}\t{reason}")
    return 0 if ok else 2


def cmd_filter(args):
    scope = load_scope(args.scope)
    kept, dropped = [], []
    with open(args.input, encoding="utf-8") as fh:
        for line in fh:
            url = line.strip()
            if not url:
                continue
            ok, reason = evaluate(scope, url)
            (kept if ok else dropped).append(url)
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(kept) + ("\n" if kept else ""))
    if args.dropped:
        with open(args.dropped, "w", encoding="utf-8") as fh:
            fh.write("\n".join(dropped) + ("\n" if dropped else ""))
    print(f"kept={len(kept)} dropped={len(dropped)} out={args.out}")
    return 0


def cmd_show(args):
    scope = load_scope(args.scope)
    print(json.dumps(scope, indent=2, sort_keys=True))
    return 0


def main():
    ap = argparse.ArgumentParser(description="deterministic scope gate")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init")
    p.add_argument("--input", required=True)
    p.add_argument("--name")
    p.add_argument("--seed", action="append")
    p.add_argument("--out", default="engagement.json")
    p.set_defaults(func=cmd_init)
    p = sub.add_parser("check")
    p.add_argument("url")
    p.add_argument("--scope", required=True)
    p.set_defaults(func=cmd_check)
    p = sub.add_parser("filter")
    p.add_argument("--scope", required=True)
    p.add_argument("--input", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--dropped")
    p.set_defaults(func=cmd_filter)
    p = sub.add_parser("show")
    p.add_argument("--scope", required=True)
    p.set_defaults(func=cmd_show)
    args = ap.parse_args()
    try:
        return args.func(args)
    except SystemExit:
        raise
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())

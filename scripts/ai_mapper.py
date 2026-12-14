#!/usr/bin/env python3
"""ai_mapper.py - AI leads mapper over an OpenAI-compatible endpoint.

Runs ONE mapper model over the top leads and writes a JSON map. Run it twice with
two different providers/models (A and B) so two independent opinions exist, then
`leads_mapper.py --merge A B` turns agreement into consensus and disagreement into
conflict leads for a third opinion.

Provider base URL + key are read from the opencode config (never printed).

    python3 ai_mapper.py --target kraken --provider tokenrouter \
        --model deepseek/deepseek-v4.1-flash-1017-free --out state/lead_map_A.json
    python3 ai_mapper.py --target kraken --provider crowllm \
        --model nemotron-3-ultra-550b-a55b-uncensored:free --out state/lead_map_B.json
"""
import argparse
import json
import os
import re
import sys
import urllib.request

CFG = os.path.expanduser("~/.config/opencode/opencode.json")
SCHEMA = ("For each lead emit {id,node_type,owner,edges:[{rel,to}],confidence}. "
          "node_type in asset|host|endpoint|api|app|cloud|auth-surface|data-class|finding|root-cause|chain|identity. "
          "rel in on_asset|owned_by|in_target|same_root_cause|chain_with. owner is a real skill id. "
          "Return JSON only: {\"map\":[...]}")


def provider(p):
    cfg = json.load(open(CFG))
    o = cfg.get("provider", {}).get(p, {}).get("options", {})
    base = o.get("baseURL") or cfg.get("provider", {}).get(p, {}).get("baseURL")
    key = o.get("apiKey") or cfg.get("provider", {}).get(p, {}).get("apiKey")
    def res(v):
        if isinstance(v, str) and v.startswith("{env:") and v.endswith("}"):
            return os.environ.get(v[5:-1], "")
        return v
    return res(base), res(key)


def leads(d, n, base_pri):
    rows = []
    p = os.path.join(d, "state", "leads.jsonl")
    for line in open(p, encoding="utf-8", errors="replace"):
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        if r.get("priority", 0) >= base_pri:
            rows.append(r)
    rows.sort(key=lambda r: -r.get("priority", 0))
    return rows[:n]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--base", default=os.path.expanduser("~/recon"))
    ap.add_argument("--provider", default="tokenrouter")
    ap.add_argument("--model", default="deepseek/deepseek-v4.1-flash-1017-free")
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=120)
    ap.add_argument("--min-priority", type=int, default=50)
    ap.add_argument("--base-url", default="")
    ap.add_argument("--api-key", default="")
    a = ap.parse_args()
    d = os.path.join(os.path.expanduser(a.base), a.target)
    if a.base_url:
        base, key = a.base_url, (a.api_key or "ollama")
    else:
        base, key = provider(a.provider)
    if not base or not key:
        print(f"provider {a.provider} missing base/key", file=sys.stderr)
        return 2
    rows = leads(d, a.n, a.min_priority)
    if not rows:
        print("no leads", file=sys.stderr)
        return 2
    payload_leads = [{"id": r["id"], "kind": r["kind"], "value": r["value"], "owner": r.get("owner", "")} for r in rows]
    body = {
        "model": a.model,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": "You are a bug-bounty graph mapper. " + SCHEMA},
            {"role": "user", "content": "Map these leads:\n" + json.dumps(payload_leads)},
        ],
        "response_format": {"type": "json_object"},
    }
    req = urllib.request.Request(base.rstrip("/") + "/chat/completions",
                                 data=json.dumps(body).encode(),
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            resp = json.loads(r.read().decode())
    except Exception as e:
        print(f"request failed: {e}", file=sys.stderr)
        return 3
    content = resp.get("choices", [{}])[0].get("message", {}).get("content", "")
    content = re.sub(r"^```(json)?|```$", "", content.strip(), flags=re.M).strip()
    try:
        data = json.loads(content)
    except Exception:
        m = re.search(r"\{.*\}", content, re.S)
        try:
            data = json.loads(m.group(0)) if m else {"map": []}
        except Exception:
            data = {"map": []}
    out = a.out if os.path.isabs(a.out) else os.path.join(d, a.out)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    tmp = out + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(data, fh, indent=2)
    os.replace(tmp, out)
    print(f"{a.provider}/{a.model}: {len(data.get('map', []))} rows -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

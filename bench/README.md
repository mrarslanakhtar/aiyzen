# Benchmark corpus

`scripts/bench.py` scores a finished campaign against a human-written truth file.
Add one folder per app, each with a `truth.json` of the vulnerabilities that are
actually there. Then any skill edit becomes a measured delta (recall, precision,
value, cost, efficiency) instead of a vibe.

## Layout

```
bench/
  juiceshop/truth.json
  dvwa/truth.json
  example/truth.json
```

## truth.json format

```json
[
  {"endpoint": "/api/user/123", "class": "idor", "impact": "cross-user PII", "min_value": 20},
  {"endpoint": "/rest/basket/1", "class": "idor", "impact": "basket of another user"},
  {"endpoint": "/search?q=", "class": "xss", "impact": "reflected XSS"}
]
```

- `endpoint`: the path the bug lives on (numbers are normalised to `{id}`).
- `class`: the vuln class (matches the skill / `finding_value.classify`).
- `impact` / `min_value`: optional, for human reference and severity checks.

## Run

```
# 1. start the app (docker/port), point at it
aiyzen init --scope bench/juiceshop/scope.md --target juiceshop --platform other
aiyzen run --target juiceshop

# 2. score
python3 scripts/bench.py --target juiceshop --truth bench/juiceshop/truth.json
# or compare two runs for variance:
python3 scripts/bench.py --target juiceshop --against juiceshop2 --truth bench/juiceshop/truth.json
```

## Reading the score

- **recall** = truth items found / truth items. How much of the real surface you caught.
- **precision** = truth items found / confirmed findings. How much of what you reported was real.
- **value** = sum of `finding_value` over matched findings.
- **efficiency** = value / agent calls. The XBOW axis: impact per cost.
- **variance** = recall/value drift across two identical runs (reproducibility).

Good targets: recall > 0.6, precision > 0.7, low variance. If precision is low, the
quality bar is too loose; if recall is low, the thinking loop is not pushing weak leads.

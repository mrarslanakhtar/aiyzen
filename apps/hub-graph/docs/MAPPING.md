# Dual-model lead mapping

Two independent models map every lead onto the graph; the merge keeps agreement as
consensus and turns disagreement into conflict leads for a third opinion. This is
the blind-spot control.

## Run
```bash
S=<repo>/scripts
python3 "$S/ai_mapper.py" --provider tokenrouter --model deepseek/deepseek-v4.1-flash-1017-free --target T --out state/lead_map_A.json
python3 "$S/ai_mapper.py" --provider crowllm --model nemotron-3-ultra-550b-a55b-uncensored:free --target T --out state/lead_map_B.json
python3 "$S/leads_mapper.py" --target T --merge state/lead_map_A.json state/lead_map_B.json
```
`merge` writes `state/lead_map.json` (consensus) and `state/lead_conflicts.jsonl`.
`hub_all.py` folds conflicts back in as `map-conflict` leads; they route to a third
model or `what-did-imiss`.

## Schema
`{"map":[{"id","node_type","owner","edges":[{"rel","to"}],"confidence"}]}`
- node_type: asset|host|endpoint|api|app|cloud|auth-surface|data-class|finding|root-cause|chain|identity
- rel: on_asset|owned_by|in_target|same_root_cause|chain_with
- owner: a real skill id

## No model / offline
`leads_mapper.py --heuristic` is the zero-model baseline. `ollama serve` +
`ollama pull llama3.2:1b` gives a fully local mapper at `http://127.0.0.1:11434/v1`.

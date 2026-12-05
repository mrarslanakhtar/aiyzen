# arsenal-skills

Five aggressive, tool-grounded recon skills built from the installed local arsenal (56 binaries, all globally callable). One skill per harvest bucket. Each skill names the **verified** invocation for every tool it recommends — flags in these files were captured from `-h` on this machine, not guessed.

| Skill | Bucket | Tools |
|---|---|---|
| `asset-harvest` | subdomain / asset / network surface | 18 |
| `url-js-harvest` | URL + JavaScript discovery | 14 |
| `js-endpoint-mining` | endpoints, params, secrets | 14 |
| `js-deobfuscation` | sourcemaps, bundlers, obfuscators | 6 |
| `url-normalization` | dedupe, canonicalize, param stamping | 4 |

## Design rules

1. **One decision per gate.** Each skill ends its phase with an explicit keep/kill test, so a harness never idles on noise.
2. **Verified flags only.** Every command was executed or its `-h` read on this host. Where a tool diverges from its README (meg ordering, xnLinkFinder `-sf`, JSA tty gate, unwebpack `--make-directory`), the skill states the divergence.
3. **Timeboxed.** Each skill carries a wall-clock budget and a "stop expanding" rule.
4. **Output contract.** Every skill emits files in one shape: `urls.txt`, `js.txt`, `findings.jsonl`, so skills compose left-to-right.

## Install (all harnesses)

```bash
git clone <this repo> ~/arsenal-skills
~/arsenal-skills/scripts/link.sh
```

`link.sh` symlinks each skill into every harness skill root, so one `git pull` updates all of them:

- omp / agents: `~/.agents/skills`
- Claude Code: `~/.claude/skills`
- Codex: `~/.codex/skills`
- OpenCode: `~/.config/opencode/skills`
- Hermes: `~/.hermes/skills`

Manual equivalent: `ln -sfn ~/arsenal-skills/skills/<name> ~/.agents/skills/<name>` (repeat per root).

## Chain order

```
asset-harvest -> url-js-harvest -> js-endpoint-mining -> (js-deobfuscation on any bundle)
                                        |
                                        +-> url-normalization before fuzzing/param work
```

Never run `js-endpoint-mining` on raw hostnames; it wants JS URLs. Never fuzz before `url-normalization`; duplicate URLs burn request budget and produce duplicate findings.

# arsenal-skills

Ten aggressive, tool-grounded recon skills built from the installed local arsenal (68 binaries, all globally callable). Five harvest buckets plus campaign orchestration, coverage audit, OSINT, disclosure and identity. Each skill names the **verified** invocation for every tool it recommends — flags in these files were captured from `-h` on this machine, not guessed.

| Skill | Bucket | Tools | Depth |
|---|---|---|---|
| `asset-harvest` | host/asset acquisition, CT+ASN+OSINT, recursive | 18 | L0-L4 |
| `host-coverage` | completeness audit, per-host CT, gaps ledger | 8 | L0-L4 |
| `url-js-harvest` | URL/JS discovery per host, archives+crawl+fuzz | 14 | L1-L5 |
| `js-endpoint-mining` | endpoints, params, secrets, repos, APK | 14 | L2-L5 |
| `js-deobfuscation` | sourcemap ladder, unpack, deobfuscate, deps | 6 | L2-L6 |
| `url-normalization` | dedupe, canonicalize, param surface | 4 | per-round |
| `expansion-loop` | campaign orchestrator: breadth x depth matrix | — | L0-L5 |
| `osint-footprint` | company/person/breach/darkweb intel | 8 | L1-L6 |
| `info-disclosure` | .git, maps, backups, debug, buckets, tickets | 12 | L2-L6 |
| `identity-impersonation` | typosquat, spoof proof, SSO/helpdesk confusion | 8 | L1-L6 |

## Design rules

1. **One decision per gate.** Each skill ends its phase with an explicit keep/kill test, so a harness never idles on noise.
2. **Verified flags only.** Every command was executed or its `-h` read on this host. Where a tool diverges from its README (meg ordering, xnLinkFinder `-sf`, JSA tty gate, unwebpack `--make-directory`), the skill states the divergence.
3. **Timeboxed.** Each skill carries a wall-clock budget and a "stop expanding" rule.
4. **Output contract.** Every skill emits files in one shape: `urls.txt`, `js.txt`, `findings.jsonl`, so skills compose left-to-right.

## Validate

```bash
python3 scripts/validate-skills.py   # frontmatter, sections, tool refs, bash syntax
```
CI runs the same script on every push (`.github/workflows/validate.yml`).

## Install (all harnesses)

```bash
git clone <this repo> ~/arsenal-skills
~/arsenal-skills/scripts/link.sh            # symlink 10 skills into all 5 harness roots
~/arsenal-skills/scripts/opencode-commands.sh   # generate /skill slash commands for OpenCode
~/arsenal-skills/scripts/campaign-shard.sh   # probe -> triage -> agent (deep subset) | agent-all (every host) | status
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
expansion-loop  (drives everything; refuses surface-level)
   |
   +-> asset-harvest -> host-coverage -> (gap = not done)
   |        |                |
   |        v                v
   |   url-js-harvest -> js-endpoint-mining -> js-deobfuscation (recurse into source)
   |        |                                   |
   |        +-> url-normalization (each round)  +-> back to mining
   |
   +-> osint-footprint (emails/users/breach -> hosts + auth)
   +-> info-disclosure (per host, chains into access)
   +-> identity-impersonation (spoof + ticket/SSO confusion)
```

Never run `js-endpoint-mining` on raw hostnames; it wants JS URLs. Never fuzz before `url-normalization`; duplicate URLs burn request budget and produce duplicate findings.

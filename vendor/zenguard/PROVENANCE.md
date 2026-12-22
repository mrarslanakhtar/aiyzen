# Zenguard (vendored)

This directory is a vendored copy of the Zenguard recon engine. It is part of
this repository so that AIYZEN installs from one master source instead of a
second git clone.

- Upstream: https://github.com/mnadeem2074/zenguard-engine
- Upstream commit: d5c4efc (`main`) - "zenguard-engine: recon-focused engine
  (42 skills, contract graph, loop automation, green gate, ARTEX handoff)"
- License: MIT (see `LICENSE`; AIYZEN notices kept, see `NOTICE.md`)
- Vendored: 2026-12-22 from the operator's working tree

## Local patches

The operator's copy carried local patches on top of upstream. They are part
of this vendored tree and documented in `PATCHES.md` (for example
`loop/model_rotation.py` free-lane rules).

## Updating from upstream

1. `git clone https://github.com/mnadeem2074/zenguard-engine /tmp/zenguard-upstream`
2. Compare with this tree: `diff -r /tmp/zenguard-upstream . | grep -v '^Only in .*: .git'`
3. Copy the upstream changes in, re-apply the patches listed in `PATCHES.md`,
   and update the commit hash above.
4. Reinstall AIYZEN so the runtime copy is refreshed (`./install.sh`).

The runtime path stays `$HOME/.aiyzen/zenguard`; `install.sh` copies this
directory there and moves any pre-existing `.git` to `$HOME/.aiyzen/.stale/`
so the install is never a second working copy.

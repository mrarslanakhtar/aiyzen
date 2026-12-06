#!/usr/bin/env bash
# Build a distributable archive of the arsenal (skills, scripts, docs, licenses).
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
version="$(cat "$repo/VERSION")"
out="$repo/dist"
mkdir -p "$out"
name="arsenal-skills-$version"
tmp="$(mktemp -d)"
mkdir -p "$tmp/$name"
tar -C "$repo" \
  --exclude='.git' \
  --exclude='dist' \
  --exclude='recon' \
  --exclude='__pycache__' \
  --exclude='*.pyc' \
  -cf - . | tar -C "$tmp/$name" -xf -
tar -C "$tmp" -czf "$out/$name.tar.gz" "$name"
(cd "$out" && sha256sum "$name.tar.gz" > "$name.tar.gz.sha256")
rm -rf "$tmp"
echo "$out/$name.tar.gz"
echo "$out/$name.tar.gz.sha256"

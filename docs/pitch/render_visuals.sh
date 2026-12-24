#!/bin/sh
# Renders the still visuals (visuals/*.html) to out/<name>-en.png at 1920x1080.
# Each page shows its clip at 3 s (see make_visuals.py).
set -e
cd "$(dirname "$0")"
RENDER="${PITCH_SKILL:-$HOME/.claude/skills/zekai/skills/pitch-my-idea}/scripts/render.mjs"
mkdir -p out
for page in visuals/*.html; do
  node "$RENDER" "$page" "out/$(basename "$page" .html)-en.png" --size 1920x1080 --at 3
done

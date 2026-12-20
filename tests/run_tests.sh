#!/usr/bin/env bash
# Host tests for The Nuthacker (no RISC-V toolchain needed).
#   tests/run_tests.sh         flow, rules, autopilot on every stage, leaderboards
#   tests/run_tests.sh shots   also writes every screen to build/shots/*.png (Pillow)
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
prg32="$(cd "${PRG32_REPO:-$root/../PRG32}" && pwd)"
out="$root/build/tests"; mkdir -p "$out"
cc -std=c99 -Wall -Wextra -Werror -Wno-unused-function -O1 -g -fsanitize=address,undefined \
   -I "$root/src" -I "$root/tests" -I "$prg32/components/prg32/include" -I "$prg32/components/prg32_audio/include" \
   "$root/tests/test_game.c" -o "$out/test_game"
python3 "$root/tools/build_levels.py" --check >/dev/null
if [[ "${1:-}" == "shots" ]]; then
  shots="$root/build/shots"; rm -rf "$shots"; mkdir -p "$shots"
  "$out/test_game" "$shots"
  python3 - "$shots" <<'PY'
import sys
from pathlib import Path
from PIL import Image
for p in sorted(Path(sys.argv[1]).glob("*.ppm")):
    Image.open(p).resize((640, 400), Image.NEAREST).save(p.with_suffix(".png")); p.unlink()
PY
else
  "$out/test_game"
fi

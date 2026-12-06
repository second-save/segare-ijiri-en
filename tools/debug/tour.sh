#!/bin/sh
# tour.sh OUTDIR [PICKS] [FRAMES] [JOBS]: warp.sh every stage record 1..48 with each reel option in PICKS
# (default "1 2 3"), JOBS emulators at a time (default 3); output OUTDIR/recNN-pK with sheets.
R="$(cd "$(dirname "$0")/../.." && pwd)"; OUT="$1"; PICKS="${2:-1 2 3}"; FRAMES="${3:-3500}"; JOBS="${4:-3}"
mkdir -p "$OUT"
"$R/tools/debug/warp.sh" 1 "$OUT/_state" 10 >/dev/null   # makes the house state once, before the parallel runs
rm -rf "$OUT/_state"
export OUT R FRAMES
for p in $PICKS; do for r in $(seq 1 48); do echo "$r $p"; done; done |
  xargs -P "$JOBS" -n 2 sh -c 'd="$OUT/rec$(printf %02d "$0")-p$1"; rm -rf "$d"
    PICK=$1 "$R/tools/debug/warp.sh" "$0" "$d" "$FRAMES" > "$d.log" 2>&1
    python3 "$HOME/.claude/skills/translate-retro-game/scripts/sheet.py" "$d" --changed 0.02 >/dev/null 2>&1
    echo "rec$0 p$1: $(grep "^map" "$d.log" | head -1) / $(tail -1 "$d.log")"'

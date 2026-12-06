#!/bin/sh
# warp.sh REC OUTDIR [FRAMES] [MASH]: play stage menu record REC (1..48, see warp.lua) on the current build from the
# house, pressing circle every MASH frames (default 150) for FRAMES frames (default 3000), shots every 50.
# The house savestate is made once per build (cold boot + work/qa/ng_house.txt) and kept in work/qa/states/.
# Env CUE = another build, PICK = reel option to take (1..3, default 1), EVERY = shot interval. Prints the run's log (menus, scripts, maps).
set -e
R="$(cd "$(dirname "$0")/../.." && pwd)"; REC="$1"; OUT="$2"; FRAMES="${3:-3000}"; MASH="${4:-150}"
CUE="${CUE:-$R/build/Segare Ijiri (English).cue}"
F="$(sed -n 's/^FILE "\(.*\)" BINARY/\1/p' "$CUE" | head -1 | tr -d "\r")"
case "$F" in /*) BIN="$F";; *) BIN="$(dirname "$CUE")/$F";; esac
ID=$(stat -f %m-%z "$BIN" 2>/dev/null || stat -c %Y-%s "$BIN")
STATE="$R/work/qa/states/house-$ID.state"
CARD="$(mktemp -d)/card.mcd"; cp "$R/work/qa/card1.mcd" "$CARD"
if [ ! -f "$STATE" ]; then
  mkdir -p "$R/work/qa/states"
  CARD="$CARD" CUE="$CUE" "$R/tools/run.sh" "$OUT.boot" --debugger --script "$R/tools/debug/house_state.lua" \
    --var "STATE=\"$STATE.tmp\"" --route "$R/work/qa/ng_house.txt" --frames 16000 >/dev/null || true
  grep -q "house state saved" "$OUT.boot/log.txt" || { echo "boot never reached the house: see $OUT.boot"; exit 1; }
  mv "$STATE.tmp" "$STATE"
  rm -rf "$OUT.boot"
fi
# from the house: circle opens the trinket screen, cross closes it, then circle reaches the first stage menu
CARD="$CARD" CUE="$CUE" "$R/tools/run.sh" "$OUT" --debugger --script "$R/tools/debug/warp.lua" --var "REC=$REC" --var "PICK=${PICK:-1}" \
  --state-in "$STATE" --route-str "4 circle;200 -;4 cross;200 -;60 right;100 -;4 circle;150 -" \
  --mash "$MASH" --mash-key circle --frames "$FRAMES" --shot-every "${EVERY:-50}" $WARP_ARGS >/dev/null
grep -v '^frame' "$OUT/log.txt"

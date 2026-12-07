#!/bin/sh
# Leftover-Japanese gate: Shift-JIS runs unchanged from the original in the files that hold text (EXE, mini-game
# overlays). Intentional runs (kana tables, debug printf, data noise) are listed in text/jp_known/<file>.txt.
# Exit 1 if anything else is found. Graphics/FMV leftovers are covered by the visual tours, the script by
# check_decoder.py. Usage: tools/jp_scan.sh [BUILT_BIN]
cd "$(dirname "$0")/.."
BIN=${1:-"build/Segare Ijiri (English) (Track 1).bin"}
J=${TRANSLATE_SKILL:-$(python3 tools/skill.py 2>/dev/null)}/scripts/jp_left.py
[ -f "$J" ] || J=~/.claude/skills/translate-retro-game/scripts/jp_left.py
OUT=work/scan/gate; rm -rf $OUT
python3 tools/disc.py "$BIN" x $OUT >/dev/null || exit 2
rc=0
for f in SLPM_862.30 BDGAME/BAL.BDM BDGAME/INBE.BDM BDGAME/MON.BDM BDGAME/NHK.BDM BDGAME/RAN.BDM BDGAME/MON.TAZ; do
  k=text/jp_known/$(basename $f).txt; [ -f $k ] || k=/dev/null
  python3 -X utf8 "$J" "$OUT/$f" --orig "work/disc/$f" --sjis --min 4 --known $k > $OUT/r.txt || { echo "== $f"; cat $OUT/r.txt; rc=1; }
done
[ $rc = 0 ] && echo "jp_scan: clean"
exit $rc

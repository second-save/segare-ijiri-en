#!/bin/sh
# run.sh OUTDIR [emu.py args...]: boot the original (or $CUE) in PCSX-Redux with OpenBIOS and a scratch card
R="$(cd "$(dirname "$0")/.." && pwd)"; P="$R/tools/pcsx-redux/PCSX-Redux.app/Contents"; OUT="$1"; shift
CUE="${CUE:-$R/rom/Segare Ijiri (Japan).cue}"
exec python3 "$R/tools/emu_mac.py" "$CUE" --emu "$P/MacOS/PCSX-Redux" --out "$OUT" \
  --bios "$P/Resources/share/pcsx-redux/resources/openbios.bin" --sav "${CARD:-$R/work/qa/card1.mcd}" "$@"
